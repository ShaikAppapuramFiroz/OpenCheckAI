"""
PDF report generation with ReportLab.

The report is built from the persisted analysis record - every number in
the PDF comes from the database, never from a placeholder.
"""

from __future__ import annotations

import html
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .config import REPORTS_DIR

logger = logging.getLogger("opencheckai.report")

NAVY = colors.HexColor("#0B1B3A")
BLUE = colors.HexColor("#2563EB")
PURPLE = colors.HexColor("#7C3AED")
GREY = colors.HexColor("#64748B")
LIGHT = colors.HexColor("#F1F5F9")
BORDER = colors.HexColor("#CBD5E1")

LEVEL_COLORS = {
    "high": colors.HexColor("#DC2626"),
    "medium": colors.HexColor("#D97706"),
    "low": colors.HexColor("#0D9488"),
}

# Hex strings (with the leading '#') for inline ReportLab markup.
LEVEL_HEX = {
    "high": "#DC2626",
    "medium": "#D97706",
    "low": "#0D9488",
}


class ReportGenerator:
    """Renders a similarity analysis into a professional PDF report."""

    def __init__(self) -> None:
        self.styles = getSampleStyleSheet()
        self._create_custom_styles()

    # -- styles -----------------------------------------------------------
    def _create_custom_styles(self) -> None:
        self.styles.add(
            ParagraphStyle(
                name="ReportTitle",
                parent=self.styles["Heading1"],
                fontSize=22,
                textColor=NAVY,
                spaceAfter=6,
                alignment=TA_CENTER,
                fontName="Helvetica-Bold",
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="ReportSubtitle",
                parent=self.styles["Normal"],
                fontSize=11,
                textColor=GREY,
                alignment=TA_CENTER,
                spaceAfter=18,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="SectionHeading",
                parent=self.styles["Heading2"],
                fontSize=14,
                textColor=NAVY,
                spaceBefore=16,
                spaceAfter=8,
                fontName="Helvetica-Bold",
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="BodySmall",
                parent=self.styles["BodyText"],
                fontSize=9.5,
                leading=13,
                textColor=colors.HexColor("#0F172A"),
                spaceAfter=6,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="BodyTiny",
                parent=self.styles["BodyText"],
                fontSize=8,
                leading=10.5,
                textColor=colors.HexColor("#334155"),
                spaceAfter=4,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="MetricLabel",
                parent=self.styles["Normal"],
                fontSize=8,
                textColor=GREY,
                alignment=TA_CENTER,
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="MetricValue",
                parent=self.styles["Normal"],
                fontSize=16,
                textColor=NAVY,
                alignment=TA_CENTER,
                fontName="Helvetica-Bold",
            )
        )
        self.styles.add(
            ParagraphStyle(
                name="Callout",
                parent=self.styles["BodyText"],
                fontSize=9,
                leading=13,
                textColor=colors.HexColor("#334155"),
                backColor=LIGHT,
                borderPadding=8,
                borderColor=BORDER,
                borderWidth=0.5,
                spaceBefore=6,
                spaceAfter=10,
            )
        )

    # -- helpers ----------------------------------------------------------
    @staticmethod
    def _escape(text: str) -> str:
        return html.escape(text or "")

    @staticmethod
    def _verdict(similarity: float) -> str:
        if similarity >= 75:
            return "Very high similarity - extensive overlap detected"
        if similarity >= 50:
            return "High similarity - substantial overlapping content"
        if similarity >= 25:
            return "Moderate similarity - some overlapping content"
        if similarity > 0:
            return "Low similarity - minor overlap detected"
        return "No significant similarity detected"

    def _score_color(self, similarity: float) -> colors.Color:
        if similarity >= 50:
            return colors.HexColor("#DC2626")
        if similarity >= 25:
            return colors.HexColor("#D97706")
        return colors.HexColor("#0D9488")

    # -- public API -------------------------------------------------------
    def generate_pdf(
        self,
        analysis: Dict,
        matches: List[Dict],
        output_path: Optional[str] = None,
    ) -> str:
        """Render ``analysis`` + ``matches`` to a PDF file and return its path."""
        analysis_id = analysis.get("public_id", "analysis")
        target = Path(output_path) if output_path else REPORTS_DIR / f"{analysis_id}.pdf"
        target.parent.mkdir(parents=True, exist_ok=True)

        doc = SimpleDocTemplate(
            str(target),
            pagesize=A4,
            leftMargin=18 * mm,
            rightMargin=18 * mm,
            topMargin=16 * mm,
            bottomMargin=18 * mm,
            title=f"OpenCheckAI Similarity Report - {analysis.get('document_name', '')}",
            author="OpenCheckAI",
        )

        story: List = []
        similarity = float(analysis.get("overall_similarity", 0.0))
        originality = float(analysis.get("originality_score", 0.0))

        # ------------------------------------------------------------------
        # Header
        # ------------------------------------------------------------------
        story.append(Paragraph("OpenCheckAI", self.styles["ReportTitle"]))
        story.append(
            Paragraph(
                "Similarity &amp; Plagiarism Analysis Report",
                self.styles["ReportSubtitle"],
            )
        )

        # ------------------------------------------------------------------
        # Document information
        # ------------------------------------------------------------------
        story.append(Paragraph("1. Document Information", self.styles["SectionHeading"]))
        info_rows = [
            ["Field", "Value"],
            ["Document", self._escape(str(analysis.get("document_name", "-")))],
            ["Report ID", self._escape(str(analysis.get("public_id", "-")))],
            ["Uploaded", self._format_date(analysis.get("created_at"))],
            ["Word count", f"{analysis.get('document_word_count', 0):,}"],
            ["Passages analysed", str(analysis.get("total_passages", 0))],
            [
                "Compared against",
                self._escape(str(analysis.get("corpus_size", 0))) + " reference document(s)",
            ],
            ["Processing time", f"{analysis.get('processing_ms', 0):,} ms"],
        ]
        if analysis.get("comparison_document_name"):
            info_rows.append(
                ["Direct comparison", self._escape(str(analysis["comparison_document_name"]))]
            )
        story.append(self._table(info_rows, col_widths=[45 * mm, 125 * mm]))
        story.append(Spacer(1, 10))

        # ------------------------------------------------------------------
        # Overall scores
        # ------------------------------------------------------------------
        story.append(Paragraph("2. Overall Similarity", self.styles["SectionHeading"]))
        story.append(self._metric_row(analysis))
        story.append(Spacer(1, 8))
        story.append(
            Paragraph(
                f"<b>Assessment:</b> {self._verdict(similarity)}.",
                self.styles["BodySmall"],
            )
        )
        story.append(
            Paragraph(
                "Originality score is the complement of the similarity score "
                f"({originality:.2f}% original).",
                self.styles["BodyTiny"],
            )
        )
        story.append(Spacer(1, 8))

        # Distribution
        distribution = analysis.get("distribution") or {}
        if distribution:
            story.append(Paragraph("Similarity distribution", self.styles["BodySmall"]))
            dist_rows = [
                ["Category", "Passages", "Share"],
                [
                    "High similarity (&ge; 0.75)",
                    str(analysis.get("high_count", 0)),
                    f"{distribution.get('high', 0):.2f}%",
                ],
                [
                    "Medium similarity (0.55 - 0.75)",
                    str(analysis.get("medium_count", 0)),
                    f"{distribution.get('medium', 0):.2f}%",
                ],
                [
                    "Low similarity (0.35 - 0.55)",
                    str(analysis.get("low_count", 0)),
                    f"{distribution.get('low', 0):.2f}%",
                ],
                [
                    "No match",
                    str(
                        max(
                            0,
                            int(analysis.get("total_passages", 0))
                            - int(analysis.get("high_count", 0))
                            - int(analysis.get("medium_count", 0))
                            - int(analysis.get("low_count", 0)),
                        )
                    ),
                    f"{distribution.get('unmatched', 0):.2f}%",
                ],
            ]
            story.append(self._table(dist_rows, col_widths=[80 * mm, 40 * mm, 50 * mm]))
            story.append(Spacer(1, 8))

        # ------------------------------------------------------------------
        # Source breakdown
        # ------------------------------------------------------------------
        breakdown = analysis.get("source_breakdown") or []
        story.append(Paragraph("3. Matched Source Documents", self.styles["SectionHeading"]))
        if breakdown:
            source_rows = [["Source document", "Passages", "Max similarity", "Average similarity"]]
            for entry in breakdown:
                source_rows.append(
                    [
                        self._escape(str(entry.get("source_document_name", "Unknown"))),
                        str(entry.get("matched_passages", 0)),
                        f"{float(entry.get('max_similarity', 0)) * 100:.1f}%",
                        f"{float(entry.get('avg_similarity', 0)) * 100:.1f}%",
                    ]
                )
            story.append(self._table(source_rows, col_widths=[75 * mm, 25 * mm, 35 * mm, 35 * mm]))
        else:
            story.append(
                Paragraph(
                    "No passages in this document exceeded the match threshold "
                    "against the reference corpus.",
                    self.styles["BodySmall"],
                )
            )
        story.append(Spacer(1, 8))

        # ------------------------------------------------------------------
        # Detailed matches
        # ------------------------------------------------------------------
        story.append(PageBreak())
        story.append(Paragraph("4. Matching Passages", self.styles["SectionHeading"]))
        if matches:
            for match in matches[:60]:
                story.extend(self._match_block(match))
        else:
            story.append(
                Paragraph(
                    "There are no matching passages to display for this analysis.",
                    self.styles["BodySmall"],
                )
            )

        if len(matches) > 60:
            story.append(
                Paragraph(
                    f"Showing the 60 strongest of {len(matches)} matches.",
                    self.styles["BodyTiny"],
                )
            )

        # ------------------------------------------------------------------
        # Methodology
        # ------------------------------------------------------------------
        story.append(Paragraph("5. Methodology", self.styles["SectionHeading"]))
        methodology = analysis.get("methodology") or {}
        weights = methodology.get("weights", {})
        story.append(
            Paragraph(
                "The document was extracted, normalised (unicode cleanup, whitespace "
                "collapse and de-hyphenation) and segmented into passages. Each passage "
                "was then compared against every passage in the reference corpus using "
                "three independent signals that were combined into a single score:",
                self.styles["BodySmall"],
            )
        )
        weight_rows = [
            ["Signal", "Weight", "What it measures"],
            [
                "TF-IDF cosine similarity",
                f"{float(weights.get('tfidf', 0)):.2f}",
                "Shared vocabulary between passages (lexical evidence)",
            ],
            [
                "Semantic cosine similarity",
                f"{float(weights.get('semantic', 0)):.2f}",
                "Meaning-level similarity from Sentence-Transformers embeddings",
            ],
            [
                "Jaccard over word 3-shingles",
                f"{float(weights.get('jaccard', 0)):.2f}",
                "Verbatim word-sequence overlap",
            ],
        ]
        story.append(self._table(weight_rows, col_widths=[50 * mm, 22 * mm, 98 * mm]))
        story.append(Spacer(1, 6))

        thresholds = methodology.get("thresholds", {})
        if thresholds:
            story.append(
                Paragraph(
                    "Match thresholds - high: "
                    f"&ge; {float(thresholds.get('high', 0)):.2f}, medium: "
                    f"{float(thresholds.get('medium', 0)):.2f} - "
                    f"{float(thresholds.get('high', 0)):.2f}, low: "
                    f"&ge; {float(thresholds.get('match', 0)):.2f}. "
                    "The overall similarity is the length-weighted share of the "
                    "document whose best corpus match clears the match threshold.",
                    self.styles["BodyTiny"],
                )
            )
        if methodology.get("embedding_model"):
            story.append(
                Paragraph(
                    f"Embedding model: {methodology['embedding_model']}.",
                    self.styles["BodyTiny"],
                )
            )
        story.append(Spacer(1, 6))

        # ------------------------------------------------------------------
        # Disclaimer
        # ------------------------------------------------------------------
        story.append(Paragraph("6. Disclaimer & Limitations", self.styles["SectionHeading"]))
        story.append(
            Paragraph(
                "<b>Similarity is not proof of plagiarism.</b> A similarity score "
                "measures textual overlap only. Overlapping text may be the result of "
                "legitimate quotation, shared methodology, common disciplinary "
                "phrasing, or a template, none of which constitute academic "
                "misconduct. Conversely, a low score does not guarantee originality: "
                "paraphrase, translation, and image-only or tabular content can "
                "defeat automated comparison.",
                self.styles["Callout"],
            )
        )
        story.append(
            Paragraph(
                "Detection is limited to the documents present in this reference "
                "corpus. OpenCheckAI does not search the internet, commercial "
                "plagiarism databases, or unpublished sources, and it cannot detect "
                "text that was not uploaded to the corpus. Every result should be "
                "reviewed by a qualified human before any academic or professional "
                "decision is made.",
                self.styles["Callout"],
            )
        )

        doc.build(story, onFirstPage=self._decorate, onLaterPages=self._decorate)
        logger.info("Generated report %s", target)
        return str(target)

    # -- components -------------------------------------------------------
    def _table(self, rows: List[List[str]], col_widths: List[float]) -> Table:
        table = Table(rows, colWidths=col_widths, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        return table

    def _metric_row(self, analysis: Dict) -> Table:
        similarity = float(analysis.get("overall_similarity", 0.0))
        originality = float(analysis.get("originality_score", 0.0))
        matched = int(analysis.get("matched_passages", 0))
        sources = int(analysis.get("matched_documents", 0))

        cells = [
            Paragraph(
                f'<font color="#DC2626"><b>{similarity:.2f}%</b></font>',
                self.styles["MetricValue"],
            ),
            Paragraph(
                f'<font color="#0D9488"><b>{originality:.2f}%</b></font>',
                self.styles["MetricValue"],
            ),
            Paragraph(f"<b>{matched}</b>", self.styles["MetricValue"]),
            Paragraph(f"<b>{sources}</b>", self.styles["MetricValue"]),
        ]
        labels = [
            "Overall similarity",
            "Originality",
            "Matching passages",
            "Sources matched",
        ]
        header = [Paragraph(l, self.styles["MetricLabel"]) for l in labels]

        table = Table([header, cells], colWidths=[42 * mm] * 4)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                    ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        return table

    def _match_block(self, match: Dict) -> List:
        level = str(match.get("level", "low"))
        color = LEVEL_COLORS.get(level, BLUE)
        score = float(match.get("score", 0.0))

        out: List = []
        header = Table(
            [
                [
                    Paragraph(
                        f"<b>Passage {int(match.get('passage_index', 0)) + 1}</b>",
                        self.styles["BodySmall"],
                    ),
                    Paragraph(
                        f'<font color="{LEVEL_HEX.get(level, "#2563EB")}">'
                        f"<b>{level.upper()}</b></font>",
                        self.styles["BodySmall"],
                    ),
                    Paragraph(f"<b>{score * 100:.1f}%</b>", self.styles["BodySmall"]),
                ]
            ],
            colWidths=[70 * mm, 50 * mm, 50 * mm],
        )
        header.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                    ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        out.append(header)
        out.append(Spacer(1, 3))

        out.append(
            Paragraph(
                f"<b>Source:</b> {self._escape(str(match.get('source_document_name', 'Unknown')))}"
                f" &nbsp;&nbsp; <b>TF-IDF:</b> {float(match.get('tfidf_score', 0)) * 100:.1f}%"
                f" &nbsp; <b>Semantic:</b> {float(match.get('semantic_score', 0)) * 100:.1f}%"
                f" &nbsp; <b>Jaccard:</b> {float(match.get('jaccard_score', 0)) * 100:.1f}%",
                self.styles["BodyTiny"],
            )
        )
        out.append(
            Paragraph(
                "<b>Candidate passage:</b><br/>" + self._escape(str(match.get("passage_text", ""))),
                self.styles["BodySmall"],
            )
        )
        out.append(
            Paragraph(
                "<b>Matching source text:</b><br/>"
                + self._escape(str(match.get("matched_text", ""))),
                self.styles["BodySmall"],
            )
        )
        out.append(Spacer(1, 10))
        return out

    def _decorate(self, canvas, doc) -> None:
        canvas.saveState()
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.5)
        canvas.line(18 * mm, 14 * mm, A4[0] - 18 * mm, 14 * mm)
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(GREY)
        canvas.drawString(18 * mm, 9 * mm, "OpenCheckAI - Similarity Analysis Report")
        canvas.drawRightString(
            A4[0] - 18 * mm, 9 * mm, f"Page {doc.page}"
        )
        canvas.restoreState()

    @staticmethod
    def _format_date(value) -> str:
        if not value:
            return "-"
        if isinstance(value, datetime):
            return value.strftime("%d %b %Y, %H:%M UTC")
        return str(value)
