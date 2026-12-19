"""One-page PDF reports that any page can offer as a download.

Each report has the same layout: a header with the app name and the data date, a row of key figures, a short
"what the numbers say" section written from the results, one or two charts with numbered captions, an inputs table,
and a footer with the sources and the disclaimer. Charts are drawn with matplotlib so the PDF needs no browser.
"""
from __future__ import annotations

import datetime as dt
from io import BytesIO

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle  # noqa: E402

NAVY, ACCENT, GREY = "#1F3A5F", "#2A78D6", "#6B7280"
PALETTE = ["#2A78D6", "#EB6834", "#1BAF7A", "#EDA100", "#8E5CD9", "#E34948"]

_styles = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=_styles["Title"], fontName="Helvetica-Bold", fontSize=16, textColor=colors.HexColor(NAVY),
                    alignment=0, spaceAfter=2)
SUB = ParagraphStyle("sub", parent=_styles["Normal"], fontName="Helvetica", fontSize=8.5, textColor=colors.HexColor(GREY), spaceAfter=6)
H2 = ParagraphStyle("h2", parent=_styles["Heading2"], fontName="Helvetica-Bold", fontSize=10, textColor=colors.HexColor(NAVY),
                    spaceBefore=6, spaceAfter=3)
BODY = ParagraphStyle("body", parent=_styles["Normal"], fontName="Helvetica", fontSize=8.5, leading=11)
CAP = ParagraphStyle("cap", parent=BODY, fontSize=7.5, textColor=colors.HexColor(GREY), spaceAfter=4)
FOOT = ParagraphStyle("foot", parent=BODY, fontSize=6.5, leading=8, textColor=colors.HexColor(GREY))


def chart_style() -> None:
    """A clean matplotlib look shared by every report chart."""
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#E5E7EB",
                         "grid.linewidth": 0.6, "axes.edgecolor": "#9CA3AF", "font.size": 8, "axes.titlesize": 9,
                         "axes.prop_cycle": matplotlib.cycler(color=PALETTE), "legend.frameon": False, "figure.dpi": 150})


def _png(fig) -> BytesIO:
    buf = BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf


def _table(rows: list[list[str]], widths: list[float], header: bool = True) -> Table:
    t = Table(rows, colWidths=widths)
    style = [("FONTNAME", (0, 0), (-1, -1), "Helvetica"), ("FONTSIZE", (0, 0), (-1, -1), 7),
             ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#E5E7EB")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
             ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY)), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                  ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    t.setStyle(TableStyle(style))
    return t


def pdf_report(title: str, subtitle: str, metrics: list[tuple[str, str]], takeaways: list[str],
               figures: list[tuple[object, str]], tables: list[tuple], sources: str) -> bytes:
    """Build the one-page report and return the PDF bytes.

    metrics: up to four (label, value) pairs shown as a band under the title.
    takeaways: short sentences generated from the results (no advice).
    figures: (matplotlib figure, caption) pairs; captions are numbered Fig 1, Fig 2, ...
    tables: (title, rows) or (title, rows, relative column widths); the first row is the header. Without widths the
            first column gets extra room.
    """
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.3 * cm, bottomMargin=1.2 * cm,
                            title=title, author="Finance & Risk Apps")
    width = A4[0] - 3.2 * cm
    story = [Paragraph(title, H1), Paragraph(f"{subtitle} · generated {dt.date.today():%d %b %Y}", SUB)]

    cells = [[Paragraph(f"<font size=7 color='{GREY}'>{k}</font><br/><font size=12 color='{NAVY}'><b>{v}</b></font>", BODY)
              for k, v in metrics[:4]]]
    band = Table(cells, colWidths=[width / max(len(cells[0]), 1)] * len(cells[0]))
    band.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F3F6FA")), ("TOPPADDING", (0, 0), (-1, -1), 5),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), 5), ("LINEABOVE", (0, 0), (-1, 0), 1.5, colors.HexColor(ACCENT))]))
    story += [band, Paragraph("What the numbers say", H2)]
    story += [Paragraph(f"• {t}", BODY) for t in takeaways]

    imgs = []
    slot = width / len(figures) if len(figures) > 1 else width * 0.62  # a single chart does not take the whole page
    for i, (fig, cap) in enumerate(figures, 1):
        w_in, h_in = fig.get_size_inches()
        w = slot - 0.2 * cm
        imgs.append([Image(_png(fig), width=w, height=w * h_in / w_in), Paragraph(f"<b>Fig {i}.</b> {cap}", CAP)])
    if imgs:
        story.append(Spacer(1, 6))
        grid = Table([[c[0] for c in imgs], [c[1] for c in imgs]], colWidths=[slot] * len(imgs), hAlign="LEFT")
        grid.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
        story.append(grid)

    for table in tables:
        name, rows = table[0], table[1]
        n = len(rows[0])
        rel = table[2] if len(table) > 2 else [2.2] + [1.0] * (n - 1)  # by default the first column holds names and gets more room
        story.append(Paragraph(name, H2))
        story.append(_table([[str(c) for c in r] for r in rows], [width * r_ / sum(rel) for r_ in rel]))

    story += [Spacer(1, 8), Paragraph(f"Sources: {sources}. Research and teaching tool built on public data; "
                                      "not investment advice and not an offer to trade.", FOOT)]
    doc.build(story)
    return buf.getvalue()
