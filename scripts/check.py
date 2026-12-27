#!/usr/bin/env python3
"""Checks that a built libsodium.so is what it says: check.py VERSION INCLUDE_DIR TARGET=FILE...

The version written inside, every public function of the headers, the processor, 16 KB pages, and no other library but the system's.
"""
import re
import struct
import sys
from pathlib import Path

MACHINES = {"arm64-v8a": 183, "armeabi-v7a": 40, "x86_64": 62, "x86": 3, "linux-x86-64": 62}
SYSTEM = {"libc.so", "libdl.so", "libm.so", "libc.so.6", "ld-linux-x86-64.so.2"}


class Elf:
    def __init__(self, path):
        d = self.d = Path(path).read_bytes()
        assert d[:4] == b"\x7fELF" and d[5] == 1, "not a little-endian ELF"
        self.b64 = d[4] == 2
        self.machine = struct.unpack_from("<H", d, 18)[0]
        shoff = struct.unpack_from("<Q", d, 40)[0] if self.b64 else struct.unpack_from("<I", d, 32)[0]
        phoff = struct.unpack_from("<Q", d, 32)[0] if self.b64 else struct.unpack_from("<I", d, 28)[0]
        phsize, phnum, shsize, shnum = struct.unpack_from("<HHHH", d, 54 if self.b64 else 42)
        self.align = []
        for i in range(phnum):
            o = phoff + i * phsize
            if struct.unpack_from("<I", d, o)[0] == 1:
                self.align.append(struct.unpack_from("<Q", d, o + 48)[0] if self.b64 else struct.unpack_from("<I", d, o + 28)[0])
        self.sections = [
            struct.unpack_from("<IIQQQQIIQQ" if self.b64 else "<IIIIIIIIII", d, shoff + i * shsize) for i in range(shnum)
        ]

    def text(self, section, at):
        start = section[4] + at
        return self.d[start : self.d.index(b"\0", start)].decode()

    def exported(self):
        names = set()
        for s in (s for s in self.sections if s[1] == 11):
            for o in range(s[4], s[4] + s[5], s[9]):
                if self.b64:
                    name, info, _, index = struct.unpack_from("<IBBH", self.d, o)
                else:
                    name, _, _, info, _, index = struct.unpack_from("<IIIBBH", self.d, o)
                if index and info >> 4 in (1, 2):
                    names.add(self.text(self.sections[s[6]], name))
        return names

    def dynamic(self):
        """The libraries it needs, and whether its code is rewritten when loaded."""
        needed, textrel = set(), False
        for s in (s for s in self.sections if s[1] == 6):
            for o in range(s[4], s[4] + s[5], s[9]):
                tag, value = struct.unpack_from("<qQ" if self.b64 else "<iI", self.d, o)
                if tag == 1:
                    needed.add(self.text(self.sections[s[6]], value))
                textrel |= tag == 22 or (tag == 30 and bool(value & 4))
        return needed, textrel


def public_functions(include):
    names = set()
    for header in Path(include).rglob("*.h"):
        text = re.sub(r"/\*.*?\*/", "", header.read_text(), flags=re.S)
        names |= set(re.findall(r"\bSODIUM_EXPORT(?:_WEAK)?\s[^;{]*?\b((?:crypto|sodium|randombytes)[a-z0-9_]*)\s*\(", text))
    return names


def main():
    version, include, *files = sys.argv[1:]
    functions = public_functions(include)
    problems = [] if len(functions) > 500 else [f"only {len(functions)} functions found in the headers"]
    for item in files:
        target, path = item.split("=", 1)
        elf = Elf(path)
        needed, textrel = elf.dynamic()
        inside = {v.decode() for v in re.findall(rb"\0(1\.\d+\.\d+)(?=\0)", elf.d)}
        missing = sorted(functions - elf.exported())
        checks = {
            f"the version inside is {inside}, not {version}": inside == {version},
            f"processor {elf.machine}": elf.machine == MACHINES[target],
            f"{len(missing)} functions are missing: {missing[:8]}": not missing,
            f"pages of {elf.align}": target.startswith("linux") or min(elf.align) >= 16384,
            f"needs {needed - SYSTEM}": needed <= SYSTEM,
            "its code is rewritten when loaded (TEXTREL)": not textrel,
        }
        bad = [text for text, good in checks.items() if not good]
        print(f"{target}: {len(elf.d)} bytes, {'; '.join(bad) or f'libsodium {version}, {len(functions)} functions'}")
        problems += [f"{target}: {text}" for text in bad]
    return 1 if problems and print("\n".join(problems), file=sys.stderr) is None else 0


if __name__ == "__main__":
    sys.exit(main())
