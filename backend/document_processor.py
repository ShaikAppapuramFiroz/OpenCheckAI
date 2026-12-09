"""
Document text extraction and upload validation.

Supports PDF (PyMuPDF), DOCX (python-docx) and plain text.  Extraction is
real: no placeholder content is ever returned.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Tuple

import docx
import pymupdf

from .config import FILE_SIGNATURES, MIN_TEXT_LENGTH
from .similarity import normalize_text, split_passages, word_count

logger = logging.getLogger("opencheckai.documents")


class DocumentProcessingError(Exception):
    """Raised when a document cannot be processed (bad format, corrupt file)."""


class DocumentProcessor:
    """Handles extraction of text from various document formats."""

    def extract_text(self, file_path: str) -> str:
        """Extract raw text from a PDF, DOCX or TXT file."""
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix == ".pdf":
            return self._extract_from_pdf(path)
        if suffix == ".docx":
            return self._extract_from_docx(path)
        if suffix == ".txt":
            return self._extract_from_txt(path)
        raise DocumentProcessingError(f"Unsupported file format: {suffix or 'unknown'}")

    # -- format specific --------------------------------------------------
    def _extract_from_pdf(self, path: Path) -> str:
        try:
            pages: list[str] = []
            with pymupdf.open(path) as doc:
                if doc.page_count == 0:
                    raise DocumentProcessingError("The PDF contains no pages.")
                for page in doc:
                    pages.append(page.get_text("text"))
            text = "\n\n".join(pages)
        except DocumentProcessingError:
            raise
        except Exception as exc:
            logger.exception("Failed to read PDF %s", path)
            raise DocumentProcessingError(
                "The PDF file could not be read. It may be corrupted or password protected."
            ) from exc

        if not text.strip():
            raise DocumentProcessingError(
                "No selectable text could be extracted from this PDF. "
                "Scanned/image-only PDFs are not supported."
            )
        return text.strip()

    def _extract_from_docx(self, path: Path) -> str:
        try:
            document = docx.Document(str(path))
            blocks = [p.text for p in document.paragraphs]
            # Also pull table cells - academic papers often use them.
            for table in document.tables:
                for row in table.rows:
                    cells = [c.text.strip() for c in row.cells if c.text.strip()]
                    if cells:
                        blocks.append(" | ".join(cells))
            text = "\n\n".join(b for b in blocks if b and b.strip())
        except Exception as exc:
            logger.exception("Failed to read DOCX %s", path)
            raise DocumentProcessingError(
                "The DOCX file could not be read. It may be corrupted."
            ) from exc

        if not text.strip():
            raise DocumentProcessingError("No text could be extracted from this DOCX file.")
        return text.strip()

    def _extract_from_txt(self, path: Path) -> str:
        try:
            raw = path.read_bytes()
        except OSError as exc:
            raise DocumentProcessingError("The text file could not be read.") from exc

        for encoding in ("utf-8", "utf-16", "latin-1"):
            try:
                return raw.decode(encoding).strip()
            except UnicodeDecodeError:
                continue
        raise DocumentProcessingError("The text file uses an unsupported encoding.")

    # -- validation -------------------------------------------------------
    @staticmethod
    def validate_signature(path: Path, extension: str) -> None:
        """Reject files whose bytes do not match the claimed extension."""
        signatures = FILE_SIGNATURES.get(extension, [])
        if not signatures:
            return
        try:
            with open(path, "rb") as handle:
                header = handle.read(8)
        except OSError as exc:
            raise DocumentProcessingError("The uploaded file could not be read.") from exc
        if not any(header.startswith(sig) for sig in signatures):
            raise DocumentProcessingError(
                f"The file content does not match its {extension} extension."
            )

    def process(self, file_path: str) -> Tuple[str, int, int, int]:
        """Extract and validate a document.

        Returns ``(normalized_text, word_count, char_count, paragraph_count)``.
        """
        path = Path(file_path)
        extension = path.suffix.lower()
        self.validate_signature(path, extension)

        raw = self.extract_text(str(path))
        text = normalize_text(raw)

        if len(text) < MIN_TEXT_LENGTH:
            raise DocumentProcessingError(
                f"The document contains too little extractable text "
                f"({len(text)} characters, minimum {MIN_TEXT_LENGTH})."
            )

        paragraphs = split_passages(text)
        return text, word_count(text), len(text), len(paragraphs)


def sanitize_filename(filename: str) -> str:
    """Return a safe, collision-resistant filename."""
    name = Path(filename or "document").name
    name = re.sub(r"[^A-Za-z0-9._-]", "_", name).strip("._") or "document"
    return name[:180]
