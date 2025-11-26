import os
import tempfile


def bytes_to_file(b: bytes) -> str:
    tmpdir = tempfile.mkdtemp(prefix="test-")
    input_path = os.path.join(tmpdir, "input.mp4")  # mp4 - test video fixture format
    with open(input_path, "wb") as f:
        f.write(b)

    return input_path
