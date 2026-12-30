"""In-memory PDF (ReportLab) and Word (python-docx) export generators."""

from datetime import datetime, timezone
from io import BytesIO
from typing import List
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.schemas.brief import BriefItem, ProjectBriefData

# Exact colour tokens
NAVY_HEX = "#172B4D"
TEAL_HEX = "#087F8C"
AMBER_HEX = "#F0B35A"
BG_HEX = "#F7F8FA"
TEXT_HEX = "#344054"
SECONDARY_HEX = "#667085"
BORDER_HEX = "#E4E7EC"

STATUS_LABELS = {
    "confirmed": "Confirmed",
    "unclear": "Unclear",
    "to_be_confirmed": "To be confirmed",
}


def _safe_text(value: str, fallback: str = "To be confirmed") -> str:
    text = (value or "").strip()
    return text if text else fallback


def _pdf_escape(value: str, fallback: str = "To be confirmed") -> str:
    return escape(_safe_text(value, fallback)).replace("\n", "<br/>")


def _add_page_number_xml(run) -> None:
    """Insert a dynamic Word PAGE field into a footer run."""
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")

    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = "PAGE"

    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")

    run._r.append(fld_begin)
    run._r.append(instr_text)
    run._r.append(fld_end)


def generate_pdf_bytes(brief: ProjectBriefData) -> bytes:
    """Generate a selectable-text PDF document from the latest ProjectBriefData."""
    buffer = BytesIO()
    title_text = _safe_text(brief.project_title.value, "Project Brief")
    generated_date = datetime.now(timezone.utc).strftime("%B %d, %Y")

    def draw_header_footer(canvas, doc) -> None:
        canvas.saveState()
        width, height = A4

        # Footer rule & text
        canvas.setStrokeColor(colors.HexColor(BORDER_HEX))
        canvas.setLineWidth(0.6)
        canvas.line(0.65 * inch, 0.65 * inch, width - 0.65 * inch, 0.65 * inch)

        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor(SECONDARY_HEX))
        canvas.drawString(0.65 * inch, 0.45 * inch, f"{title_text[:55]}")
        canvas.drawRightString(width - 0.65 * inch, 0.45 * inch, f"Page {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.8 * inch,
        title=f"{title_text}",
        author="Requirement Clarity",
    )

    styles = getSampleStyleSheet()
    style_brand = ParagraphStyle(
        "BriefBrand",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        textColor=colors.HexColor(TEAL_HEX),
        spaceAfter=6,
    )
    style_cover_title = ParagraphStyle(
        "BriefCoverTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=24,
        leading=30,
        textColor=colors.HexColor(NAVY_HEX),
        alignment=0,
        spaceAfter=8,
    )
    style_h2 = ParagraphStyle(
        "BriefH2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=17,
        textColor=colors.HexColor(NAVY_HEX),
        spaceBefore=14,
        spaceAfter=6,
    )
    style_body = ParagraphStyle(
        "BriefBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor(TEXT_HEX),
        spaceAfter=6,
    )
    style_meta = ParagraphStyle(
        "BriefMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=colors.HexColor(SECONDARY_HEX),
        spaceAfter=4,
    )
    style_cell = ParagraphStyle(
        "BriefCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor(TEXT_HEX),
    )
    style_cell_head = ParagraphStyle(
        "BriefCellHead",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=colors.white,
    )

    story = []

    # Cover section
    story.append(Spacer(1, 0.8 * inch))
    story.append(Paragraph("PROJECT BRIEF", style_brand))
    story.append(Paragraph("Project Brief", style_meta))
    story.append(Paragraph(_pdf_escape(title_text), style_cover_title))
    story.append(
        HRFlowable(
            width="100%",
            thickness=2,
            color=colors.HexColor(TEAL_HEX),
            spaceBefore=6,
            spaceAfter=14,
        )
    )
    story.append(Paragraph(f"<b>Project Type:</b> {_pdf_escape(brief.project_type)}", style_body))
    story.append(Paragraph(f"<b>Title Source:</b> {_pdf_escape(brief.project_title.source.value.replace('_', ' ').title())}", style_body))
    story.append(Paragraph(f"<b>Generated Date:</b> {generated_date}", style_body))
    story.append(Paragraph("<b>Document Version:</b> 1.0", style_body))
    story.append(Paragraph(f"<b>Request ID:</b> {_pdf_escape(brief.request_id)}", style_body))
    story.append(PageBreak())

    def add_section_heading(label: str) -> None:
        story.append(Paragraph(label, style_h2))
        story.append(
            HRFlowable(
                width="100%",
                thickness=0.75,
                color=colors.HexColor(BORDER_HEX),
                spaceBefore=0,
                spaceAfter=8,
            )
        )

    def add_items_table(items: List[BriefItem], empty_message: str = "To be confirmed") -> None:
        if not items:
            story.append(Paragraph(_pdf_escape(empty_message), style_meta))
            return

        rows = [
            [
                Paragraph("Title", style_cell_head),
                Paragraph("Description &amp; Evidence", style_cell_head),
                Paragraph("Status", style_cell_head),
            ]
        ]

        for item in items:
            desc_parts = [_pdf_escape(item.description)]
            if item.evidence:
                desc_parts.append(f"<i>Evidence:</i> &ldquo;{_pdf_escape(item.evidence)}&rdquo;")
            if item.note:
                desc_parts.append(f"<font color='{SECONDARY_HEX}'>{_pdf_escape(item.note)}</font>")
            status_text = STATUS_LABELS.get(item.status.value, item.status.value)

            rows.append(
                [
                    Paragraph(f"<b>{_pdf_escape(item.title)}</b>", style_cell),
                    Paragraph("<br/>".join(desc_parts), style_cell),
                    Paragraph(status_text, style_cell),
                ]
            )

        tbl = Table(
            rows,
            colWidths=[1.55 * inch, 4.35 * inch, 1.05 * inch],
            repeatRows=1,
        )
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY_HEX)),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(BG_HEX)]),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor(BORDER_HEX)),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(tbl)
        story.append(Spacer(1, 8))

    # Project Overview
    add_section_heading("1. Project Overview")
    story.append(Paragraph(f"<b>Description:</b> {_pdf_escape(brief.project_overview)}", style_body))
    story.append(Paragraph(f"<b>Main Objective:</b> {_pdf_escape(brief.main_objective)}", style_body))
    story.append(Paragraph(f"<b>Intended Outcome:</b> {_pdf_escape(brief.intended_outcome)}", style_body))
    story.append(Paragraph(f"<b>Original Client Request:</b><br/>{_pdf_escape(brief.original_request)}", style_meta))

    sections = brief.sections

    add_section_heading("2. Client Requirements — Confirmed")
    add_items_table(sections.confirmed_requirements, "No confirmed requirements recorded.")

    add_section_heading("3. Client Requirements — Unclear")
    add_items_table(sections.unclear_requirements, "No unclear requirements recorded.")

    add_section_heading("4. Missing Information (To be confirmed)")
    add_items_table(sections.missing_requirements, "No missing requirements recorded.")

    add_section_heading("5. Functional Requirements")
    add_items_table(sections.functional_requirements)

    add_section_heading("6. Non-Functional Requirements")
    add_items_table(sections.non_functional_requirements)

    add_section_heading("7. Design & UI Requirements")
    add_items_table(sections.design_requirements)

    add_section_heading("8. Technical Requirements")
    add_items_table(sections.technical_requirements)

    add_section_heading("9. User Roles & Responsibilities")
    add_items_table(sections.user_roles)

    # Timeline & Budget
    add_section_heading("10. Project Timeline & Budget")
    planning_rows = [
        [Paragraph("Field", style_cell_head), Paragraph("Details", style_cell_head)],
        [Paragraph("<b>Start Date</b>", style_cell), Paragraph(_pdf_escape(sections.timeline.start_date), style_cell)],
        [Paragraph("<b>Expected Deadline</b>", style_cell), Paragraph(_pdf_escape(sections.timeline.expected_deadline), style_cell)],
        [Paragraph("<b>Delivery Expectations</b>", style_cell), Paragraph(_pdf_escape(sections.timeline.delivery_expectations), style_cell)],
        [Paragraph("<b>Budget / Cost Range</b>", style_cell), Paragraph(_pdf_escape(sections.budget.amount_or_range), style_cell)],
        [Paragraph("<b>Payment Expectations</b>", style_cell), Paragraph(_pdf_escape(sections.budget.payment_expectations), style_cell)],
        [Paragraph("<b>Cost Constraints</b>", style_cell), Paragraph(_pdf_escape(sections.budget.constraints), style_cell)],
    ]
    planning_tbl = Table(planning_rows, colWidths=[2.0 * inch, 4.95 * inch], repeatRows=1)
    planning_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY_HEX)),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(BG_HEX)]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor(BORDER_HEX)),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(planning_tbl)
    story.append(Spacer(1, 8))

    add_section_heading("11. Deliverables")
    add_items_table(sections.deliverables)

    add_section_heading("12. Constraints & Dependencies")
    add_items_table(sections.constraints)

    add_section_heading("13. Acceptance Criteria")
    add_items_table(sections.acceptance_criteria)

    add_section_heading("14. Client Clarification Questions")
    if not sections.clarification_questions:
        story.append(Paragraph("No additional clarification questions recorded.", style_meta))
    else:
        q_rows = [
            [
                Paragraph("ID", style_cell_head),
                Paragraph("Priority", style_cell_head),
                Paragraph("Category", style_cell_head),
                Paragraph("Question &amp; Reason", style_cell_head),
            ]
        ]
        for q in sections.clarification_questions:
            q_rows.append(
                [
                    Paragraph(_pdf_escape(q.question_id), style_cell),
                    Paragraph(_pdf_escape(q.priority.value.title()), style_cell),
                    Paragraph(_pdf_escape(q.category), style_cell),
                    Paragraph(
                        f"<b>{_pdf_escape(q.question)}</b><br/>"
                        f"<font color='{SECONDARY_HEX}'>{_pdf_escape(q.reason)}</font>",
                        style_cell,
                    ),
                ]
            )
        q_tbl = Table(
            q_rows,
            colWidths=[0.65 * inch, 0.75 * inch, 1.35 * inch, 4.2 * inch],
            repeatRows=1,
        )
        q_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(NAVY_HEX)),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(BG_HEX)]),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor(BORDER_HEX)),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(q_tbl)

    doc.build(story, onFirstPage=draw_header_footer, onLaterPages=draw_header_footer)
    return buffer.getvalue()


def generate_docx_bytes(brief: ProjectBriefData) -> bytes:
    """Generate an editable Microsoft Word (.docx) document from ProjectBriefData."""
    doc = Document()
    title_text = _safe_text(brief.project_title.value, "Project Brief")
    generated_date = datetime.now(timezone.utc).strftime("%B %d, %Y")

    navy_rgb = RGBColor(0x17, 0x2B, 0x4D)
    teal_rgb = RGBColor(0x08, 0x7F, 0x8C)
    text_rgb = RGBColor(0x34, 0x40, 0x54)
    sec_rgb = RGBColor(0x66, 0x70, 0x85)

    # Set default Normal style
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(10)
    normal_style.font.color.rgb = text_rgb

    # Configure Footer with Page field
    section = doc.sections[0]
    footer_p = section.footer.paragraphs[0]
    footer_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    footer_run = footer_p.add_run(f"{title_text}  |  Page ")
    footer_run.font.size = Pt(8.5)
    footer_run.font.color.rgb = sec_rgb
    page_run = footer_p.add_run()
    page_run.font.size = Pt(8.5)
    page_run.font.color.rgb = sec_rgb
    _add_page_number_xml(page_run)

    # Cover / Header
    brand_p = doc.add_paragraph()
    brand_run = brand_p.add_run("PROJECT BRIEF")
    brand_run.bold = True
    brand_run.font.size = Pt(12)
    brand_run.font.color.rgb = teal_rgb

    sub_p = doc.add_paragraph("Project Brief")
    sub_p.runs[0].font.color.rgb = sec_rgb

    h_title = doc.add_heading(title_text, level=0)
    for run in h_title.runs:
        run.font.color.rgb = navy_rgb

    meta_table = doc.add_table(rows=4, cols=2)
    meta_table.style = "Table Grid"
    meta_items = [
        ("Project Type", _safe_text(brief.project_type)),
        ("Title Source", brief.project_title.source.value.replace("_", " ").title()),
        ("Generated Date", generated_date),
        ("Request ID", _safe_text(brief.request_id)),
    ]
    for idx, (label, val) in enumerate(meta_items):
        meta_table.cell(idx, 0).text = label
        meta_table.cell(idx, 0).paragraphs[0].runs[0].bold = True
        meta_table.cell(idx, 1).text = val

    doc.add_page_break()

    def add_heading(label: str) -> None:
        heading = doc.add_heading(label, level=1)
        for run in heading.runs:
            run.font.color.rgb = navy_rgb

    def add_items(items: List[BriefItem], empty_text: str = "To be confirmed") -> None:
        if not items:
            p = doc.add_paragraph(empty_text)
            p.runs[0].font.color.rgb = sec_rgb
            return

        tbl = doc.add_table(rows=1, cols=3)
        tbl.style = "Table Grid"
        headers = ["Title", "Description & Evidence", "Status"]
        for i, h in enumerate(headers):
            cell = tbl.rows[0].cells[i]
            cell.text = h
            cell.paragraphs[0].runs[0].bold = True

        for item in items:
            row = tbl.add_row().cells
            row[0].text = _safe_text(item.title)
            row[0].paragraphs[0].runs[0].bold = True

            detail_lines = [_safe_text(item.description)]
            if item.evidence:
                detail_lines.append(f'Evidence: "{item.evidence}"')
            if item.note:
                detail_lines.append(item.note)
            row[1].text = "\n".join(detail_lines)
            row[2].text = STATUS_LABELS.get(item.status.value, item.status.value)

    add_heading("1. Project Overview")
    p_desc = doc.add_paragraph()
    p_desc.add_run("Description: ").bold = True
    p_desc.add_run(_safe_text(brief.project_overview))

    p_obj = doc.add_paragraph()
    p_obj.add_run("Main Objective: ").bold = True
    p_obj.add_run(_safe_text(brief.main_objective))

    p_out = doc.add_paragraph()
    p_out.add_run("Intended Outcome: ").bold = True
    p_out.add_run(_safe_text(brief.intended_outcome))

    p_orig = doc.add_paragraph()
    p_orig.add_run("Original Client Request: ").bold = True
    p_orig.add_run(_safe_text(brief.original_request))

    sections = brief.sections

    add_heading("2. Client Requirements — Confirmed")
    add_items(sections.confirmed_requirements, "No confirmed requirements recorded.")

    add_heading("3. Client Requirements — Unclear")
    add_items(sections.unclear_requirements, "No unclear requirements recorded.")

    add_heading("4. Missing Information (To be confirmed)")
    add_items(sections.missing_requirements, "No missing requirements recorded.")

    add_heading("5. Functional Requirements")
    add_items(sections.functional_requirements)

    add_heading("6. Non-Functional Requirements")
    add_items(sections.non_functional_requirements)

    add_heading("7. Design & UI Requirements")
    add_items(sections.design_requirements)

    add_heading("8. Technical Requirements")
    add_items(sections.technical_requirements)

    add_heading("9. User Roles & Responsibilities")
    add_items(sections.user_roles)

    add_heading("10. Project Timeline & Budget")
    plan_tbl = doc.add_table(rows=1, cols=2)
    plan_tbl.style = "Table Grid"
    plan_tbl.rows[0].cells[0].text = "Field"
    plan_tbl.rows[0].cells[0].paragraphs[0].runs[0].bold = True
    plan_tbl.rows[0].cells[1].text = "Details"
    plan_tbl.rows[0].cells[1].paragraphs[0].runs[0].bold = True

    for label, val in [
        ("Start Date", sections.timeline.start_date),
        ("Expected Deadline", sections.timeline.expected_deadline),
        ("Delivery Expectations", sections.timeline.delivery_expectations),
        ("Budget / Cost Range", sections.budget.amount_or_range),
        ("Payment Expectations", sections.budget.payment_expectations),
        ("Cost Constraints", sections.budget.constraints),
    ]:
        row = plan_tbl.add_row().cells
        row[0].text = label
        row[0].paragraphs[0].runs[0].bold = True
        row[1].text = _safe_text(val)

    add_heading("11. Deliverables")
    add_items(sections.deliverables)

    add_heading("12. Constraints & Dependencies")
    add_items(sections.constraints)

    add_heading("13. Acceptance Criteria")
    add_items(sections.acceptance_criteria)

    add_heading("14. Client Clarification Questions")
    if not sections.clarification_questions:
        doc.add_paragraph("No additional clarification questions recorded.")
    else:
        q_tbl = doc.add_table(rows=1, cols=4)
        q_tbl.style = "Table Grid"
        for i, h in enumerate(["ID", "Priority", "Category", "Question & Reason"]):
            q_tbl.rows[0].cells[i].text = h
            q_tbl.rows[0].cells[i].paragraphs[0].runs[0].bold = True

        for q in sections.clarification_questions:
            row = q_tbl.add_row().cells
            row[0].text = q.question_id
            row[1].text = q.priority.value.title()
            row[2].text = q.category
            row[3].text = f"{q.question}\nReason: {q.reason}"

    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
