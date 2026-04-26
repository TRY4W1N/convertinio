from urllib.parse import quote


def _sanitize_filename_part(value: str) -> str:
    chars: list[str] = []
    pending_separator = False
    for char in value:
        if char.isascii() and (char.isalnum() or char in {"_", "-"}):
            if pending_separator and chars:
                chars.append("_")
            chars.append(char)
            pending_separator = False
            continue

        pending_separator = True
    return "".join(chars).strip("_")


def _build_ascii_filename_fallback(filename: str) -> str:
    basename = filename.replace("\\", "/").rsplit("/", maxsplit=1)[-1].strip()
    stem, separator, suffix = basename.rpartition(".")
    if not separator or not stem:
        stem = basename
        suffix = ""

    safe_stem = _sanitize_filename_part(stem) or "download"
    safe_suffix = _sanitize_filename_part(suffix)
    if safe_suffix:
        return f"{safe_stem}.{safe_suffix}"
    return safe_stem


def build_content_disposition(filename: str) -> str:
    fallback = _build_ascii_filename_fallback(filename)
    encoded_filename = quote(filename, safe="")
    return f"attachment; filename=\"{fallback}\"; filename*=UTF-8''{encoded_filename}"
