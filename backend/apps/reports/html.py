"""Self-contained HTML version of the officer report (no scripts, no external files). Every value is escaped.

Styled like the Satyapan web app (charcoal surfaces, coral accent, sand highlights) and illustrated with inline SVG charts
built only from the report's own numbers. Hovering a chart element shows its exact values (SVG <title>)."""
import math
from html import escape as e

from apps.reports.brand import svg_mark

COLOURS = {"GREEN": "#82CBA8", "AMBER": "#E8B65A", "RED": "#EF6B6B", "GREY": "#7F8786"}
CORAL, IVORY, SAND, CARBON = "#F47A59", "#F4EEE7", "#D9B47A", "#0F1114"


def _c(level) -> str:
    return COLOURS.get(str(level or "").upper(), "#7F8786")


def _n(v, d: int = 2) -> str:
    return "n/a" if v is None else (f"{v:.{d}f}" if isinstance(v, (int, float)) else str(v))


def challenge_counts(cs: dict) -> tuple[int, int, int, int]:
    """(total, passed, failed, not measured). The summary has issued/passed/failed (older reports: total/unmeasured)."""
    passed, failed = int(cs.get("passed") or 0), int(cs.get("failed") or 0)
    total = cs.get("total", cs.get("issued"))
    total = int(total) if total is not None else passed + failed + int(cs.get("unmeasured") or 0)
    un = cs.get("unmeasured")
    return total, passed, failed, int(un) if un is not None else max(0, total - passed - failed)


def _table(head: list[str], rows: list[list]) -> str:
    th = "".join(f"<th>{e(str(h))}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{e(str(x)) if x is not None else '-'}</td>" for x in r) + "</tr>" for r in rows)
    return f"<div class=tw><table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>"


# ------------------------------------------------------------------------------------------------ brand mark
def _logo(size: int = 64) -> str:
    return svg_mark(size, brackets=True)


def _wordmark() -> str:
    out = []
    for i, ch in enumerate("SATYAPAN"):
        x = i * 34 + 17
        if ch == "A":
            out.append(f"<path d='M{x - 15} 38 L{x} 6.5 L{x + 15} 38' fill=none stroke='{IVORY}' stroke-width=5.2 />")
            if i == 4:
                out.append(f"<path d='M{x - 6.5} 38 L{x} 24 L{x + 6.5} 38 Z' fill='{CORAL}'/>")
        else:
            out.append(f"<text x={x} y=38 text-anchor=middle font-size=44 font-weight=500 fill='{IVORY}'>{ch}</text>")
    out.append("<text x=136 y=61 text-anchor=middle font-size=11 letter-spacing=6.5 fill=#A7ADAC>VERIFY · TRUST · PROTECT</text>")
    return f"<svg class=wm viewBox='0 0 272 64' height=40 role=img aria-label=Satyapan>{''.join(out)}</svg>"


# ------------------------------------------------------------------------------------------------ charts
def _donut(parts: list[tuple[str, int, str]], centre: str, sub: str) -> str:
    total = sum(v for _, v, _ in parts)
    r, circ = 40, 2 * math.pi * 40
    rings, off = [], 0.0
    for label, v, col in parts:
        if not v:
            continue
        ln = circ * v / total
        rings.append(f"<circle class=seg cx=60 cy=60 r={r} fill=none stroke='{col}' stroke-width=14 stroke-dasharray='{max(ln - 3, 0.1):.2f} {circ:.2f}' "
                     f"stroke-dashoffset='{-off:.2f}' transform='rotate(-90 60 60)'><title>{e(label)}: {v}</title></circle>")
        off += ln
    if not rings:
        rings.append(f"<circle cx=60 cy=60 r={r} fill=none stroke=rgba(255,255,255,.08) stroke-width=14 />")
    legend = "".join(f"<li><i style='background:{col}'></i>{e(label)}<b>{v}</b></li>" for label, v, col in parts)
    return (f"<div class=donut><svg viewBox='0 0 120 120' width=120 height=120>{''.join(rings)}"
            f"<text x=60 y=60 text-anchor=middle class=dc style='font-size:{20 if len(centre) <= 4 else 15}px'>{e(centre)}</text><text x=60 y=76 text-anchor=middle class=ds>{e(sub)}</text></svg>"
            f"<ul class=lg>{legend}</ul></div>")


def _stack(parts: list[tuple[str, int, str]]) -> str:
    total = sum(v for _, v, _ in parts) or 1
    segs = "".join(f"<span style='width:{v / total * 100:.2f}%;background:{col}' title='{e(label)}: {v}'></span>" for label, v, col in parts if v)
    legend = "".join(f"<li><i style='background:{col}'></i>{e(label)}<b>{v}</b></li>" for label, v, col in parts)
    return f"<div class=stack>{segs}</div><ul class=lg>{legend}</ul>"


def _gauge(median, low, thr) -> str:
    R, cx, cy = 70, 90, 86

    def pt(v):
        a = math.pi * (1 - max(0.0, min(1.0, float(v))))
        return cx + R * math.cos(a), cy - R * math.sin(a)

    def arc(v):
        x, y = pt(v)
        return f"M {cx - R} {cy} A {R} {R} 0 0 1 {x:.2f} {y:.2f}"

    col = COLOURS["GREY"] if median is None else (COLOURS["GREEN"] if thr is not None and median >= thr else COLOURS["AMBER"])
    s = f"<path d='{arc(1)}' fill=none stroke=rgba(255,255,255,.08) stroke-width=12 stroke-linecap=round />"
    if median is not None:
        s += f"<path d='{arc(median)}' fill=none stroke='{col}' stroke-width=12 stroke-linecap=round><title>median {_n(median)}</title></path>"
    if thr is not None:
        x, y = pt(thr)
        s += f"<line x1={x:.2f} y1={y:.2f} x2={cx + (x - cx) * 1.2:.2f} y2={cy + (y - cy) * 1.2:.2f} stroke='{IVORY}' stroke-width=2><title>threshold {_n(thr)}</title></line>"
    if low is not None:
        x, y = pt(low)
        s += f"<circle cx={x:.2f} cy={y:.2f} r=4 fill=#111617 stroke='{CORAL}' stroke-width=2><title>lowest {_n(low)}</title></circle>"
    s += f"<text x={cx} y={cy - 8} text-anchor=middle class=dc>{_n(median)}</text><text x={cx} y={cy + 8} text-anchor=middle class=ds>MEDIAN SIMILARITY</text>"
    return f"<svg viewBox='0 0 180 100' width=220>{s}</svg><p class=m>needs {_n(thr)} · lowest {_n(low)}</p>"


def _bullets(dets: list[dict]) -> str:
    rows = []
    for d in dets:
        mx = max(1.0, d.get("highest_score") or 0, d.get("threshold") or 0)
        pc = lambda v: 0 if v is None else v / mx * 100
        col = COLOURS["RED"] if d.get("flagged") else (COLOURS["GREY"] if d.get("median_score") is None else CORAL)
        tip = f"median {_n(d.get('median_score'))} · highest {_n(d.get('highest_score'))} · threshold {_n(d.get('threshold'))} · {d.get('samples')} samples ({d.get('usable_samples')} usable)"
        marks = f"<span class=bm style='width:{pc(d.get('median_score')):.1f}%;background:{col}'></span>"
        if d.get("highest_score") is not None:
            marks += f"<span class=bh style='left:{pc(d['highest_score']):.1f}%;border-color:{col}'></span>"
        if d.get("threshold") is not None:
            marks += f"<span class=bt style='left:{pc(d['threshold']):.1f}%'></span>"
        flag = "<em class=flag>flagged</em>" if d.get("flagged") else ""
        rows.append(f"<li title='{e(tip)}'><div class=bl><span>{e(str(d.get('label', '')))}</span><span>{flag}<small>{e(str(d.get('status', '')))}</small></span></div>"
                    f"<div class=bar>{marks}</div><p class=bv>{e(tip)}</p></li>")
    return ("<ul class=bul>" + "".join(rows) + "</ul><p class='m key'><i class=k1></i>median score <i class=k2></i>highest score <i class=k3></i>threshold</p>")


def _scatter(items: list[dict], median_ms) -> str:
    pts = [c for c in items if c.get("response_ms") is not None]
    if not pts:
        return "<p class=m>No reaction times were measured for these challenges.</p>"
    W, H, L, B = 640, 220, 44, 30
    xmax = max(1, max(c.get("at_s") or 0 for c in pts)) * 1.05
    ymax = max(1.0, max(c["response_ms"] / 1000 for c in pts)) * 1.15
    X = lambda v: L + (W - L - 12) * v / xmax
    Y = lambda v: (H - B) - (H - B - 10) * v / ymax
    g = [f"<line x1={L} y1={H - B} x2={W - 8} y2={H - B} class=ax /><text x={(W + L) / 2} y={H - 4} text-anchor=middle class=ds>seconds into the session</text>"]
    for t in range(5):
        v = ymax * t / 4
        g.append(f"<line x1={L} y1={Y(v):.1f} x2={W - 8} y2={Y(v):.1f} class=gr /><text x={L - 6} y={Y(v) + 3:.1f} text-anchor=end class=ds>{v:.1f}s</text>")
    if median_ms is not None:
        g.append(f"<line x1={L} y1={Y(median_ms / 1000):.1f} x2={W - 8} y2={Y(median_ms / 1000):.1f} stroke='{CORAL}' stroke-dasharray='4 4' /><text x={W - 10} y={Y(median_ms / 1000) - 4:.1f} text-anchor=end fill='{CORAL}' font-size=10>median</text>")
    for c in pts:
        res = c.get("result") or c.get("status")
        col = COLOURS["GREEN"] if res == "passed" else COLOURS["RED"] if res == "failed" else COLOURS["AMBER"]
        g.append(f"<circle class=pt cx={X(c.get('at_s') or 0):.1f} cy={Y(c['response_ms'] / 1000):.1f} r=6 fill='{col}' stroke=#111617 stroke-width=2>"
                 f"<title>#{e(str(c.get('seq')))} {e(str(c.get('type', '')).replace('_', ' '))}: {e(str(res))}, reacted in {c['response_ms'] / 1000:.1f} s at {e(str(c.get('at_s')))} s</title></circle>")
    miss = len(items) - len(pts)
    note = f" · {miss} without a measured reaction time (not plotted)" if miss else ""
    return (f"<svg viewBox='0 0 {W} {H}' class=sc>{''.join(g)}</svg>"
            f"<p class='m key'><i style='background:{COLOURS['GREEN']}'></i>passed <i style='background:{COLOURS['RED']}'></i>failed <i style='background:{COLOURS['AMBER']}'></i>other{e(note)}</p>")


CSS = """
:root{color-scheme:dark}*{box-sizing:border-box}
html{background:#C7A48C}body{font:15px/1.55 Manrope,Inter,system-ui,'Segoe UI',Arial,sans-serif;max-width:1040px;margin:24px auto;padding:28px;color:#E3E1DC;
background:#111617;border-radius:28px;box-shadow:0 30px 70px -30px rgba(60,35,20,.6);-webkit-print-color-adjust:exact;print-color-adjust:exact}
h1{font-size:34px;line-height:1.05;margin:0;color:#fff;letter-spacing:-.02em;font-weight:300}h1 b{font-weight:800}
h2{font-size:17px;color:#fff;margin:34px 0 12px;display:flex;align-items:center;gap:10px}h2:before{content:'';width:3px;height:16px;border-radius:3px;background:#F47A59}
h3{font-size:14px;color:#E3E1DC;margin:16px 0 6px}
.card{background:linear-gradient(180deg,rgba(255,255,255,.05),rgba(255,255,255,0) 40%),#1B2223;border:1px solid rgba(255,255,255,.09);border-radius:20px;padding:18px 20px;
box-shadow:inset 0 1px 0 rgba(255,255,255,.08)}
.m{color:#7F8786;font-size:12.5px}.ey{color:#F79C7C;font-size:11px;font-weight:700;letter-spacing:.22em;text-transform:uppercase}
.cover{display:flex;flex-wrap:wrap;gap:20px;align-items:center;justify-content:space-between;padding:26px}
.brand{display:flex;align-items:center;gap:18px;flex:1 1 480px;min-width:0}.brand p{word-break:break-all}.wm{display:block;margin-bottom:10px}
.tier{text-align:right;margin-left:auto}.tier .t{font-size:54px;font-weight:800;line-height:1;letter-spacing:-.03em}
.verdict{margin-top:18px;border-top:1px solid rgba(255,255,255,.08);padding-top:16px}
.badge{display:inline-block;border-radius:999px;padding:3px 12px;font-weight:700;font-size:12px;color:#0F1114}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin-top:14px}
.facts div{border:1px solid rgba(255,255,255,.07);border-radius:14px;padding:10px 12px;background:rgba(255,255,255,.025)}
.facts dt{font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;color:#7F8786}.facts dd{margin:3px 0 0;color:#E3E1DC;font-size:13.5px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px;margin-top:16px}
.grid .card h4{margin:0 0 10px;font-size:10.5px;letter-spacing:.16em;text-transform:uppercase;color:#7F8786}
.donut{display:flex;align-items:center;gap:14px}.seg{transition:opacity .2s}.donut svg:hover .seg{opacity:.4}.donut svg .seg:hover{opacity:1}
.dc{font-size:20px;font-weight:800;fill:#fff}.ds{font-size:8.5px;fill:#7F8786;letter-spacing:.12em}
.lg{list-style:none;margin:0;padding:0;font-size:13px;flex:1}.lg li{display:flex;align-items:center;gap:8px;padding:3px 0;color:#C8CBC8}
.lg i,.key i{display:inline-block;width:10px;height:10px;border-radius:50%}.lg b{margin-left:auto;color:#fff}
.stack{display:flex;height:14px;border-radius:999px;overflow:hidden;background:rgba(255,255,255,.06);margin:6px 0 12px}.stack span{height:100%}
.strip{display:grid;gap:6px;margin:4px 0 14px}.strip div{border-radius:12px;padding:10px;border:1px solid rgba(255,255,255,.07);background:rgba(255,255,255,.02)}
.strip div i{display:block;height:8px;border-radius:999px;margin-bottom:8px}.strip b{color:#fff;font-size:13px}.strip p{margin:4px 0 0;font-size:12.5px;color:#A7ADAC}
.bul{list-style:none;margin:0;padding:0}.bul li{padding:10px 12px;border-radius:14px;transition:background .2s}.bul li:hover{background:rgba(255,255,255,.05)}
.bl{display:flex;justify-content:space-between;gap:8px;font-size:13.5px;margin-bottom:8px}.bl small{color:#7F8786;margin-left:8px}
.flag{font-style:normal;font-size:11px;font-weight:700;color:#EF6B6B;border:1px solid rgba(239,107,107,.4);border-radius:999px;padding:1px 8px}
.bar{position:relative;height:12px;border-radius:999px;background:rgba(255,255,255,.06)}.bm{position:absolute;left:0;top:0;bottom:0;border-radius:999px}
.bh{position:absolute;top:50%;width:15px;height:15px;border:2px solid;border-radius:50%;background:#111617;transform:translate(-50%,-50%)}
.bt{position:absolute;top:-6px;width:2px;height:24px;background:#F4EEE7;transform:translateX(-50%);border-radius:2px}
.bv{margin:6px 0 0;font-size:12px;color:#A7ADAC;max-height:0;overflow:hidden;transition:max-height .3s}.bul li:hover .bv{max-height:40px}
.key i{margin:0 4px 0 12px;vertical-align:-1px}.key i:first-child{margin-left:0}.k1{background:#F47A59;width:20px!important;height:8px!important;border-radius:999px!important}
.k2{border:2px solid #F47A59}.k3{background:#F4EEE7;width:2px!important;height:12px!important;border-radius:1px!important}
.sc{width:100%;height:auto}.ax{stroke:rgba(255,255,255,.15)}.gr{stroke:rgba(255,255,255,.05)}.pt{transition:r .15s}.pt:hover{r:9}
.tw{overflow-x:auto}table{border-collapse:separate;border-spacing:0;width:100%;margin:8px 0;font-size:13px}
th{text-align:left;font-size:10.5px;letter-spacing:.12em;text-transform:uppercase;color:#7F8786;font-weight:600;padding:8px 10px;border-bottom:1px solid rgba(255,255,255,.1)}
td{padding:8px 10px;border-bottom:1px solid rgba(255,255,255,.06);vertical-align:top;color:#C8CBC8}tr:hover td{background:rgba(255,255,255,.025)}
ul.r{list-style:none;padding:0;margin:0}ul.r li{border:1px solid rgba(255,255,255,.07);border-radius:14px;padding:10px 12px;margin-bottom:8px;background:rgba(255,255,255,.02)}
ul.r li b{color:#fff}.sev{font-size:10.5px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;border-radius:999px;padding:1px 8px;margin-right:6px}
ol{padding-left:22px}li{margin:3px 0}.foot{margin-top:30px;padding-top:14px;border-top:1px solid rgba(255,255,255,.08);display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
@media (max-width:640px){body{margin:0;border-radius:0;padding:16px}.tier{text-align:left}}
"""

SEV = {"indicator": ("Raised concern", COLOURS["RED"]), "missing": ("Evidence gap", COLOURS["AMBER"]), "note": ("Note", COLOURS["GREY"]), "ok": ("Looked fine", COLOURS["GREEN"])}


def render_html(r: dict) -> str:
    o, s = r.get("outcome", {}), r.get("session", {})
    pl = r.get("plain_language") or {}
    lvl = str(o.get("risk_level", "")).upper()
    fams = r.get("families") or []
    cs = r.get("challenge_summary") or {}
    reasons = r.get("reasons", [])
    idn = r.get("identity") or {}
    sa = r.get("session_analysis") or {}

    parts = [f"<header class='card cover'><div class=brand>{_logo(78)}<div>{_wordmark()}<div class=ey>Officer · Verification report</div>"
             f"<h1>Session <b>summary report</b></h1><p class=m>Session {e(str(s.get('id', '')))} · generated {e(str(r.get('generated_at', '')))} · {e(str(r.get('snapshot', '')))}</p></div></div>"
             f"<div class=tier><div class=m>RISK LEVEL</div><div class=t style='color:{_c(lvl)}'>{e(lvl)}</div></div>"
             f"<div class=verdict style='flex-basis:100%'><span class=badge style='background:{_c(lvl)}'>{e(lvl)}</span> <b style='color:#fff;font-size:17px'>{e(str(o.get('headline', '')))}</b>"
             f"<p>{e(str(o.get('summary', '')))}</p><dl class=facts>"
             + "".join(f"<div><dt>{e(k)}</dt><dd>{e(str(v))}</dd></div>" for k, v in [
                 ("Rule applied", f"{o.get('rule', '')}: {o.get('rule_text', '')}"), ("Indicators raised", ", ".join(o.get("indicators") or []) or "None"),
                 ("Evidence completeness", o.get("evidence_completeness", "")), ("Policy", s.get("policy_version", ""))])
             + "</dl><p class=m>Decision support only. A human officer decides.</p></div></header>"]

    # at a glance
    tiles = []
    if fams:
        cnt = lambda st: sum(1 for f in fams if str(f.get("status")).lower() == st)
        tiles.append("<div class=card><h4>Checks by colour</h4>" + _donut([("Green", cnt("green"), COLOURS["GREEN"]), ("Amber", cnt("amber"), COLOURS["AMBER"]),
                     ("Red", cnt("red"), COLOURS["RED"]), ("Grey (no evidence)", cnt("grey"), COLOURS["GREY"])], lvl, f"{len(fams)} CHECKS") + "</div>")
    if cs:
        tot, ps, fl, un = challenge_counts(cs)
        tiles.append("<div class=card><h4>Challenge-response</h4>" + _donut([("Passed", ps, COLOURS["GREEN"]), ("Failed", fl, COLOURS["RED"]),
                     ("Not measured", un, COLOURS["GREY"])], f"{ps}/{tot}", "PASSED") + "</div>")
    tiles.append("<div class=card><h4>Why this colour</h4>" + _stack([(SEV[k][0], sum(1 for x in reasons if x.get("severity") == k), SEV[k][1]) for k in SEV]) + "</div>")
    if idn.get("face_match"):
        fm = idn["face_match"]
        tiles.append("<div class=card><h4>Face match</h4>" + _gauge(fm.get("median_similarity"), fm.get("min_similarity"), fm.get("threshold")) + "</div>")
    parts.append("<h2>At a glance</h2><div class=grid>" + "".join(tiles) + "</div>")

    if fams:
        strip = "".join(f"<div><i style='background:{_c(f.get('status'))}'></i><b>{e(str(f.get('label', '')))}</b> <span class=m>{e(str(f.get('status', '')).upper())} · "
                        f"score {e(_n(f.get('score')))} · {e(str(f.get('samples')))} samples{' · positively confirmed' if f.get('positive') else ''}</span>"
                        f"<p>{e(str(f.get('explain', '')))}</p></div>" for f in fams)
        parts.append(f"<h2>Checks</h2><div class=strip style='grid-template-columns:repeat(auto-fit,minmax(220px,1fr))'>{strip}</div>"
                     + _table(["Check", "Colour", "Score", "Samples", "Positive"], [[f["label"], str(f["status"]).upper(), f.get("score"), f.get("samples"), "yes" if f.get("positive") else ""] for f in fams]))
    parts.append("<h2>Reasons</h2><ul class=r>" + "".join(
        f"<li><span class=sev style='background:{SEV.get(x.get('severity'), ('', COLOURS['GREY']))[1]};color:#0F1114'>{e(str(x.get('severity', '')))}</span>"
        f"<b>{e(str(x.get('title', '')))}</b>: {e(str(x.get('detail', '')))}</li>" for x in reasons) + "</ul>")
    if r.get("detectors"):
        parts.append("<h2>Detectors</h2><div class=card>" + _bullets(r["detectors"]) + "</div>"
                     + _table(["Detector", "Status", "Samples (usable)", "Median", "Highest", "Threshold", "Flagged"],
                              [[d["label"], d["status"], f"{d['samples']} ({d.get('usable_samples')})", _n(d.get("median_score"), 3), _n(d.get("highest_score"), 3), _n(d.get("threshold"), 3), "yes" if d.get("flagged") else "no"] for d in r["detectors"]]))
    if sa.get("challenges_over_time"):
        parts.append(f"<h2>Over the length of the session</h2><div class=card><p class=m>Ran for {e(str(sa.get('duration_seconds')))} s; median reaction {e(_n((sa.get('median_response_ms') or 0) / 1000 if sa.get('median_response_ms') is not None else None, 1))} s.</p>"
                     + _scatter(sa["challenges_over_time"], sa.get("median_response_ms")) + "</div>")
    parts.append("<h2>Next steps</h2><ol>" + "".join(f"<li>{e(str(x))}</li>" for x in r.get("next_steps", [])) + "</ol>")
    if r.get("challenges"):
        parts.append("<h2>Challenges</h2>" + _table(["#", "Type", "Result", "Reason"], [[c["number"], c["type"], c["result"], c.get("reason")] for c in r["challenges"]]))
    parts.append("<h2>Session</h2>" + _table(["Field", "Value"], [[k, v] for k, v in s.items()]))
    if r.get("timeline"):
        parts.append("<h2>Timeline</h2>" + _table(["Time", "Event", "Detail"], [[t["time"], t["event"], t["detail"]] for t in r["timeline"]]))
    ei = r.get("evidence_integrity", {})
    parts.append(f"<h2>Evidence log</h2><p>{e(str(ei.get('events_checked')))} events checked; chain valid: {e(str(ei.get('chain_valid')))}. {e(str(ei.get('note', '')))}</p>"
                 f"<p class=m style='word-break:break-all'>Report SHA-256 {e(str((r.get('integrity') or {}).get('report_sha256', '')))}</p>")
    parts.append("<h2>Limitations</h2><ul>" + "".join(f"<li>{e(x)}</li>" for x in r.get("limitations", [])) + "</ul>")
    if pl:
        parts.append("<h2>In plain words</h2><div class=card>" + f"<p>{e(str(pl.get('overall', '')))}</p><h3>What the colours mean</h3>"
                     + "".join(f"<p><b style='color:{_c(x['colour'])}'>{e(x['colour'])}</b> - {e(x['meaning'])}</p>" for x in pl.get("colour_legend", []))
                     + "<h3>What each check found</h3>" + "".join(f"<p><b style='color:{_c(x['colour'])}'>{e(x['colour'])}</b> <b>{e(x['check'])}</b>: {e(x['in_plain_words'])}</p>" for x in pl.get("by_check", []))
                     + f"<h3>How this result was decided</h3><p>{e(str(pl.get('how_decided', '')))}</p><h3>What to do now</h3><ol>"
                     + "".join(f"<li>{e(str(x))}</li>" for x in pl.get("what_to_do", [])) + "</ol></div>")
    parts.append("<div class='foot m'><span><b style='color:#A7ADAC;letter-spacing:.2em'>SATYAPAN</b> · Verify · Trust · Protect</span><span>Decision support, not a final KYC decision.</span></div>")
    return (f"<!doctype html><html lang=en><head><meta charset=utf-8><title>Satyapan report</title><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<style>{CSS}</style></head><body>{''.join(parts)}</body></html>")
