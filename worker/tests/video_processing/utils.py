import os


def write_file(tmp_dir: str, content: bytes, file_ext: str) -> str:
    input_path = os.path.join(
        tmp_dir, f"input.{file_ext}"
    )  # mp4 - test video fixture format
    with open(input_path, "wb") as f:
        f.write(content)
    return input_path


def read_file(filepath: str) -> bytes:
    with open(filepath, "rb") as b:
        content = b.read()
    return content
