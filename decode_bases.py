import argparse
import base64
import binascii
import sys
from typing import Optional


def _read_input(arg: Optional[str], from_file: Optional[str]) -> str:
    if from_file:
        with open(from_file, "r", encoding="utf-8") as f:
            return f.read().strip()
    if arg is None or arg == "-":
        return sys.stdin.read().strip()
    return arg.strip()

def _write_output(data: bytes, mode: str, out: Optional[str]) -> None:
    if out:
        with open(out, "wb") as f:
            f.write(data)
        return

    if mode == "raw":
        # write raw bytes to stdout
        sys.stdout.buffer.write(data)
    elif mode == "hex":
        print(data.hex())
    else:  # text
        try:
            print(data.decode("utf-8"))
        except UnicodeDecodeError:
            print(data.decode("utf-8", errors="replace"))

def _fix_padding_b64(s: str) -> str:
    # Normalize whitespace and fix padding to multiple of 4
    s = s.strip().replace("\n", "").replace(" ", "")
    pad = (-len(s)) % 4
    if pad:
        s += "=" * pad
    return s

def _fix_padding_b32(s: str) -> str:
    # Base32 length should be multiple of 8
    s = s.strip().replace("\n", "").replace(" ", "")
    pad = (-len(s)) % 8
    if pad:
        s += "=" * pad
    return s

# --------------------------
# Decoders
# --------------------------

def decode_b64(s: str) -> bytes:
    s = _fix_padding_b64(s)
    return base64.b64decode(s, validate=False)

def decode_b64url(s: str) -> bytes:
    s = s.replace("-", "+").replace("_", "/")
    s = _fix_padding_b64(s)
    return base64.b64decode(s, validate=False)

def decode_b32(s: str) -> bytes:
    s = _fix_padding_b32(s.upper())
    return base64.b32decode(s, casefold=True)

def decode_hex(s: str) -> bytes:
    s = "".join(s.split())  # remove all whitespace
    if len(s) % 2 == 1:
        # if odd length, prefix a zero nibble
        s = "0" + s
    return binascii.unhexlify(s)

def decode_a85(s: str) -> bytes:
    # ascii85 (a85). Accepts Adobe markers <~ ~> if present.
    s = s.strip()
    try:
        # Try with Adobe wrapper allowed
        return base64.a85decode(s, adobe=True, ignorechars=" \n\t\r")
    except Exception:
        # Fallback: without Adobe markers
        return base64.a85decode(s, adobe=False, ignorechars=" \n\t\r")

def decode_b85(s: str) -> bytes:
    # RFC 1924 base85 (Python calls it b85). No markers.
    s = "".join(s.split())
    return base64.b85decode(s)

# Base58 (Bitcoin alphabet)
_B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_B58_INDEX = {c: i for i, c in enumerate(_B58_ALPHABET)}

def decode_b58(s: str) -> bytes:
    s = s.strip()
    if not s:
        return b""
    # Validate alphabet
    for ch in s:
        if ch not in _B58_INDEX:
            raise ValueError(f"Invalid Base58 character: {ch!r}")
    # Convert base58 string to integer
    num = 0
    for ch in s:
        num = num * 58 + _B58_INDEX[ch]
    # Convert integer to bytes (big-endian)
    # Handle zero specially
    if num == 0:
        full = b""
    else:
        # compute minimum number of bytes required
        length = (num.bit_length() + 7) // 8
        full = num.to_bytes(length, byteorder="big")
    # Add leading zero bytes for each leading '1'
    n_pad = 0
    for ch in s:
        if ch == "1":
            n_pad += 1
        else:
            break
    return b"\x00" * n_pad + full

# --------------------------
# Auto-detect (best effort)
# --------------------------

def try_auto(s: str) -> bytes:
    s_stripped = s.strip()
    # Heuristic ordering by typical usage
    decoders = [
        ("b64url", decode_b64url),
        ("b64", decode_b64),
        ("b32", decode_b32),
        ("b58", decode_b58),
        ("hex", decode_hex),
        ("a85", decode_a85),
        ("b85", decode_b85),
    ]
    last_err = None
    for name, fn in decoders:
        try:
            return fn(s_stripped)
        except Exception as e:
            last_err = e
            continue
    # If all fail, raise last error
    raise ValueError(f"Auto-detect failed: {last_err}")

# --------------------------
# CLI
# --------------------------

def main():
    p = argparse.ArgumentParser(
        description="Decode common base encodings (b64, b64url, b32, b58, a85, b85, hex)."
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    def add_common(sp):
        sp.add_argument("data", nargs="?", help="Data string to decode (use '-' to read from STDIN)")
        sp.add_argument("--file", "-f", help="Read input from file (text)")
        sp.add_argument("--out", "-o", help="Write decoded bytes to file")
        sp.add_argument("--mode", choices=["text", "hex", "raw"], default="text",
                        help="How to print to STDOUT if --out not provided (default: text)")

    add_common(sub.add_parser("b64", help="Decode Base64"))
    add_common(sub.add_parser("b64url", help="Decode URL-safe Base64"))
    add_common(sub.add_parser("b32", help="Decode Base32"))
    add_common(sub.add_parser("b58", help="Decode Base58 (Bitcoin alphabet)"))
    add_common(sub.add_parser("a85", help="Decode Ascii85 (Adobe)"))
    add_common(sub.add_parser("b85", help="Decode RFC1924 Base85"))
    add_common(sub.add_parser("hex", help="Decode hex (Base16)"))
    add_common(sub.add_parser("auto", help="Try to auto-detect encoding"))

    args = p.parse_args()

    data_str = _read_input(args.data, args.file)

    if args.cmd == "b64":
        decoded = decode_b64(data_str)
    elif args.cmd == "b64url":
        decoded = decode_b64url(data_str)
    elif args.cmd == "b32":
        decoded = decode_b32(data_str)
    elif args.cmd == "b58":
        decoded = decode_b58(data_str)
    elif args.cmd == "a85":
        decoded = decode_a85(data_str)
    elif args.cmd == "b85":
        decoded = decode_b85(data_str)
    elif args.cmd == "hex":
        decoded = decode_hex(data_str)
    elif args.cmd == "auto":
        decoded = try_auto(data_str)
    else:
        raise SystemExit("Unknown command")

    _write_output(decoded, args.mode, args.out)

if __name__ == "__main__":
    main()
