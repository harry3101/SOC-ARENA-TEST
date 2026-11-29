"""
guid_utils.py - Deterministic GUID generation utilities for Windows simulation.
"""

from __future__ import annotations
import uuid
import hashlib


def generate_deterministic_guid(seed: int, domain: str, identifier: str) -> str:
    """
    Generate an RFC 4122 v4-formatted deterministic GUID string enclosed in braces.
    Ensures different scenario seeds produce unique GUIDs while executions with the same
    seed produce stable, reproducible GUIDs.
    Avoids accidental forbidden substrings (such as 'C2') in hex characters.
    """
    counter = 0
    while True:
        raw_str = f"soc-arena-guid:{seed}:{domain}:{identifier}:{counter}"
        digest = hashlib.sha256(raw_str.encode("utf-8")).digest()[:16]
        byte_array = bytearray(digest)
        byte_array[6] = (byte_array[6] & 0x0F) | 0x40  # version 4
        byte_array[8] = (byte_array[8] & 0x3F) | 0x80  # RFC 4122 variant
        u_str = str(uuid.UUID(bytes=bytes(byte_array))).upper()
        if "C2" not in u_str:
            return f"{{{u_str}}}"
        counter += 1
