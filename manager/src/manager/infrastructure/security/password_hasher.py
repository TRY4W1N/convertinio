import base64
import hashlib
import hmac
import secrets


class PBKDF2PasswordHasher:
    def __init__(self, iterations: int = 120_000) -> None:
        self._iterations = iterations

    def hash_password(self, password: str) -> str:
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, self._iterations
        )
        return self._encode(salt=salt, digest=digest)

    def verify_password(self, password: str, password_hash: str) -> bool:
        algo, iterations_str, salt_b64, digest_b64 = password_hash.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        iterations = int(iterations_str)
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, iterations
        )
        return hmac.compare_digest(actual, expected)

    def _encode(self, salt: bytes, digest: bytes) -> str:
        salt_b64 = base64.b64encode(salt).decode("ascii")
        digest_b64 = base64.b64encode(digest).decode("ascii")
        return f"pbkdf2_sha256${self._iterations}${salt_b64}${digest_b64}"
