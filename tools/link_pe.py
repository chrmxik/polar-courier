"""Link the freestanding i386 game as a PE32 Windows console executable."""
from collections import defaultdict
import struct
import sys
from pathlib import Path

from link_com import Object, relocate, symbols

IMAGE_BASE = 0x00400000
PAGE = 4096
FILE_ALIGNMENT = 512
KERNEL_API = ("GetStdHandle", "GetConsoleMode", "SetConsoleMode", "ReadFile", "WriteFile", "ExitProcess")


def align(value, boundary):
    return (value + boundary - 1) // boundary * boundary


def import_table(rva):
    # One import descriptor plus a zero descriptor. The lookup table and IAT
    # start with identical entries. The Windows loader fills the IAT in memory.
    names_offset = 40 + 8 * (len(KERNEL_API) + 1)
    strings = bytearray(b"KERNEL32.dll\0")
    name_rvas = []
    for name in KERNEL_API:
        strings.extend(bytes(len(strings) % 2))
        name_rvas.append(rva + names_offset + len(strings))
        strings.extend(b"\0\0" + name.encode("ascii") + b"\0")
    lookup = struct.pack(f"<{len(KERNEL_API) + 1}I", *name_rvas, 0)
    iat = rva + 40 + len(lookup)
    descriptor = struct.pack("<5I", rva + 40, 0, 0, rva + names_offset, iat)
    imports = {f"win_{name}": IMAGE_BASE + iat + 4 * index
               for index, name in enumerate(KERNEL_API)}
    return descriptor + bytes(20) + lookup + lookup + strings, iat, len(lookup), imports


def base_relocations(addresses):
    pages = defaultdict(list)
    for address in sorted(set(addresses)):
        rva = address - IMAGE_BASE
        pages[rva // PAGE * PAGE].append(0x3000 | (rva % PAGE))  # HIGHLOW
    result = bytearray()
    for page, entries in pages.items():
        if len(entries) % 2:
            entries.append(0)  # Pad each block to a multiple of four bytes.
        result.extend(struct.pack(f"<II{len(entries)}H", page, 8 + 2 * len(entries), *entries))
    return result


def link(objects):
    image = bytearray()
    sections = []
    for name, executable, flags in ((".text", True, 0x60000020), (".data", False, 0xC0000040)):
        begin = len(image)
        for obj in objects:
            for index, section in enumerate(obj.sections):
                _, kind, attributes, _, _, size, _, _, alignment, _ = section
                if not attributes & 2 or bool(attributes & 4) != executable or not size:
                    continue
                image.extend(bytes(-len(image) % max(1, alignment)))
                obj.addresses[index] = IMAGE_BASE + PAGE + len(image)
                if kind not in (1, 8):
                    raise ValueError(f"Unsupported allocated section type {kind}")
                image.extend(bytes(size) if kind == 8 else obj.body(index))
        sections.append((name, begin + PAGE, len(image) - begin, flags))
        image.extend(bytes(align(len(image), PAGE) - len(image)))

    imports_rva = len(image) + PAGE
    table, iat_rva, iat_size, imported_symbols = import_table(imports_rva)
    sections.append((".idata", imports_rva, len(table), 0xC0000040))
    image.extend(table)
    exports = symbols(objects)
    entry = exports["win_start"] - IMAGE_BASE

    addresses = relocate(objects, image, IMAGE_BASE + PAGE, {**exports, **imported_symbols})
    image.extend(bytes(align(len(image), PAGE) - len(image)))
    reloc_rva = len(image) + PAGE
    relocations = base_relocations(addresses)
    sections.append((".reloc", reloc_rva, len(relocations), 0x42000040))
    image.extend(relocations)

    pe_offset = 0x80
    dos_header = bytearray(pe_offset)
    dos_header[:2] = b"MZ"
    struct.pack_into("<I", dos_header, 0x3C, pe_offset)
    coff = struct.pack("<HHIIIHH", 0x14C, len(sections), 0, 0, 0, 224, 0x0102)
    headers_size = align(pe_offset + 4 + len(coff) + 224 + 40 * len(sections), FILE_ALIGNMENT)
    code_size = align(sections[0][2], FILE_ALIGNMENT)
    data_size = sum(align(section[2], FILE_ALIGNMENT) for section in sections[1:])
    optional = struct.pack(
        "<HBBIIIIIIIIIHHHHHHIIIIHHIIIIII",
        0x10B, 1, 0, code_size, data_size, 0, entry, sections[0][1], sections[1][1],
        IMAGE_BASE, PAGE, FILE_ALIGNMENT, 6, 0, 0, 0, 6, 0, 0,
        align(PAGE + len(image), PAGE), headers_size, 0, 3, 0x0140,
        1024 * 1024, 4096, 1024 * 1024, 4096, 0, 16,
    )
    directories = bytearray(16 * 8)
    struct.pack_into("<II", directories, 8, imports_rva, 40)
    struct.pack_into("<II", directories, 5 * 8, reloc_rva, len(relocations))
    struct.pack_into("<II", directories, 12 * 8, iat_rva, iat_size)
    assert len(optional) + len(directories) == 224

    header = dos_header + b"PE\0\0" + coff + optional + directories
    payload = bytearray()
    for name, rva, length, flags in sections:
        raw_size = align(length, FILE_ALIGNMENT)
        header.extend(struct.pack("<8sIIIIIIHHI", name.encode(), length, rva, raw_size,
                                  headers_size + len(payload), 0, 0, 0, 0, flags))
        payload.extend(image[rva - PAGE:rva - PAGE + length])
        payload.extend(bytes(raw_size - length))
    return header + bytes(headers_size - len(header)) + payload


if __name__ == "__main__":
    Path(sys.argv[1]).write_bytes(link([Object(Path(path).read_bytes()) for path in sys.argv[2:]]))
