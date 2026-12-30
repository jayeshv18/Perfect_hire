import html


def escape_html(text: str | None) -> str:
    """Escapes user or LLM generated text for safe HTML injection."""
    if not text:
        return ""
    return html.escape(str(text))
