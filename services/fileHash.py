# File hashing service: reads file content from disk and makes a SHA-256 fingerprint.
# Same content always gives the same fingerprint, whatever the file is called.
# It reads the bytes of a file. The text of a file is read by readText in fileSystem.py.

import hashlib

PARTIAL_BYTES = 64 * 1024            # how much of the start we hash first
CHUNK_BYTES = 1024 * 1024            # how much we read at a time for a full hash


def partialHash(path):
    # Fingerprint of only the first 64 KB. Cheap, and enough to tell most files apart
    with open(path, "rb") as f:
        data = f.read(PARTIAL_BYTES)
    return hashlib.sha256(data).hexdigest()


def fullHash(path):
    # Fingerprint of the whole file, read in chunks so a huge file never fills memory
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(CHUNK_BYTES)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()
