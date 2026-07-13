from __future__ import annotations

import html
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, Preformatted, SimpleDocTemplate, Spacer


def build_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="DocTitle",
            parent=styles["Title"],
            alignment=TA_CENTER,
            fontSize=20,
            leading=24,
            spaceAfter=18,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Heading1Tuned",
            parent=styles["Heading1"],
            fontSize=16,
            leading=20,
            spaceBefore=14,
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Heading2Tuned",
            parent=styles["Heading2"],
            fontSize=13,
            leading=17,
            spaceBefore=12,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Heading3Tuned",
            parent=styles["Heading3"],
            fontSize=11,
            leading=14,
            spaceBefore=10,
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            name="BodyTuned",
            parent=styles["BodyText"],
            fontSize=9.5,
            leading=13,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="BulletTuned",
            parent=styles["BodyText"],
            fontSize=9.5,
            leading=13,
            leftIndent=14,
            firstLineIndent=-8,
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            name="CodeTuned",
            parent=styles["Code"],
            fontName="Courier",
            fontSize=7.8,
            leading=9.5,
            leftIndent=8,
            rightIndent=8,
            spaceBefore=4,
            spaceAfter=8,
            backColor=colors.HexColor("#F4F4F4"),
            borderPadding=6,
        )
    )
    return styles


def flush_paragraph(buffer: list[str], story: list, styles) -> None:
    if not buffer:
        return
    text = " ".join(line.strip() for line in buffer if line.strip())
    if text:
        story.append(Paragraph(html.escape(text), styles["BodyTuned"]))
    buffer.clear()


def flush_code(buffer: list[str], story: list, styles) -> None:
    if not buffer:
        return
    story.append(Preformatted("\n".join(buffer), styles["CodeTuned"]))
    buffer.clear()


def render_markdown_to_story(markdown: str, story: list, styles) -> None:
    paragraph_buffer: list[str] = []
    code_buffer: list[str] = []
    in_code = False

    for raw_line in markdown.splitlines():
        line = raw_line.rstrip()

        if line.startswith("```"):
            flush_paragraph(paragraph_buffer, story, styles)
            if in_code:
                flush_code(code_buffer, story, styles)
                in_code = False
            else:
                in_code = True
            continue

        if in_code:
            code_buffer.append(line)
            continue

        if not line.strip():
            flush_paragraph(paragraph_buffer, story, styles)
            continue

        if line.startswith("# "):
            flush_paragraph(paragraph_buffer, story, styles)
            story.append(Paragraph(html.escape(line[2:].strip()), styles["DocTitle"]))
            continue

        if line.startswith("## "):
            flush_paragraph(paragraph_buffer, story, styles)
            story.append(Paragraph(html.escape(line[3:].strip()), styles["Heading1Tuned"]))
            continue

        if line.startswith("### "):
            flush_paragraph(paragraph_buffer, story, styles)
            story.append(Paragraph(html.escape(line[4:].strip()), styles["Heading2Tuned"]))
            continue

        if line.startswith("#### "):
            flush_paragraph(paragraph_buffer, story, styles)
            story.append(Paragraph(html.escape(line[5:].strip()), styles["Heading3Tuned"]))
            continue

        if line.startswith("- "):
            flush_paragraph(paragraph_buffer, story, styles)
            story.append(Paragraph("• " + html.escape(line[2:].strip()), styles["BulletTuned"]))
            continue

        if line.startswith("|") or line.startswith("```mermaid") or line.startswith("```text"):
            flush_paragraph(paragraph_buffer, story, styles)
            code_buffer.append(line)
            continue

        if line.startswith("```") or line.startswith("graph ") or line.startswith("sequenceDiagram"):
            flush_paragraph(paragraph_buffer, story, styles)
            code_buffer.append(line)
            continue

        paragraph_buffer.append(line)

    flush_paragraph(paragraph_buffer, story, styles)
    flush_code(code_buffer, story, styles)


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("Usage: render_markdown_pdf.py <input.md> <output.pdf>")

    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])

    markdown = input_path.read_text(encoding="utf-8")
    styles = build_styles()
    story: list = []
    render_markdown_to_story(markdown, story, styles)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch,
        title=input_path.stem,
        author="OpenAI Codex",
    )
    doc.build(story)


if __name__ == "__main__":
    main()
