import os


def bytes_to_file(tmp_dir: str, b: bytes) -> str:
    input_path = os.path.join(tmp_dir, "input.mp4")  # mp4 - test video fixture format
    with open(input_path, "wb") as f:
        f.write(b)

    return input_path


def file_to_bytes(filepath: str) -> bytes:
    with open(filepath, "rb") as b:
        return b.read()
