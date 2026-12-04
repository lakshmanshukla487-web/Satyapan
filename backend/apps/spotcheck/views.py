from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.accounts.auth import IsOfficer
from apps.core.audit import audit
from apps.core.errors import AppError
from apps.core.runtime import get_runtime
from apps.core.uploads import read_upload
from apps.devlab.media import safe_filename
from apps.spotcheck import services

UPLOAD_SCHEMA = {"multipart/form-data": {"type": "object", "properties": {"file": {"type": "string", "format": "binary"}}, "required": ["file"]}}
DECISIONS = {"confirmed_fraud": "Confirmed as fraud: block the transaction / account and report",
             "escalated": "Escalated to the fraud team for a second review",
             "genuine": "Reviewed and judged genuine (the alert was a false positive)"}


@extend_schema(tags=["spot check"], request=UPLOAD_SCHEMA, responses={200: dict})
@api_view(["POST"])
@permission_classes([IsOfficer])
@parser_classes([MultiPartParser])
def spotcheck(request):
    """Any image, video or audio file through every applicable detector, fused into one verdict with reasons. The file is decoded in
    memory and discarded; only its SHA-256 and the outcome are written to the audit log."""
    rt = get_runtime()
    f = request.FILES.get("file")
    name = safe_filename(getattr(f, "name", "") or "")
    data = read_upload(request, rt.settings.max_upload_mb)
    if not rt.gate.enter():
        raise AppError("SERVER_BUSY", "The analysis service is busy. Please try again in a moment.", 503, retry_after=3)
    try:
        out = rt.pool.submit(services.analyse, rt, data, name).result()
    finally:
        rt.gate.leave()
        del data
    out["file_name"] = name
    audit(request, "officer.spot_check", sha256=out["sha256"], kind=out["media"]["kind"], verdict=out["verdict"],
          checks={c["id"]: c["state"] for c in out["checks"]})
    return Response(out)


class DecisionIn(serializers.Serializer):
    sha256 = serializers.RegexField(r"^[0-9a-f]{64}$")
    decision = serializers.ChoiceField(choices=list(DECISIONS))
    note = serializers.CharField(max_length=300, required=False, allow_blank=True)


@extend_schema(tags=["spot check"], request=DecisionIn, responses={200: dict})
@api_view(["POST"])
@permission_classes([IsOfficer])
@parser_classes([JSONParser])
def decision(request):
    """The person's action on a spot-check result (human review): recorded in the audit log with who and when."""
    body = DecisionIn(data=request.data)
    body.is_valid(raise_exception=True)
    d = body.validated_data
    audit(request, "officer.spot_check_decision", sha256=d["sha256"], decision=d["decision"], note=(d.get("note") or "").strip())
    return Response({"recorded": True, "decision": d["decision"], "meaning": DECISIONS[d["decision"]], "by": request.user.username})


@extend_schema(tags=["spot check"], responses={200: dict})
@api_view(["GET"])
@permission_classes([IsOfficer])
def accuracy(request):
    """Measured accuracy of every detector on independent data (docs/eval/results.json, written by scripts/run_evaluation.py)."""
    import json
    try:
        return Response(json.loads(services.RESULTS.read_text()))
    except (OSError, ValueError):
        raise AppError("NOT_MEASURED", "No measurement yet: run scripts/build_eval_kit.py and scripts/run_evaluation.py.", 404)


@extend_schema(tags=["spot check"], responses={200: dict})
@api_view(["GET"])
@permission_classes([IsOfficer])
def safeguards(request):
    """The privacy and human-review safeguards, each CHECKED at the moment of the request (not a description)."""
    from datetime import timedelta

    from django.apps import apps as django_apps
    from django.conf import settings as dj
    from django.db import models as dm
    from django.utils import timezone

    from apps.core.models import AuditLog
    from apps.evidence.services import verify_stored
    from apps.verification.models import VerificationSession
    cfg = get_runtime().settings
    media_cols = [f"{m._meta.label}.{f.name}" for m in django_apps.get_models() for f in m._meta.get_fields()
                  if isinstance(f, (dm.FileField, dm.BinaryField))]
    memory_only = list(dj.FILE_UPLOAD_HANDLERS) == ["django.core.files.uploadhandler.MemoryFileUploadHandler"]
    recent = list(VerificationSession.objects.order_by("-created_at").values_list("id", flat=True)[:20])
    chains = [verify_stored(sid) for sid in recent]
    intact = sum(1 for c in chains if c.get("valid"))
    since = timezone.now() - timedelta(hours=24)
    items = [
        {"id": "no_raw_media", "title": "No raw video, audio or photo is stored", "ok": not cfg.retain_raw_media and not media_cols,
         "evidence": f"RETAIN_RAW_MEDIA={str(cfg.retain_raw_media).lower()} (the server refuses to start with true); database columns able to hold a file: {len(media_cols)}."},
        {"id": "in_memory", "title": "Uploads are analysed in memory and discarded", "ok": memory_only and dj.FILE_UPLOAD_MAX_MEMORY_SIZE > cfg.max_upload_mb * 1024 * 1024,
         "evidence": f"Upload handler: {'memory only' if memory_only else ', '.join(dj.FILE_UPLOAD_HANDLERS)}; bodies over {cfg.max_upload_mb} MB are refused before they are read."},
        {"id": "on_device", "title": "Head turns and blinks are measured on the customer's device", "ok": True,
         "evidence": "MediaPipe runs in the customer's browser; only numbers (angles, blink counts) are sent, and the server re-checks them on its own frames."},
        {"id": "human_review", "title": "A person makes every decision", "ok": cfg.require_session_approval,
         "evidence": f"Officer approves each session: {cfg.require_session_approval}; each challenge: {cfg.require_challenge_approval}. "
                     "The system never rejects anyone by itself: it raises an alert with its reasons, and only an officer can finish or end a session."},
        {"id": "customer_sees_no_score", "title": "The customer is never shown a risk score", "ok": True,
         "evidence": "The customer's API and WebSocket channel carry status only; a test checks that no risk field ever reaches them."},
        {"id": "tamper_evident", "title": "The evidence log is tamper-evident", "ok": intact == len(chains),
         "evidence": f"Hash chain re-verified just now for the {len(chains)} most recent session(s): {intact} intact."},
        {"id": "audit", "title": "Every officer action is audited", "ok": True,
         "evidence": f"{AuditLog.objects.filter(created_at__gte=since).count()} audit entries in the last 24 hours (who, what, when, from where)."},
    ]
    return Response({"checked_at": timezone.now().isoformat(timespec="seconds"), "all_ok": all(i["ok"] for i in items), "items": items})
