from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    PageBreak,
    HRFlowable
)
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics

from io import BytesIO
from datetime import datetime
import re


# -----------------------------------------
# 1. PDF REPORT GENERATOR
# -----------------------------------------

def create_pdf_report(analysis_text):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=50,
        leftMargin=50,
        topMargin=55,
        bottomMargin=55,
        title="AI Resume Analysis Report",
        author="AI Resume Analyzer"
    )

    # -------------------------------------
    # 2. COLORS
    # -------------------------------------

    dark_blue = colors.HexColor("#17365D")
    blue = colors.HexColor("#2878B5")
    light_blue = colors.HexColor("#EAF3FA")
    dark_gray = colors.HexColor("#333333")
    gray = colors.HexColor("#666666")

    # -------------------------------------
    # 3. STYLES
    # -------------------------------------

    styles = getSampleStyleSheet()

    cover_title = ParagraphStyle(
        "CoverTitle",
        parent=styles["Title"],
        fontSize=25,
        leading=32,
        textColor=dark_blue,
        alignment=TA_CENTER,
        spaceAfter=20
    )

    subtitle = ParagraphStyle(
        "Subtitle",
        parent=styles["Normal"],
        fontSize=12,
        leading=18,
        textColor=gray,
        alignment=TA_CENTER
    )

    heading_style = ParagraphStyle(
        "ReportHeading",
        parent=styles["Heading2"],
        fontSize=15,
        leading=20,
        textColor=dark_blue,
        spaceBefore=16,
        spaceAfter=9,
        keepWithNext=True
    )

    normal_style = ParagraphStyle(
        "ReportBody",
        parent=styles["BodyText"],
        fontSize=10,
        leading=16,
        textColor=dark_gray,
        alignment=TA_LEFT,
        spaceAfter=7
    )

    bullet_style = ParagraphStyle(
        "ReportBullet",
        parent=normal_style,
        leftIndent=18,
        firstLineIndent=-10,
        spaceAfter=6
    )

    small_style = ParagraphStyle(
        "SmallText",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        textColor=gray,
        alignment=TA_CENTER
    )

    # -------------------------------------
    # 4. HEADER AND FOOTER
    # -------------------------------------

    def add_page_number(canvas, doc):

        canvas.saveState()

        page_width, page_height = A4

        # Header line
        canvas.setStrokeColor(blue)
        canvas.setLineWidth(1)

        canvas.line(
            50,
            page_height - 40,
            page_width - 50,
            page_height - 40
        )

        # Header text
        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColor(dark_blue)

        canvas.drawString(
            50,
            page_height - 32,
            "AI RESUME ANALYZER"
        )

        # Footer line
        canvas.setStrokeColor(colors.lightgrey)

        canvas.line(
            50,
            40,
            page_width - 50,
            40
        )

        # Footer text
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(gray)

        canvas.drawString(
            50,
            25,
            "AI Generated Resume Analysis Report"
        )

        canvas.drawRightString(
            page_width - 50,
            25,
            f"Page {doc.page}"
        )

        canvas.restoreState()

    # -------------------------------------
    # 5. PREPARE ANALYSIS TEXT
    # -------------------------------------

    if analysis_text is None:
        analysis_text = "No AI analysis available."

    if not isinstance(analysis_text, str):
        analysis_text = str(analysis_text)

    analysis_text = analysis_text.strip()

    # -------------------------------------
    # 6. DOCUMENT CONTENT
    # -------------------------------------

    elements = []

    # -------------------------------------
    # 7. COVER PAGE
    # -------------------------------------

    elements.append(Spacer(1, 1.5 * inch))

    elements.append(
        Paragraph(
            "AI RESUME<br/>ANALYSIS REPORT",
            cover_title
        )
    )

    elements.append(
        HRFlowable(
            width="65%",
            thickness=3,
            color=blue,
            hAlign="CENTER",
            spaceBefore=10,
            spaceAfter=25
        )
    )

    elements.append(
        Paragraph(
            "Intelligent Resume Evaluation and Job Matching",
            subtitle
        )
    )

    elements.append(Spacer(1, 0.6 * inch))

    elements.append(
        Paragraph(
            "Prepared by",
            small_style
        )
    )

    elements.append(
        Paragraph(
            "<b>AI Resume Analyzer</b>",
            ParagraphStyle(
                "Company",
                parent=small_style,
                fontSize=13,
                textColor=dark_blue,
                spaceBefore=8
            )
        )
    )

    elements.append(Spacer(1, 0.4 * inch))

    report_date = datetime.now().strftime(
        "%d %B %Y"
    )

    elements.append(
        Paragraph(
            f"Report Generated: {report_date}",
            small_style
        )
    )

    elements.append(Spacer(1, 1.5 * inch))

    elements.append(
        Paragraph(
            "This report provides an AI-assisted assessment "
            "of resume content, skills and job-description "
            "relevance. It is intended to support, not replace, "
            "human evaluation.",
            small_style
        )
    )

    # Start report content on a new page
    elements.append(PageBreak())

    # -------------------------------------
    # 8. REPORT HEADING
    # -------------------------------------

    elements.append(
        Paragraph(
            "DETAILED ANALYSIS",
            heading_style
        )
    )

    elements.append(
        HRFlowable(
            width="100%",
            thickness=1,
            color=blue,
            spaceAfter=15
        )
    )

    # -------------------------------------
    # 9. FORMAT AI ANALYSIS
    # -------------------------------------

    lines = analysis_text.splitlines()

    for line in lines:

        line = line.strip()

        if not line:
            elements.append(Spacer(1, 5))
            continue

        # Skip Markdown code fences
        if line.startswith("```"):
            continue

        # Horizontal rules
        if line in ("---", "***", "___"):
            elements.append(
                HRFlowable(
                    width="100%",
                    thickness=0.5,
                    color=colors.lightgrey,
                    spaceBefore=6,
                    spaceAfter=8
                )
            )
            continue

        # Remove Markdown heading markers
        heading_match = re.match(
            r"^#{1,6}\s+(.+)$",
            line
        )

        if heading_match:

            heading = heading_match.group(1)

            heading = (
                heading.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
            )

            elements.append(
                Paragraph(
                    heading,
                    heading_style
                )
            )

            continue

        # Escape HTML special characters
        safe_line = (
            line.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
        )

        # Bold formatting
        safe_line = re.sub(
            r"\*\*(.+?)\*\*",
            r"<b>\1</b>",
            safe_line
        )

        # Italic formatting
        safe_line = re.sub(
            r"(?<!\*)\*([^*]+)\*(?!\*)",
            r"<i>\1</i>",
            safe_line
        )

        # Bullet points
        if re.match(r"^[-*]\s+", line):

            bullet_text = re.sub(
                r"^[-*]\s+",
                "",
                safe_line
            )

            elements.append(
                Paragraph(
                    "&#8226; " + bullet_text,
                    bullet_style
                )
            )

        # Numbered points
        elif re.match(r"^\d+[\.)]\s+", line):

            elements.append(
                Paragraph(
                    safe_line,
                    bullet_style
                )
            )

        # Normal paragraphs
        else:

            elements.append(
                Paragraph(
                    safe_line,
                    normal_style
                )
            )

    # -------------------------------------
    # 10. FINAL NOTE
    # -------------------------------------

    elements.append(Spacer(1, 20))

    elements.append(
        HRFlowable(
            width="100%",
            thickness=1,
            color=blue
        )
    )

    elements.append(Spacer(1, 10))

    elements.append(
        Paragraph(
            "<b>Important Note:</b> AI-generated analysis "
            "may contain errors. All resume information, "
            "qualifications and matching results should be "
            "verified by a human reviewer.",
            small_style
        )
    )

    # -------------------------------------
    # 11. GENERATE PDF
    # -------------------------------------

    document.build(
        elements,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number
    )

    buffer.seek(0)

    return buffer.getvalue()