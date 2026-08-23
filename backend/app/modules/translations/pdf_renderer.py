"""PDF rendering for saved Vietnamese article translations."""

from html import escape

from weasyprint import HTML

from app.modules.translations.schemas import TranslationResponse


class TranslationPdfRenderer:
    """Render a user-owned translation into a Vietnamese-capable PDF document."""

    def render(self, translation: TranslationResponse) -> bytes:
        """Create a downloadable PDF with article metadata and bilingual content."""
        rendered_html = f"""
        <html><head><meta charset="utf-8"><style>
        @page {{ size: A4; margin: 22mm 18mm; }}
        body {{ font-family: 'Noto Sans', sans-serif; color: #172033; line-height: 1.6; }}
        h1 {{ color: #073b8e; font-size: 22px; }} h2 {{ color: #073b8e; margin-top: 26px; }}
        .meta {{ color: #52606d; font-size: 10px; }} .content {{ white-space: pre-wrap; }}
        </style></head><body>
        <h1>{escape(translation.article_title)}</h1>
        <p class="meta">Translation model: {escape(translation.model_id)}<br>
        Generated: {translation.created_at.strftime("%Y-%m-%d %H:%M UTC")}</p>
        <h2>Vietnamese translation</h2><div class="content">
        {escape(translation.translated_text_vi)}</div>
        <h2>Original English article</h2><div class="content">
        {escape(translation.original_text_en)}</div>
        </body></html>
        """
        return HTML(string=rendered_html).write_pdf()
