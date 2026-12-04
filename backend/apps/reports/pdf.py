"""PDF version of the officer report (reportlab, pure Python). Ends with the plain-language explanation.

Styled like the Satyapan web app: charcoal pages, coral accents, sand table headers, the hexagon brand mark, and vector
charts (donuts, stacked bar, gauge, detector bullets, reaction-time scatter) drawn only from the report's own numbers."""
import io
import math
from xml.sax.saxutils import escape

from apps.reports.html import challenge_counts

COLOURS = {"GREEN": "#82CBA8", "AMBER": "#E8B65A", "RED": "#EF6B6B", "GREY": "#7F8786"}
PAGE, SURFACE, SURFACE2, LINE = "#111617", "#1B2223", "#252C2D", "#323a3b"
CORAL, IVORY, SAND, MUTED, TEXT, CARBON = "#F47A59", "#F4EEE7", "#D9B47A", "#7F8786", "#E3E1DC", "#0F1114"


def _t(v, n: int = 600) -> str:
    """Text safe for reportlab's built-in Latin-1 fonts and its XML-like paragraph markup."""
    s = "-" if v is None else str(v)
    s = s.replace("—", "-").replace("–", "-").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("·", "|")
    s = s.encode("latin-1", "replace").decode("latin-1")
    return escape(s[:n])


def _n(v, d: int = 2) -> str:
    return "n/a" if v is None else (f"{v:.{d}f}" if isinstance(v, (int, float)) else str(v))


def draw_mark(c, x: float, y: float, size: float, brackets: bool = True, bg: str = PAGE) -> None:
    """The hexagon mark at (x, y) = bottom-left, `size` wide, on a dark background `bg` (its gaps are painted in that colour)."""
    from reportlab.lib import colors
    from apps.reports import brand
    H = colors.HexColor
    s = size / (128 if brackets else 100)
    ox, oy = (x + 14 * s, y + 14 * s) if brackets else (x, y)
    P = lambda px, py: (ox + px * s, oy + (100 - py) * s)  # SVG coordinates (y down) -> PDF

    def poly(pts):
        p = c.beginPath(); p.moveTo(*P(*pts[0])); [p.lineTo(*P(*q)) for q in pts[1:]]; p.close()
        return p
    c.saveState()
    c.setLineJoin(1); c.setLineCap(1)
    for i, col in enumerate(brand.SEGMENT_COLOURS):
        c.saveState()
        c.clipPath(poly(brand.region(i)), stroke=0, fill=0)
        c.setFillColor(H(col)); c.setStrokeColor(H(col)); c.setLineWidth(7 * s)
        c.drawPath(poly(brand.hexagon()), stroke=1, fill=1)
        c.restoreState()
    c.setStrokeColor(H(bg)); c.setLineWidth(4.5 * s); c.setLineCap(0)
    for a in brand.CUTS:
        (sx, sy), (ex, ey) = brand.cut(a)
        c.line(*P(sx, sy), *P(sx + (ex - sx) * 0.6, sy + (ey - sy) * 0.6))
    c.setLineWidth(3 * s)
    c.setFillColor(H(bg)); c.setStrokeColor(H(bg)); c.drawPath(poly(brand.core(19)), stroke=1, fill=1)
    c.setFillColor(H(CARBON)); c.setStrokeColor(H(CARBON)); c.drawPath(poly(brand.core(16)), stroke=1, fill=1)
    c.setStrokeColor(H(IVORY)); c.setLineWidth(4.6 * s); c.setLineCap(1)
    ck = c.beginPath(); ck.moveTo(*P(*brand.CHECK[0])); [ck.lineTo(*P(*q)) for q in brand.CHECK[1:]]; c.drawPath(ck, stroke=1, fill=0)
    if brackets:
        c.setLineWidth(4 * s)
        for pts, col in (([(-8, 12), (-8, -8), (12, -8)], IVORY), ([(88, -8), (108, -8), (108, 12)], "#8A8F93"),
                         ([(-8, 88), (-8, 108), (12, 108)], "#8A8F93"), ([(88, 108), (108, 108), (108, 88)], "#8A8F93")):
            c.setStrokeColor(H(col))
            p = c.beginPath(); p.moveTo(*P(*pts[0])); [p.lineTo(*P(*q)) for q in pts[1:]]; c.drawPath(p, stroke=1, fill=0)
    c.restoreState()


def render_pdf(r: dict) -> bytes:
    from reportlab.graphics.shapes import Circle, Drawing, Line, Path, Rect, String, Wedge
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Flowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    H = colors.HexColor
    ss = getSampleStyleSheet()
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.5, leading=13.5, textColor=H(TEXT))
    small = ParagraphStyle("s", parent=body, fontSize=8, leading=10.5, textColor=H(MUTED))
    cell = ParagraphStyle("c", parent=body, fontSize=8, leading=10, textColor=H("#C8CBC8"))
    headcell = ParagraphStyle("hc", parent=cell, textColor=H(SAND), fontName="Helvetica-Bold", fontSize=7.2)
    eyebrow = ParagraphStyle("ey", parent=body, fontSize=7.5, textColor=H("#F79C7C"), fontName="Helvetica-Bold")
    h1 = ParagraphStyle("h1", parent=body, fontSize=22, leading=25, textColor=H("#FFFFFF"), fontName="Helvetica")
    h3 = ParagraphStyle("h3", parent=body, fontSize=10.5, leading=14, spaceBefore=6, spaceAfter=2, textColor=H("#FFFFFF"), fontName="Helvetica-Bold")
    W = A4[0] - 30 * mm

    class Head(Flowable):
        """Section heading with the coral marker used on the website."""
        def __init__(self, text):
            super().__init__(); self.text = text
        def wrap(self, aw, ah):
            return aw, 26
        def draw(self):
            c = self.canv
            c.setFillColor(H(CORAL)); c.roundRect(0, 5, 3, 13, 1.5, stroke=0, fill=1)
            c.setFillColor(H("#FFFFFF")); c.setFont("Helvetica-Bold", 12.5); c.drawString(10, 7, _t(self.text).replace("&amp;", "&"))

    def P(x, st=body):
        return Paragraph(_t(x), st)

    def card(flows, pad=10):
        t = Table([[f] for f in flows], colWidths=[W])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), H(SURFACE)), ("ROUNDEDCORNERS", [10, 10, 10, 10]), ("BOX", (0, 0), (-1, -1), 0.6, H(LINE)),
                               ("LEFTPADDING", (0, 0), (-1, -1), pad), ("RIGHTPADDING", (0, 0), (-1, -1), pad), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
        return t

    def table(head, rows, widths, colour_col=None):
        data = [[Paragraph(_t(h).upper(), headcell) for h in head]] + [[Paragraph(_t(c, 300), cell) for c in row] for row in rows]
        t = Table(data, colWidths=[w * W for w in widths], repeatRows=1)
        st = [("BACKGROUND", (0, 0), (-1, 0), H(SURFACE2)), ("BACKGROUND", (0, 1), (-1, -1), H(SURFACE)), ("LINEBELOW", (0, 0), (-1, -1), 0.4, H(LINE)),
              ("ROUNDEDCORNERS", [8, 8, 8, 8]), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
              ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
        if colour_col is not None:
            for i, row in enumerate(rows, 1):
                c = COLOURS.get(str(row[colour_col]).upper())
                if c:
                    st.append(("BACKGROUND", (colour_col, i), (colour_col, i), H(c)))
                    st.append(("TEXTCOLOR", (colour_col, i), (colour_col, i), H(CARBON)))
        t.setStyle(TableStyle(st))
        return t

    # ------------------------------------------------------------------------------------------ charts
    def donut(parts, centre, sub, w=0.47 * W, h=88):
        d = Drawing(w, h)
        total = sum(v for _, v, _ in parts)
        cx, cy, R = 44, h / 2, 36
        if total:
            ang = 90.0
            for _, v, col in parts:
                if not v:
                    continue
                sweep = 360.0 * v / total
                d.add(Wedge(cx, cy, R, ang - sweep + (1.5 if total > 1 else 0), ang, radius1=24, fillColor=H(col), strokeColor=None))
                ang -= sweep
        else:
            d.add(Wedge(cx, cy, R, 0, 359.9, radius1=24, fillColor=H(SURFACE2), strokeColor=None))
        d.add(String(cx, cy - 2, _t(centre), fontName="Helvetica-Bold", fontSize=13 if len(str(centre)) <= 4 else 9.5, fillColor=H("#FFFFFF"), textAnchor="middle"))
        d.add(String(cx, cy - 12, _t(sub), fontName="Helvetica", fontSize=6, fillColor=H(MUTED), textAnchor="middle"))
        for i, (label, v, col) in enumerate(parts):
            y = h - 16 - i * 15
            d.add(Circle(92, y + 3, 3.5, fillColor=H(col), strokeColor=None))
            d.add(String(100, y, _t(label), fontName="Helvetica", fontSize=7.5, fillColor=H("#C8CBC8")))
            d.add(String(w - 6, y, str(v), fontName="Helvetica-Bold", fontSize=8, fillColor=H("#FFFFFF"), textAnchor="end"))
        return d

    def stack(parts, w=0.47 * W, h=88):
        d = Drawing(w, h)
        total = sum(v for _, v, _ in parts) or 1
        x, y0 = 4, h - 16
        d.add(Rect(4, y0, w - 8, 9, rx=4.5, ry=4.5, fillColor=H(SURFACE2), strokeColor=None))
        for _, v, col in parts:
            if v:
                ww = (w - 8) * v / total
                d.add(Rect(x, y0, ww, 9, fillColor=H(col), strokeColor=None)); x += ww
        for i, (label, v, col) in enumerate(parts):
            y = y0 - 16 - i * 14
            d.add(Circle(8, y + 3, 3.5, fillColor=H(col), strokeColor=None))
            d.add(String(16, y, _t(label), fontName="Helvetica", fontSize=7.5, fillColor=H("#C8CBC8")))
            d.add(String(w - 6, y, str(v), fontName="Helvetica-Bold", fontSize=8, fillColor=H("#FFFFFF"), textAnchor="end"))
        return d

    def gauge(median, low, thr, w=0.47 * W, h=88):
        d = Drawing(w, h)
        cx, cy, R = w / 2, 20, 52
        d.add(Wedge(cx, cy, R, 0, 180, radius1=R - 9, fillColor=H(SURFACE2), strokeColor=None))
        col = COLOURS["GREY"] if median is None else (COLOURS["GREEN"] if thr is not None and median >= thr else COLOURS["AMBER"])
        if median is not None:
            v = max(0.0, min(1.0, float(median)))
            if v > 0:
                d.add(Wedge(cx, cy, R, 180 - 180 * v, 180, radius1=R - 9, fillColor=H(col), strokeColor=None))
        pt = lambda v, rr: (cx + rr * math.cos(math.pi * (1 - max(0.0, min(1.0, float(v))))), cy + rr * math.sin(math.pi * (1 - max(0.0, min(1.0, float(v))))))
        if thr is not None:
            (x1, y1), (x2, y2) = pt(thr, R - 12), pt(thr, R + 5)
            d.add(Line(x1, y1, x2, y2, strokeColor=H(IVORY), strokeWidth=1.6))
        if low is not None:
            x, y = pt(low, R - 4.5)
            d.add(Circle(x, y, 3, fillColor=H(PAGE), strokeColor=H(CORAL), strokeWidth=1.5))
        d.add(String(cx, cy + 4, _n(median), fontName="Helvetica-Bold", fontSize=14, fillColor=H("#FFFFFF"), textAnchor="middle"))
        d.add(String(cx, cy - 7, "MEDIAN SIMILARITY", fontName="Helvetica", fontSize=5.5, fillColor=H(MUTED), textAnchor="middle"))
        d.add(String(cx, 2, _t(f"needs {_n(thr)} | lowest {_n(low)}"), fontName="Helvetica", fontSize=6.5, fillColor=H(MUTED), textAnchor="middle"))
        return d

    def bullets(dets, W=W - 24):
        rowh = 30
        d = Drawing(W, rowh * len(dets) + 18)
        for i, x in enumerate(dets):
            y = d.height - (i + 1) * rowh
            mx = max(1.0, x.get("highest_score") or 0, x.get("threshold") or 0)
            col = COLOURS["RED"] if x.get("flagged") else (COLOURS["GREY"] if x.get("median_score") is None else CORAL)
            bw = W - 170
            X = lambda v: 160 + bw * (v / mx)
            d.add(String(0, y + 10, _t(x.get("label", ""), 40), fontName="Helvetica", fontSize=8.5, fillColor=H(TEXT)))
            d.add(String(0, y + 1, _t(f"{x.get('status')}{' | FLAGGED' if x.get('flagged') else ''}"), fontName="Helvetica", fontSize=6.5,
                         fillColor=H(COLOURS["RED"] if x.get("flagged") else MUTED)))
            d.add(Rect(160, y + 6, bw, 8, rx=4, ry=4, fillColor=H(SURFACE2), strokeColor=None))
            if x.get("median_score") is not None and x["median_score"] > 0:
                d.add(Rect(160, y + 6, bw * x["median_score"] / mx, 8, rx=4, ry=4, fillColor=H(col), strokeColor=None))
            if x.get("highest_score") is not None:
                d.add(Circle(X(x["highest_score"]), y + 10, 4.5, fillColor=H(PAGE), strokeColor=H(col), strokeWidth=1.6))
            if x.get("threshold") is not None:
                d.add(Line(X(x["threshold"]), y + 2, X(x["threshold"]), y + 18, strokeColor=H(IVORY), strokeWidth=1.4))
            d.add(String(W, y - 4, _t(f"median {_n(x.get('median_score'))}  highest {_n(x.get('highest_score'))}  threshold {_n(x.get('threshold'))}  samples {x.get('samples')} ({x.get('usable_samples')} usable)"),
                         fontName="Helvetica", fontSize=6.3, fillColor=H(MUTED), textAnchor="end"))
        d.add(Rect(160, 4, 14, 5, rx=2.5, ry=2.5, fillColor=H(CORAL), strokeColor=None)); d.add(String(178, 4, "median", fontSize=6.5, fillColor=H(MUTED)))
        d.add(Circle(222, 6.5, 3.5, fillColor=H(PAGE), strokeColor=H(CORAL), strokeWidth=1.4)); d.add(String(229, 4, "highest", fontSize=6.5, fillColor=H(MUTED)))
        d.add(Line(270, 2, 270, 11, strokeColor=H(IVORY), strokeWidth=1.4)); d.add(String(275, 4, "threshold", fontSize=6.5, fillColor=H(MUTED)))
        return d

    def scatter(items, median_ms, W=W - 24):
        pts = [c for c in items if c.get("response_ms") is not None]
        h, L, B = 160, 34, 30
        d = Drawing(W, h)
        xmax = max(1, max(c.get("at_s") or 0 for c in pts)) * 1.05
        ymax = max(1.0, max(c["response_ms"] / 1000 for c in pts)) * 1.15
        X = lambda v: L + (W - L - 6) * v / xmax
        Y = lambda v: B + (h - B - 8) * v / ymax
        for t in range(5):
            v = ymax * t / 4
            d.add(Line(L, Y(v), W - 4, Y(v), strokeColor=H(SURFACE2), strokeWidth=0.6))
            d.add(String(L - 4, Y(v) - 2, f"{v:.1f}s", fontSize=6, fillColor=H(MUTED), textAnchor="end"))
        for t in range(6):
            v = xmax / 1.05 * t / 5
            d.add(String(X(v), B - 9, f"{v:.0f}s", fontSize=6, fillColor=H(MUTED), textAnchor="middle"))
        d.add(Line(L, B, W - 4, B, strokeColor=H(LINE), strokeWidth=0.8))
        d.add(String((W + L) / 2, 3, "seconds into the session", fontSize=6.5, fillColor=H(MUTED), textAnchor="middle"))
        if median_ms is not None:
            d.add(Line(L, Y(median_ms / 1000), W - 4, Y(median_ms / 1000), strokeColor=H(CORAL), strokeWidth=0.9, strokeDashArray=[3, 3]))
            d.add(String(W - 6, Y(median_ms / 1000) + 3, "median", fontSize=6.5, fillColor=H(CORAL), textAnchor="end"))
        for c in pts:
            res = c.get("result") or c.get("status")
            col = COLOURS["GREEN"] if res == "passed" else COLOURS["RED"] if res == "failed" else COLOURS["AMBER"]
            d.add(Circle(X(c.get("at_s") or 0), Y(c["response_ms"] / 1000), 4, fillColor=H(col), strokeColor=H(PAGE), strokeWidth=1.2))
        return d

    # ------------------------------------------------------------------------------------------ content
    o, s = r.get("outcome", {}), r.get("session", {})
    pl = r.get("plain_language") or {}
    lvl = str(o.get("risk_level", "")).upper()
    tier = COLOURS.get(lvl, MUTED)
    fams = r.get("families") or []
    cs = r.get("challenge_summary") or {}
    reasons = r.get("reasons", [])
    idn = r.get("identity") or {}
    sa = r.get("session_analysis") or {}

    class Mark(Flowable):
        def __init__(self, size):
            super().__init__(); self.size = size
        def wrap(self, aw, ah):
            return self.size, self.size
        def draw(self):
            draw_mark(self.canv, 0, 0, self.size, bg=SURFACE)

    cover = Table([[Mark(64), [Paragraph("OFFICER  |  VERIFICATION REPORT", eyebrow), Spacer(1, 3), Paragraph('Session <b>summary report</b>', h1),
                                   P(f"Session {s.get('id', '')}", small), P(f"Generated {r.get('generated_at', '')} | {r.get('snapshot', '')} | report v{r.get('report_version', '')}", small)],
                    [Paragraph("RISK LEVEL", ParagraphStyle("rl", parent=small, alignment=2)),
                     Paragraph(f'<font color="{tier}" size="26"><b>{_t(lvl)}</b></font>', ParagraphStyle("tv", parent=body, alignment=2, leading=28))]]],
                  colWidths=[0.16 * W, 0.56 * W, 0.28 * W])
    cover.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("BACKGROUND", (0, 0), (-1, -1), H(SURFACE)), ("ROUNDEDCORNERS", [12, 12, 12, 12]),
                               ("BOX", (0, 0), (-1, -1), 0.6, H(LINE)), ("TOPPADDING", (0, 0), (-1, -1), 14), ("BOTTOMPADDING", (0, 0), (-1, -1), 14)]))
    banner = Table([[Paragraph(f'<font color="{CARBON}" size="14"><b>{_t(lvl)}</b></font>', body),
                     Paragraph(f'<font color="{CARBON}"><b>{_t(o.get("headline", ""), 400)}</b></font>', body)]], colWidths=[0.18 * W, 0.82 * W])
    banner.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), H(tier)), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ROUNDEDCORNERS", [10, 10, 10, 10]),
                                ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8), ("LEFTPADDING", (0, 0), (-1, -1), 10)]))
    facts = Table([[Paragraph(f'<font color="{MUTED}" size="6.5">{_t(k).upper()}</font><br/>{_t(v, 300)}', cell) for k, v in [
        ("Rule applied", f"{o.get('rule', '')}: {o.get('rule_text', '')}"), ("Indicators raised", ", ".join(o.get("indicators") or []) or "None"),
        ("Evidence completeness", o.get("evidence_completeness", "")), ("Policy", s.get("policy_version", ""))]]], colWidths=[W / 4] * 4)
    facts.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), H(SURFACE)), ("BOX", (0, 0), (-1, -1), 0.6, H(LINE)), ("INNERGRID", (0, 0), (-1, -1), 0.6, H(LINE)),
                               ("ROUNDEDCORNERS", [10, 10, 10, 10]), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    el = [cover, Spacer(1, 10), banner, Spacer(1, 8), P(o.get("summary", "")), Spacer(1, 6), facts, Spacer(1, 4),
          P("Decision support only: a human officer makes the decision.", small)]

    # at a glance
    tiles = []
    if fams:
        cnt = lambda st: sum(1 for f in fams if str(f.get("status")).lower() == st)
        tiles.append(("CHECKS BY COLOUR", donut([("Green", cnt("green"), COLOURS["GREEN"]), ("Amber", cnt("amber"), COLOURS["AMBER"]), ("Red", cnt("red"), COLOURS["RED"]),
                                                ("Grey", cnt("grey"), COLOURS["GREY"])], lvl, f"{len(fams)} CHECKS")))
    if cs:
        tot, ps, fl, un = challenge_counts(cs)
        tiles.append(("CHALLENGE-RESPONSE", donut([("Passed", ps, COLOURS["GREEN"]), ("Failed", fl, COLOURS["RED"]),
                                                   ("Not measured", un, COLOURS["GREY"])], f"{ps}/{tot}", "PASSED")))
    sev = [("Raised concerns", "indicator", COLOURS["RED"]), ("Evidence gaps", "missing", COLOURS["AMBER"]), ("Notes", "note", COLOURS["GREY"]), ("Looked fine", "ok", COLOURS["GREEN"])]
    tiles.append(("WHY THIS COLOUR", stack([(lab, sum(1 for x in reasons if x.get("severity") == k), col) for lab, k, col in sev])))
    if idn.get("face_match"):
        fm = idn["face_match"]
        tiles.append(("FACE MATCH", gauge(fm.get("median_similarity"), fm.get("min_similarity"), fm.get("threshold"))))
    el.append(Head("At a glance"))
    for i in range(0, len(tiles), 2):
        row = tiles[i:i + 2]
        cells = [[Paragraph(f'<font color="{MUTED}" size="6.5"><b>{t}</b></font>', cell), Spacer(1, 4), dr] for t, dr in row]
        g = Table([cells + [""] * (2 - len(cells))], colWidths=[W / 2] * 2)
        g.setStyle(TableStyle([("BACKGROUND", (0, 0), (len(cells) - 1, 0), H(SURFACE)), ("BOX", (0, 0), (len(cells) - 1, 0), 0.6, H(LINE)),
                               ("INNERGRID", (0, 0), (len(cells) - 1, 0), 3, H(PAGE)), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("ROUNDEDCORNERS", [10, 10, 10, 10])]))
        el += [g, Spacer(1, 6)]

    el += [Head("Session"), table(["Field", "Value"], [[k, v] for k, v in s.items()], [0.3, 0.7])]
    if fams:
        el += [Head("Checks (colour per evidence family)"),
               table(["Check", "Colour", "Score", "Samples", "Positive", "What it means"],
                     [[f["label"], str(f["status"]).upper(), f.get("score"), f.get("samples"), "yes" if f.get("positive") else "", f.get("explain", "")] for f in fams],
                     [0.16, 0.09, 0.07, 0.1, 0.09, 0.49], colour_col=1)]
    el.append(Head("Reasons"))
    for x in reasons:
        col = dict((k, c) for _, k, c in sev).get(x.get("severity"), MUTED)
        el.append(Paragraph(f'<font color="{col}"><b>[{_t(x.get("severity", ""))}]</b></font> <b>{_t(x.get("title", ""))}</b>: {_t(x.get("detail", ""))}', body))
    el.append(Head("Next steps"))
    for i, x in enumerate(r.get("next_steps", []), 1):
        el.append(Paragraph(f'<font color="{CORAL}"><b>{i}.</b></font> {_t(x)}', body))

    if sa:
        el.append(Head("Session-length analysis"))
        el.append(P(f"Duration: {sa.get('duration_seconds')} s. Median challenge response time: {sa.get('median_response_ms')} ms. Challenge stats: {sa.get('challenge_stats')}"))
        if sa.get("coverage"):
            el.append(P(f"Media coverage: {sa['coverage']}", small))
        if any(c.get("response_ms") is not None for c in sa.get("challenges_over_time") or []):
            el += [Spacer(1, 4), card([Paragraph(f'<font color="{MUTED}" size="6.5"><b>REACTION TIME PER CHALLENGE</b></font>  '
                                                 f'<font color="{COLOURS["GREEN"]}">passed</font>  <font color="{COLOURS["RED"]}">failed</font>  <font color="{COLOURS["AMBER"]}">other</font>', cell),
                                       scatter(sa["challenges_over_time"], sa.get("median_response_ms"))])]
    if r.get("challenges"):
        el += [Head("Challenges"), table(["#", "Type", "Result", "Reason"], [[c["number"], c["type"], c["result"], c.get("reason")] for c in r["challenges"]], [0.05, 0.2, 0.15, 0.6])]
    if idn:
        fm, rp = idn.get("face_match", {}), idn.get("reference_photo", {})
        el += [Head("Identity"),
               P(f"Start photo uploaded: {rp.get('uploaded')}; iris usable in start photo: {rp.get('iris_usable')}. Face match samples: {fm.get('samples')}, "
                 f"median similarity {fm.get('median_similarity')}, minimum {fm.get('min_similarity')} (threshold {fm.get('threshold')}).")]
        for it in idn.get("iris_scans", []):
            el.append(P(f"Iris scan: verdict {it.get('verdict')}, distance {it.get('hamming_distance')}", small))
    nw = r.get("network") or {}
    if nw:
        el += [Head("Network and camera"), P(f"IP addresses seen: {', '.join(str(i) for i in nw.get('ips_seen', [])) or 'none'}"),
               P(f"IP check: {nw.get('ip_check')}", small), P(f"Camera check: {nw.get('camera_check')}", small)]
    if r.get("detectors"):
        el += [Head("Detectors"), card([bullets(r["detectors"])]), Spacer(1, 6),
               table(["Detector", "Status", "Samples", "Median", "Highest", "Threshold"],
                     [[d["label"], d["status"], d["samples"], _n(d.get("median_score"), 3), _n(d.get("highest_score"), 3), _n(d.get("threshold"), 3)] for d in r["detectors"]], [0.3, 0.17, 0.1, 0.13, 0.13, 0.17])]
    if r.get("timeline"):
        el += [Head("Timeline"), table(["Time", "Event", "Detail"], [[t["time"], t["event"], t["detail"]] for t in r["timeline"]], [0.25, 0.3, 0.45])]
    ei = r.get("evidence_integrity", {})
    el += [Head("Evidence log"), P(f"{ei.get('events_checked')} events checked; hash chain valid: {ei.get('chain_valid')}. {ei.get('note', '')}"),
           P(f"Report SHA-256: {(r.get('integrity') or {}).get('report_sha256')}", small), Head("Limitations")]
    el += [P("- " + x, small) for x in r.get("limitations", [])]

    if pl:  # the last section: plain words
        el.append(Head("In plain words (no technical knowledge needed)"))
        el.append(P(pl.get("overall", "")))
        el.append(Paragraph("What the colours mean", h3))
        for x in pl.get("colour_legend", []):
            el.append(Paragraph(f'<font color="{COLOURS.get(str(x["colour"]).upper(), IVORY)}"><b>{_t(x["colour"])}</b></font> - {_t(x["meaning"])}', body))
        el.append(Paragraph("What each check found", h3))
        for x in pl.get("by_check", []):
            el.append(Paragraph(f'<font color="{COLOURS.get(str(x["colour"]).upper(), IVORY)}"><b>{_t(x["colour"])}</b></font> <b>{_t(x["check"])}</b>: {_t(x["in_plain_words"])}', body))
        el.append(Paragraph("How this result was decided", h3))
        el.append(P(pl.get("how_decided", "")))
        el.append(KeepTogether([Paragraph("What to do now", h3)] + [P(f"{i}. {x}") for i, x in enumerate(pl.get("what_to_do", []), 1)]))

    buf = io.BytesIO()

    def page(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(H(PAGE)); canvas.rect(0, 0, A4[0], A4[1], stroke=0, fill=1)
        canvas.setFillColor(H(CORAL)); canvas.rect(0, A4[1] - 3, A4[0], 3, stroke=0, fill=1)
        draw_mark(canvas, 15 * mm, 5.2 * mm, 9, brackets=False)
        canvas.setFont("Helvetica-Bold", 7.5); canvas.setFillColor(H("#A7ADAC"))
        canvas.drawString(15 * mm + 13, 7.6 * mm, "SATYAPAN")
        canvas.setFont("Helvetica", 7.5); canvas.setFillColor(H(MUTED))
        canvas.drawString(15 * mm + 58, 7.6 * mm, "Decision support, not a final KYC decision")
        canvas.drawRightString(A4[0] - 15 * mm, 7.6 * mm, f"Page {doc.page}")
        canvas.restoreState()

    SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm, bottomMargin=16 * mm,
                      title="Satyapan verification report", author="Satyapan").build(el, onFirstPage=page, onLaterPages=page)
    return buf.getvalue()
