"""Link a single freestanding LLVM wasm object with one function and no relocations."""
import sys
from pathlib import Path


def leb(value):
    result = bytearray()
    while value >= 128:
        result.append((value & 127) | 128)
        value >>= 7
    return bytes(result) + bytes([value])


def read_leb(data, offset):
    value, shift = 0, 0
    while True:
        byte = data[offset]
        offset += 1
        value |= (byte & 127) << shift
        if byte < 128:
            return value, offset
        shift += 7


def section(kind, body):
    return bytes([kind]) + leb(len(body)) + body


def name(value):
    return leb(len(value)) + value


def link(data):
    header = b"\x00asm\x01\x00\x00\x00"
    if not data.startswith(header):
        raise ValueError("Expected a WebAssembly object")
    parts = {}
    offset = len(header)
    while offset < len(data):
        kind = data[offset]
        size, start = read_leb(data, offset + 1)
        offset = start + size
        body = data[start:offset]
        if kind == 0:
            length, name_at = read_leb(body, 0)
            if body[name_at:name_at + length].startswith(b"reloc."):
                raise ValueError("This one-function link cannot apply relocations")
        else:
            parts[kind] = body

    expected_import = b"\x01" + name(b"env") + name(b"__linear_memory") + b"\x02\x00\x00"
    if set(parts) != {1, 2, 3, 10} or parts[2] != expected_import or parts[3] != b"\x01\x00":
        raise ValueError("Expected one function using only linear memory")

    memory = b"\x01\x00\x01"  # One memory, one initial 64 KiB page.
    exports = b"\x02" + name(b"vm_run") + b"\x00\x00" + name(b"memory") + b"\x02\x00"
    return (header + section(1, parts[1]) + section(3, parts[3]) + section(5, memory)
            + section(7, exports) + section(10, parts[10]))


if __name__ == "__main__":
    Path(sys.argv[2]).write_bytes(link(Path(sys.argv[1]).read_bytes()))
