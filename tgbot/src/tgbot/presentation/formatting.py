from html import escape


def mono(text: str | None) -> str:
    return f"<code>{escape(text or '')}</code>"
