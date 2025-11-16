import os


def record_bytes_to_file(*, b: bytes, tmpdir: str, video_format: str) -> str:
        input_path = os.path.join(tmpdir, f"input.{video_format}")
        with open(input_path, "wb") as f:
            f.write(b)
        return input_path