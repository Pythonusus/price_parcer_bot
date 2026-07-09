from hashlib import sha256


def hash_content(content: str) -> str:
    """Calculate SHA-256 hash for content and return it as a string."""
    return sha256(content.encode("utf-8")).hexdigest()
