# Base64
python decode_bases.py b64 "SGVsbG8h"

# URL-safe Base64 (наприклад, частини JWT)
python decode_bases.py b64url "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0In0"

# Base32
python decode_bases.py b32 "JBSWY3DPEBLW64TMMQ======"

# Base58 (Bitcoin alphabet)
python decode_bases.py b58 "3vQB7B6MrGQZaxCuFg4oh"

# Ascii85 (Adobe a85, підтримує <~ ~>)
python decode_bases.py a85 "<~87cURD]j7BEbo80~>"

# RFC1924 Base85
python decode_bases.py b85 "NM&qnZy;B1bL"

# Hex (Base16)
python decode_bases.py hex "48656c6c6f20576f726c6421"

# Читати з stdin
echo "SGVsbG8=" | python decode_bases.py b64 -

# Записати результат у файл + задати режим виводу
python decode_bases.py b64 "SGVsbG8=" --out hello.txt
python decode_bases.py b64 "SGVsbG8=" --mode hex
python decode_bases.py b64 "SGVsbG8=" --mode raw > out.bin

# Автовизначення (best-effort)
python decode_bases.py auto "JBSWY3DPEBLW64TMMQ======"
