"""Renders a Quotation to a one-or-more page A4 PDF in the Slate Navy & Warm Ivory style."""
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

from .models import CompanyProfile
from .utils import amount_in_words, format_inr

FONT_DIR = Path(__file__).resolve().parent / "static" / "quotations" / "fonts"
_fonts_ready = False


def _register_fonts():
    global _fonts_ready
    if _fonts_ready:
        return
    pdfmetrics.registerFont(TTFont("Pop", str(FONT_DIR / "Poppins-Regular.ttf")))
    pdfmetrics.registerFont(TTFont("Pop-M", str(FONT_DIR / "Poppins-Medium.ttf")))
    pdfmetrics.registerFont(TTFont("Pop-B", str(FONT_DIR / "Poppins-Bold.ttf")))
    pdfmetrics.registerFontFamily("Pop", normal="Pop", bold="Pop-M", italic="Pop", boldItalic="Pop-M")
    _fonts_ready = True


W, H = A4
LM = 36
CW = W - 2 * LM
NAVY = HexColor("#1E2F44")
NAVY_DARK = HexColor("#142233")
IVORY = HexColor("#F6F4F0")
GOLD = HexColor("#B8A07A")
GOLD_TEXT = HexColor("#8F764F")
GOLD_LIGHT = HexColor("#E6D7BD")
INK = HexColor("#18202C")
SLATE = HexColor("#465060")
RULE = HexColor("#DDD7CC")
FOOTER_TEXT = HexColor("#6E7785")
BOTTOM = 44  # keep this much clear at the foot of every page
CONT_TOP = 48  # where content starts on continuation pages


class _NumberedCanvas(canvas.Canvas):
    """Adds 'Page X of Y' in the footer only when a quotation spans multiple pages."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        self._saved_page_states.append(dict(self.__dict__))
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            if num_pages > 1:
                self.saveState()
                self.setFont("Pop", 8.5)
                self.setFillColor(FOOTER_TEXT)
                self.drawRightString(W - LM, 22, f"Page {self._pageNumber} of {num_pages}")
                self.restoreState()
            super().showPage()
        super().save()


def _txt(s):
    """Escape user text for ReportLab Paragraph markup, keeping line breaks."""
    return escape(s).replace("\n", "<br/>")


def _fit(c, text, font, size, max_width):
    while size > 8 and c.stringWidth(text, font, size) > max_width:
        size -= 0.5
    return size


def build_quotation_pdf(quotation):
    _register_fonts()
    company = CompanyProfile.get_solo()
    buf = BytesIO()
    c = _NumberedCanvas(buf, pagesize=A4)
    c.setTitle(f"Business Quotation - {quotation.recipient_name}")
    c.setAuthor(company.name)

    def y(top):
        return H - top

    # ---- header band -------------------------------------------------
    c.setFillColor(NAVY)
    c.rect(0, y(148), W, 148, stroke=0, fill=1)
    c.setFillColor(GOLD)
    c.rect(0, y(151), W, 3, stroke=0, fill=1)
    if company.tab_label:
        c.setFillColor(NAVY_DARK)
        c.rect(W - 92, y(58), 92, 58, stroke=0, fill=1)
        c.setFillColor(GOLD)
        c.rect(W - 92, y(58), 92, 2, stroke=0, fill=1)
        c.setFillColor(GOLD_LIGHT)
        size = _fit(c, company.tab_label, "Pop-M", 13.5, 78)
        c.setFont("Pop-M", size)
        c.drawCentredString(W - 46, y(36), company.tab_label)
    c.setFillColor(HexColor("#FFFFFF"))
    c.setFont("Pop-B", 35)
    c.drawString(31, y(62), "BUSINESS")
    c.drawString(31, y(114), "QUOTATION")

    # ---- letterhead --------------------------------------------------
    c.setFillColor(INK)
    size = _fit(c, company.name, "Pop", 25, CW)
    c.setFont("Pop", size)
    c.drawCentredString(W / 2, y(198), company.name)
    if company.tagline:
        c.setFillColor(GOLD_TEXT)
        size = _fit(c, company.tagline, "Pop-M", 10, CW)
        c.setFont("Pop-M", size)
        c.drawCentredString(W / 2, y(216), company.tagline)
    if company.contact_line:
        c.setFillColor(SLATE)
        size = _fit(c, company.contact_line, "Pop", 7.8, CW)
        c.setFont("Pop", size)
        c.drawCentredString(W / 2, y(231), company.contact_line)
    c.setStrokeColor(RULE)
    c.setLineWidth(0.8)
    c.line(LM, y(247), W - LM, y(247))

    # ---- date / reference -------------------------------------------
    date_text = quotation.date.strftime("%d/%m/%Y")
    c.setFont("Pop-M", 10)
    box_w = c.stringWidth(date_text, "Pop-M", 10) + 18
    c.setFillColor(IVORY)
    c.rect(LM, y(277), box_w, 20, stroke=0, fill=1)
    c.setFillColor(GOLD)
    c.rect(LM, y(277), 2.5, 20, stroke=0, fill=1)
    c.setFillColor(INK)
    c.drawString(LM + 9, y(271), date_text)
    if quotation.reference:
        c.setFillColor(SLATE)
        c.setFont("Pop", 10)
        c.drawRightString(W - LM, y(271), f"Ref: {quotation.reference}")

    # ---- addressee box ----------------------------------------------
    lines = [quotation.recipient_name] + quotation.address_lines
    c.setFont("Pop-M", 12)
    widest = max((c.stringWidth(ln, "Pop-M", 12) for ln in lines), default=0)
    addr_w = min(max(210, widest + 30), CW)
    to_style = ParagraphStyle("to", fontName="Pop", fontSize=9.5, leading=13, textColor=FOOTER_TEXT)
    addr_style = ParagraphStyle("addr", fontName="Pop-M", fontSize=12, leading=16.5, textColor=INK)
    to_p = Paragraph("To,", to_style)
    addr_p = Paragraph("<br/>".join(_txt(ln) for ln in lines), addr_style)
    _, to_h = to_p.wrap(addr_w - 22, 200)
    _, addr_h = addr_p.wrap(addr_w - 22, H - 285 - BOTTOM)
    pad_top, gap_to, pad_bot = 8, 3, 10
    box_h = pad_top + to_h + gap_to + addr_h + pad_bot
    c.setFillColor(IVORY)
    c.rect(LM, y(285 + box_h), addr_w, box_h, stroke=0, fill=1)
    c.setFillColor(NAVY)
    c.rect(LM, y(285 + box_h), 3, box_h, stroke=0, fill=1)
    to_p.drawOn(c, LM + 12, y(285 + pad_top) - to_h)
    addr_p.drawOn(c, LM + 12, y(285 + pad_top + to_h + gap_to) - addr_h)

    # ---- body flow ---------------------------------------------------
    body = ParagraphStyle("body", fontName="Pop", fontSize=10.5, leading=15, textColor=INK)
    bullet = ParagraphStyle("bullet", parent=body, leftIndent=34, bulletIndent=20)
    total_style = ParagraphStyle("total", parent=body, textColor=HexColor("#FFFFFF"))
    state = {"cur": 285 + box_h + 24}
    page_cap = H - CONT_TOP - BOTTOM

    def new_page():
        c.showPage()
        state["cur"] = CONT_TOP

    def ensure(h):
        if state["cur"] + h > H - BOTTOM:
            new_page()

    def para(markup, style=body, gap=8, indent=4, bullet_text=None):
        p = Paragraph(markup, style, bulletText=bullet_text)
        avail_w = CW - 8
        _, h = p.wrap(avail_w, 100000)
        avail_h = H - BOTTOM - state["cur"]

        if h <= avail_h:
            p.drawOn(c, LM + indent, y(state["cur"]) - h)
            state["cur"] += h + gap
            return

        if h <= page_cap:
            new_page()
            p.drawOn(c, LM + indent, y(state["cur"]) - h)
            state["cur"] += h + gap
            return

        # Oversized paragraph (taller than one full page): split cleanly across pages.
        pending = [p]
        while pending:
            cur_p = pending.pop(0)
            avail_h = H - BOTTOM - state["cur"]
            if avail_h < style.leading:
                new_page()
                avail_h = H - BOTTOM - state["cur"]
            parts = cur_p.split(avail_w, avail_h)
            if not parts:
                if state["cur"] > CONT_TOP:
                    new_page()
                    pending.insert(0, cur_p)
                    continue
                _, ph = cur_p.wrap(avail_w, avail_h)
                cur_p.drawOn(c, LM + indent, y(state["cur"]) - ph)
                state["cur"] += ph + (gap if not pending else 0)
                continue
            head = parts[0]
            _, ph = head.wrap(avail_w, avail_h)
            head.drawOn(c, LM + indent, y(state["cur"]) - ph)
            if len(parts) > 1:
                new_page()
                pending = list(parts[1:]) + pending
            else:
                state["cur"] += ph + (gap if not pending else 0)

    para("Respected Sir/Madam,")
    if quotation.intro.strip():
        para(_txt(quotation.intro.strip()))
    if quotation.scope_of_work.strip():
        ensure(36)
        para("<b>Scope of Work:</b>", gap=2)
        para(_txt(quotation.scope_of_work.strip()))

    materials = [m.name for m in quotation.materials.all() if m.name.strip()]
    if materials:
        ensure(36)
        para("<b>Materials Required:</b>", gap=3)
        for m in materials:
            para(_txt(m), style=bullet, gap=1, bullet_text="\u2022")
        state["cur"] += 6

    items = list(quotation.cost_items.all())
    if items:
        ensure(36)
        para("<b>Cost Details:</b>", gap=3)
        for i, item in enumerate(items, start=1):
            para(
                f"{i}.&nbsp; {_txt(item.description)}: <b>\u20b9{format_inr(item.amount)}/- "
                f"({amount_in_words(item.amount)}).</b>",
                gap=2 if i < len(items) else 8,
            )

    if len(items) > 1:
        total = quotation.total
        tp = Paragraph(
            f"<b>Total Quotation Amount: \u20b9{format_inr(total)}/- ({amount_in_words(total)}).</b>",
            total_style,
        )
        _, h = tp.wrap(CW - 28, 500)
        ensure(h + 70)
        top = state["cur"]
        c.setFillColor(NAVY)
        c.rect(LM, y(top + h + 14), CW, h + 18, stroke=0, fill=1)
        c.setFillColor(GOLD)
        c.rect(LM, y(top + h + 14), 3.5, h + 18, stroke=0, fill=1)
        tp.drawOn(c, LM + 14, y(top + 5) - h)
        state["cur"] += h + 36

    # keep the whole sign-off together on one page (3-4 lines of 15pt leading)
    ensure((4 if company.signoff_business else 3) * 15 + 6)
    para("Thanking You,", gap=2)
    para("Yours Faithfully,", gap=2)
    para(_txt(company.name), style=ParagraphStyle("n", parent=body, fontName="Pop-M"), gap=0)
    if company.signoff_business:
        para(_txt(company.signoff_business), gap=0)

    c.save()
    return buf.getvalue()
