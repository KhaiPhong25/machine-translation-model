"""Unit tests for PDF rendering of saved translations."""

import uuid
from datetime import UTC, datetime

from app.modules.translations.pdf_renderer import TranslationPdfRenderer
from app.modules.translations.schemas import TranslationResponse


def test_pdf_renderer_generates_a_pdf_for_vietnamese_translation() -> None:
    """Render a valid PDF for Unicode content without trusting HTML input."""
    translation = TranslationResponse(
        id=uuid.uuid4(),
        article_id=uuid.uuid4(),
        article_title="<Unsafe title>",
        original_text_en="English source.",
        translated_text_vi="Bản dịch tiếng Việt.",
        model_id="test-model",
        chunks_translated=1,
        created_at=datetime.now(UTC),
    )

    document = TranslationPdfRenderer().render(translation)

    assert document.startswith(b"%PDF")
    assert len(document) > 1000
