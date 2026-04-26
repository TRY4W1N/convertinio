from urllib.parse import quote

from fastapi.routing import APIRoute

from manager.presentation.http.controllers.task.router import task_router
from manager.presentation.http.headers import build_content_disposition


def test_task_router_contains_file_analysis_endpoints() -> None:
    routes = {
        (route.path, tuple(sorted(route.methods)))
        for route in task_router.routes
        if isinstance(route, APIRoute)
    }

    assert (
        "/task/{task_id}/files/{file_id}/analysis",
        ("POST",),
    ) in routes
    assert (
        "/task/{task_id}/files/{file_id}/analysis",
        ("GET",),
    ) in routes
    assert (
        "/task/{task_id}/params",
        ("PATCH",),
    ) in routes


def test_content_disposition_supports_unicode_filename() -> None:
    filename = "Видео с русским названием_result.mp4"

    header = build_content_disposition(filename)

    assert header.encode("latin-1")
    assert 'filename="result.mp4"' in header
    assert f"filename*=UTF-8''{quote(filename, safe='')}" in header


def test_content_disposition_keeps_ascii_filename_readable() -> None:
    filename = "video_result.mp4"

    header = build_content_disposition(filename)

    assert header.encode("latin-1")
    assert 'filename="video_result.mp4"' in header
    assert f"filename*=UTF-8''{quote(filename, safe='')}" in header


def test_content_disposition_sanitizes_dangerous_fallback_chars() -> None:
    filename = 'bad"/path\\name\r\nfile.mp4'

    header = build_content_disposition(filename)

    assert header.encode("latin-1")
    assert 'filename="name_file.mp4"' in header
    fallback = header.split('filename="', maxsplit=1)[1].split('"', maxsplit=1)[0]
    assert '"' not in fallback
    assert "\\" not in fallback
    assert "/" not in fallback
    assert "\r" not in fallback
    assert "\n" not in fallback
    assert f"filename*=UTF-8''{quote(filename, safe='')}" in header
