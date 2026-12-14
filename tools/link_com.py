"""Link the freestanding ELF32 i386 objects into a single DOS .COM segment."""
import struct
import sys
from pathlib import Path

ORIGIN = 0x100


class Object:
    def __init__(self, data):
        if (data[:7] != b"\x7fELF\x01\x01\x01"
                or struct.unpack_from("<HH", data, 16) != (1, 3)):
            raise ValueError("Expected a relocatable little-endian i386 ELF object")
        self.data = data
        table, = struct.unpack_from("<I", data, 32)
        entry_size, count = struct.unpack_from("<HH", data, 46)
        self.sections = [struct.unpack_from("<10I", data, table + i * entry_size)
                         for i in range(count)]
        self.addresses = {}

    def body(self, index):
        offset, size = self.sections[index][4:6]
        return self.data[offset:offset + size]

    def symbols(self, index):
        strings = self.body(self.sections[index][6])
        for name, value, _, info, _, section in struct.iter_unpack("<IIIBBH", self.body(index)):
            label = strings[name:strings.index(0, name)].decode()
            yield label, value, info >> 4, section


def symbols(objects):
    globals_by_name = {}
    for obj in objects:
        for index, section in enumerate(obj.sections):
            if section[1] == 2:
                for name, value, binding, source in obj.symbols(index):
                    if binding == 1 and source in obj.addresses:
                        if name in globals_by_name:
                            raise ValueError(f"Duplicate symbol: {name}")
                        globals_by_name[name] = obj.addresses[source] + value

    return globals_by_name


def relocate(objects, image, origin, globals_by_name):
    absolute_addresses = []
    for obj in objects:
        for index, section in enumerate(obj.sections):
            if section[1] != 9 or section[7] not in obj.addresses:
                continue
            symbols = list(obj.symbols(section[6]))
            for offset, info in struct.iter_unpack("<II", obj.body(index)):
                address = obj.addresses[section[7]] + offset
                label, value, _, source = symbols[info >> 8]
                target = obj.addresses[source] + value if source else globals_by_name[label]
                if info & 255 == 2:  # R_386_PC32
                    target -= address
                elif info & 255 == 1:  # R_386_32
                    absolute_addresses.append(address)
                else:
                    raise ValueError(f"Unsupported i386 relocation: {info & 255}")
                position = address - origin
                addend, = struct.unpack_from("<i", image, position)
                struct.pack_into("<I", image, position, (target + addend) & 0xFFFFFFFF)

    return absolute_addresses


def link(objects):
    image = bytearray()

    for obj in objects:
        for index, section in enumerate(obj.sections):
            _, kind, flags, _, _, size, _, _, alignment, _ = section
            if not flags & 2 or not size:
                continue
            padding = -(ORIGIN + len(image)) % max(1, alignment)
            image.extend(bytes(padding))
            obj.addresses[index] = ORIGIN + len(image)
            if kind not in (1, 8):
                raise ValueError(f"Unsupported allocated section type {kind}")
            image.extend(bytes(size) if kind == 8 else obj.body(index))

    globals_by_name = symbols(objects)
    if globals_by_name.get("_start") != ORIGIN or len(image) > 0xE000:
        raise ValueError("DOS entry point or segment size is invalid")

    relocate(objects, image, ORIGIN, globals_by_name)
    return image


if __name__ == "__main__":
    Path(sys.argv[1]).write_bytes(link([Object(Path(path).read_bytes()) for path in sys.argv[2:]]))
