"""
Reference corpus management.

The corpus is the set of documents a candidate paper is compared against.
It has two parts:

* **Global references** - seeded from ``backend/corpus_seed/*.txt`` on first
  run.  They are shared by every user.
* **User references** - documents the user uploaded and marked as
  references.  They are private to that user.

Corpus contents are stored in the database so that analysis results can be
reproduced and the corpus can be managed through the API.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import List, Optional, Sequence

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from .models import Document
from .similarity import ReferenceDocument

logger = logging.getLogger("opencheckai.corpus")

SEED_DIR = Path(__file__).resolve().parent / "corpus_seed"


def seed_global_corpus(db: Session) -> int:
    """Insert the bundled reference documents if they are not present yet.

    Returns the number of documents that were added.
    """
    if not SEED_DIR.exists():
        logger.info("No seed corpus directory found at %s", SEED_DIR)
        return 0

    existing = {
        name
        for (name,) in db.execute(select(Document.filename).where(Document.owner_id.is_(None)))
    }

    added = 0
    for path in sorted(SEED_DIR.glob("*.txt")):
        if path.name in existing:
            continue
        try:
            text = path.read_text(encoding="utf-8").strip()
        except OSError:
            logger.warning("Could not read seed document %s", path)
            continue
        if len(text) < 200:
            logger.warning("Skipping short seed document %s", path.name)
            continue

        db.add(
            Document(
                owner_id=None,
                filename=path.stem.replace("_", " ").title(),
                stored_path=str(path),
                doc_type="reference",
                file_type="txt",
                size_bytes=len(text),
                word_count=len(text.split()),
                char_count=len(text),
                paragraph_count=len([p for p in text.split("\n\n") if p.strip()]),
                extracted_text=text,
                status="ready",
            )
        )
        added += 1

    if added:
        db.commit()
        logger.info("Seeded %d global reference documents", added)
    return added


def corpus_size(db: Session) -> int:
    """Total number of reference documents available to the platform."""
    return len(
        db.execute(select(Document.id).where(Document.doc_type == "reference")).all()
    )


def get_reference_documents(
    db: Session,
    user_id: int,
    scope: str = "corpus",
    exclude_document_id: Optional[int] = None,
) -> List[ReferenceDocument]:
    """Collect the reference documents to compare against.

    ``scope``:
      * ``corpus``    - reference documents: the global seeded corpus plus
                        the user's own uploaded reference documents
      * ``documents`` - the user's own uploaded papers (so two of the user's
                        uploads can be compared with each other)
      * ``all``       - both of the above
    """
    conditions = []

    if scope in ("corpus", "all"):
        conditions.append(
            and_(
                Document.doc_type == "reference",
                or_(Document.owner_id.is_(None), Document.owner_id == user_id),
            )
        )

    if scope in ("documents", "all"):
        conditions.append(
            and_(Document.doc_type == "paper", Document.owner_id == user_id)
        )

    if not conditions:
        return []

    stmt = select(Document).where(or_(*conditions))
    if exclude_document_id is not None:
        stmt = stmt.where(Document.id != exclude_document_id)

    rows = db.execute(stmt).scalars().all()

    references: List[ReferenceDocument] = []
    for doc in rows:
        text = (doc.extracted_text or "").strip()
        if len(text) < 100:
            continue
        references.append(
            ReferenceDocument(id=doc.id, name=doc.filename, text=text)
        )
    return references
