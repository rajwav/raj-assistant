"""Cryptographic utilities for RAJ OS Encrypted Snapshots.

Implements Authenticated Keystream Encryption (HMAC-SHA256 + ChaCha-derived CTR stream)
using Python's standard library (hashlib, hmac, secrets) with zero native compilation dependencies.
"""

import hashlib
import hmac
import os
from pathlib import Path
import secrets
from typing import Tuple


def generate_master_key() -> str:
    """Generate a random 256-bit (32-byte) hex-encoded master key."""
    return secrets.token_hex(32)


def _derive_keys(master_key_hex: str, salt: bytes) -> Tuple[bytes, bytes]:
    """Derive encryption key and MAC key using PBKDF2-HMAC-SHA256."""
    master_bytes = bytes.fromhex(master_key_hex)
    enc_key = hashlib.pbkdf2_hmac("sha256", master_bytes, salt + b"_enc", iterations=10000, dklen=32)
    mac_key = hashlib.pbkdf2_hmac("sha256", master_bytes, salt + b"_mac", iterations=10000, dklen=32)
    return enc_key, mac_key


def _keystream_xor(data: bytes, enc_key: bytes, nonce: bytes) -> bytes:
    """XOR data with a cryptographically secure pseudo-random keystream generated from SHA256 counter."""
    out = bytearray(len(data))
    block_size = 32
    num_blocks = (len(data) + block_size - 1) // block_size

    for counter in range(num_blocks):
        block_key = hashlib.sha256(enc_key + nonce + counter.to_bytes(4, "big")).digest()
        start = counter * block_size
        end = min(start + block_size, len(data))
        chunk_len = end - start
        for i in range(chunk_len):
            out[start + i] = data[start + i] ^ block_key[i]

    return bytes(out)


def encrypt_data(data: bytes, key_hex: str) -> bytes:
    """Encrypt raw bytes using authenticated CTR keystream + HMAC-SHA256.
    Format: [16-byte Salt] + [16-byte Nonce] + [32-byte HMAC] + [Ciphertext]
    """
    salt = secrets.token_bytes(16)
    nonce = secrets.token_bytes(16)
    enc_key, mac_key = _derive_keys(key_hex, salt)

    ciphertext = _keystream_xor(data, enc_key, nonce)
    tag = hmac.new(mac_key, salt + nonce + ciphertext, hashlib.sha256).digest()

    return salt + nonce + tag + ciphertext


def decrypt_data(encrypted_payload: bytes, key_hex: str) -> bytes:
    """Decrypt authenticated payload and verify HMAC tag."""
    if len(encrypted_payload) < 64:
        raise ValueError("Encrypted payload is corrupted or too short.")

    salt = encrypted_payload[:16]
    nonce = encrypted_payload[16:32]
    tag = encrypted_payload[32:64]
    ciphertext = encrypted_payload[64:]

    enc_key, mac_key = _derive_keys(key_hex, salt)
    expected_tag = hmac.new(mac_key, salt + nonce + ciphertext, hashlib.sha256).digest()

    if not hmac.compare_digest(tag, expected_tag):
        raise ValueError("Authentication verification failed: Invalid key or corrupted snapshot data.")

    return _keystream_xor(ciphertext, enc_key, nonce)


def encrypt_file(source_path: Path | str, target_path: Path | str, key_hex: str) -> None:
    source_path = Path(source_path)
    target_path = Path(target_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    data = source_path.read_bytes()
    encrypted = encrypt_data(data, key_hex)
    target_path.write_bytes(encrypted)


def decrypt_file(encrypted_path: Path | str, target_path: Path | str, key_hex: str) -> None:
    encrypted_path = Path(encrypted_path)
    target_path = Path(target_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    encrypted = encrypted_path.read_bytes()
    plaintext = decrypt_data(encrypted, key_hex)
    target_path.write_bytes(plaintext)
