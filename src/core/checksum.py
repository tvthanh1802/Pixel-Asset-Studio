"""Streamed SHA-256 for assets and releases."""
import hashlib

def file_digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        while chunk:=f.read(1024*1024):h.update(chunk)
    return h.hexdigest()
