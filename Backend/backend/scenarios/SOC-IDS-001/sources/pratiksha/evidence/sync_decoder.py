#!/usr/bin/env python3
"""
SOC Arena Challenge Artifact: sync_decoder.py
Attack Chain 4 - RC4 Telemetry Decoder (Pure Python, Zero External Dependencies)

Key Derivation:
  rc4_key = SHA-256(attack3_secret_password.encode("utf-8")).digest()[:16]
  where attack3_secret_password is the password recovered from Attack Chain 3
  (format: db_admin:<PASSWORD>).

Usage:
  python sync_decoder.py --blob "<BASE64_FROM_PROXY_OR_DNS_LOG>" --secret "<ATTACK3_PASSWORD>"
"""

import argparse
import base64
import hashlib


def rc4_crypt(data: bytes, key: bytes) -> bytes:
    s = list(range(256))
    j = 0
    for i in range(256):
        j = (j + s[i] + key[i % len(key)]) % 256
        s[i], s[j] = s[j], s[i]
    out = bytearray()
    i = 0
    j = 0
    for byte in data:
        i = (i + 1) % 256
        j = (j + s[i]) % 256
        s[i], s[j] = s[j], s[i]
        out.append(byte ^ s[(s[i] + s[j]) % 256])
    return bytes(out)


def decode_blob(blob_b64: str, secret: str) -> str:
    key = hashlib.sha256(secret.encode("utf-8")).digest()[:16]
    ciphertext = base64.b64decode(blob_b64)
    return rc4_crypt(ciphertext, key).decode("utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Decode Attack Chain 4 RC4 telemetry blob.")
    parser.add_argument("--blob", required=True, help="Base64 ciphertext from proxy User-Agent or DNS TXT log.")
    parser.add_argument("--secret", required=True, help="Staged password recovered from Attack Chain 3.")
    args = parser.parse_args()
    print(decode_blob(args.blob, args.secret))


if __name__ == "__main__":
    main()
