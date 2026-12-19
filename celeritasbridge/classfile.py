"""Read JVM symbols. The narrowly scoped remapper never rewrites JVM instructions.

Only pinned addon class files enter the renamer. No class is loaded or executed.
JVM modified UTF-8 is not decoded and re-encoded: original bytes stay intact except
for explicit ASCII fragments in CONSTANT_Utf8 slots.
"""
from __future__ import annotations
from collections.abc import Mapping
from struct import pack, unpack_from
from dataclasses import dataclass
import re


class Refused(ValueError):
    """No output may be published after this exception."""


def require(condition: bool, reason: str):
    if not condition:
        raise Refused(reason)


@dataclass(frozen=True)
class Member:
    owner: str
    name: str
    descriptor: str
    kind: int  # 9 field, 10 class method, 11 interface method


class ClassFile:
    def __init__(self, data: bytes):
        self.data = data
        require(data[:4] == b"\xca\xfe\xba\xbe", "Not a JVM class file")
        self.major = self.u2(6)
        count = self.u2(8)
        p = 10
        self.pool = [None]
        self.spans = []
        while len(self.pool) < count:
            require(p < len(data), "Truncated constant pool")
            tag = data[p]
            p += 1
            if tag == 1:
                size = self.u2(p)
                value = data[p + 2:p + 2 + size]
                require(len(value) == size, "Truncated UTF-8")
                self.spans.append((p, value))
                self.pool.append(value)
                p += 2 + size
            elif tag in (3, 4, 5, 6):
                n = 2 if tag in (5, 6) else 1
                if tag==5:
                    require(p+8<=len(data),"Truncated long")
                    self.pool.extend([(tag,unpack_from(">q",data,p)[0]),None])
                elif tag==3:
                    require(p+4<=len(data), "Truncated integer")
                    self.pool.append((tag,unpack_from(">i",data,p)[0]))
                else:
                    self.pool.extend([None] * n)
                p += 4 * n
            elif tag in (7, 8, 16, 19, 20):
                self.pool.append((tag, self.u2(p)))
                p += 2
            elif tag == 15:
                self.pool.append(None)
                p += 3
            elif tag in (9, 10, 11, 12, 17, 18):
                self.pool.append((tag, self.u2(p), self.u2(p + 2)))
                p += 4
            else:
                raise Refused(f"Unknown JVM constant pool tag {tag}")
        self.tail = p
        self.flags = self.u2(p)
        self.name = self.classname(self.u2(p + 2))
        self.super_name = self.classname(self.u2(p+4)) if self.u2(p+4) else None
        self.catches = {}
        self.local_ranges = {}
        p += 6
        n = self.u2(p)
        self.interfaces = [self.classname(self.u2(p + 2 + 2 * i)) for i in range(n)]
        p += 2 + 2 * n
        self.integer_constants = {}
        self.fields, p = self._definitions(p, False)
        self.methods, p = self._definitions(p, True)
        self.references = {}
        for i, val in enumerate(self.pool):
            if isinstance(val, tuple) and val[0] in (9, 10, 11):
                kind, owner, nt_idx = val
                nt = self.pool[nt_idx]
                self.references[i] = Member(self.classname(owner), self.word(nt[1]), self.word(nt[2]), kind)

    def u2(self, p):
        require(0 <= p <= len(self.data) - 2, "Truncated JVM class")
        return unpack_from(">H", self.data, p)[0]

    def u4(self, p):
        require(0 <= p <= len(self.data) - 4, "Truncated JVM class")
        return unpack_from(">I", self.data, p)[0]

    def word(self, index):
        part = self.pool[index]
        require(isinstance(part, bytes), "Expected CONSTANT_Utf8")
        return part.decode("utf-8", errors="replace")

    def classname(self, index):
        return self.word(self.pool[index][1])

    def _definitions(self, p: int, method: bool):
        n, p = self.u2(p), p + 2
        definitions = {}
        for _ in range(n):
            flags, name, desc = self.u2(p), self.word(self.u2(p+2)), self.word(self.u2(p+4))
            size, p = self.u2(p+6), p + 8
            code = None
            for _ in range(size):
                kind, length = self.word(self.u2(p)), self.u4(p+2)
                p += 6
                require(p + length <= len(self.data), "JVM attribute exceeds class size")
                if not method and kind == "ConstantValue" and desc=="I":
                    require(length==2, "Invalid integer ConstantValue")
                    item = self.pool[self.u2(p)]
                    require(isinstance(item,tuple) and item[0]==3, "Invalid integer pool entry")
                    self.integer_constants[(name,desc)] = item[1]
                if method and kind == "Code":
                    l = self.u4(p+4)
                    require(l + 8 <= length, "Truncated method")
                    code = self.data[p+8:p+8+l]
                    end = p+8+l
                    count = self.u2(end)
                    require(end+2+8*count<=p+length,"Truncated exception table")
                    handlers=[]
                    for ex in range(count):
                        base = end+2+ex*8
                        lo,hi,dest,index = unpack_from(">HHHH",self.data,base)
                        require(lo<hi<=l and dest<l,"Invalid exception handler")
                        handlers.append((lo,hi,self.classname(index) if index else None))
                    self.catches[(name,desc)] = handlers
                    # Preserve only typed local ranges, never a debug-name guess.
                    tail = end+2+8*count
                    bounds = p+length
                    nattr = self.u2(tail)
                    tail+=2
                    for _ in range(nattr):
                        key,span = self.word(self.u2(tail)),self.u4(tail+2)
                        tail+=6
                        require(tail+span<=bounds,"Invalid nested Code attribute")
                        if key=="LocalVariableTable":
                            nlocals=self.u2(tail)
                            require(span==2+10*nlocals,"Malformed local variable table")
                            entries=self.local_ranges.setdefault((name,desc),[])
                            for row in range(nlocals):
                                at=tail+2+row*10
                                start,size,_,type_id,slot=unpack_from(">HHHHH",self.data,at)
                                require(start+size<=l,"Local out of range")
                                entries.append((start,start+size,slot,self.word(type_id)))
                        tail+=span
                    require(tail==bounds,"Malformed nested Code table")
                p += length
            definitions[(name, desc)] = flags, code
        return definitions, p

    def need_method(self, name, desc):
        key = (name, desc)
        require(key in self.methods, f"Missing method {self.name}.{name}{desc}")
        return self.methods[key][1]

    def need_call(self, name: str, desc: str, call: Member):
        # Walk opcodes; byte sequences inside constants, jumps and switch tables do not count.
        body = self.need_method(name, desc)
        require(body is not None, f"Missing body for {self.name}.{name}")
        found = [op for op, index in calls(body) if self.references.get(index) == call]
        require(len(found) == 1, f"Expected one {call.name} invocation inside {self.name}.{name}, found {len(found)}")

    def remap(self, replacements: Mapping[str, str]):
        out = bytearray()
        start, changes = 0, 0
        for pos, old in self.spans:
            new = old
            for before, after in replacements.items():
                new = new.replace(before.encode("ascii"), after.encode("ascii"))
            if new != old:
                require(len(new) <= 65535, "UTF-8 entry too long")
                out += self.data[start:pos] + pack(">H", len(new)) + new
                start = pos + 2 + len(old)
                changes += 1
        require(changes > 0, f"No expected symbols in {self.name}")
        out += self.data[start:]
        result = ClassFile(bytes(out))
        require(self.name == result.name and self.data[self.tail:] == result.data[result.tail:],
                f"Code or class identity changed: {self.name}")
        return result, changes


def calls(code: bytes):
    """Yield invocation opcodes and CP indices, correctly skipping switches and wide."""
    for p,op in instructions(code):
        if op in (182, 183, 184, 185):
            yield op, unpack_from(">H", code, p+1)[0]


def instructions(code: bytes):
    """JVM instruction offsets and opcodes. Never match bytes inside operands or switch tables."""
    p = 0
    while p < len(code):
        op = code[p]
        yield p,op
        if op in (170, 171):
            q = (p + 4) & ~3
            if op == 170:
                low, high = unpack_from(">ii", code, q+4)
                require(high >= low, "Malformed tableswitch")
                p = q + 12 + 4 * (high - low + 1)
            else:
                n = unpack_from(">i", code, q+4)[0]
                require(n >= 0, "Malformed lookupswitch")
                p = q + 8 + n * 8
        elif op == 196:
            p += 6 if code[p+1] == 132 else 4
        elif op in (185, 186, 200, 201):
            p += 5
        elif op == 197:
            p += 4
        elif op in (17, 19, 20, 132, 187, 189, 192, 193, 198, 199) or 153 <= op <= 168 or 178 <= op <= 184:
            p += 3
        elif op in (16, 18, 169, 188) or 21 <= op <= 25 or 54 <= op <= 58:
            p += 2
        else:
            require(op <= 201, "Unsupported opcode")
            p += 1
    require(p == len(code), "Truncated instruction")


def check_links(source: ClassFile, resolver, prefixes, must_be_public=True):
    """Check directly referenced ABI, including method/field kind and access.
    Strict equality is intentional: an inherited but undeclared member is unreviewed.
    """
    used = set()
    for _, value in source.spans:
        for match in re.finditer(rb"(?:^|L)([\w$/]+)(?=[;<]|$)", value):
            owner = match.group(1).decode("ascii")
            if owner.startswith(prefixes):
                resolver(owner)
    invocation_kinds = {}
    for _, body in source.methods.values():
        if body is None:
            continue
        for opcode, ref in calls(body):
            invocation_kinds.setdefault(ref, set()).add(opcode)
    for index, ref in source.references.items():
        if not ref.owner.startswith(prefixes):
            continue
        cls = resolver(ref.owner)
        decl = cls.fields if ref.kind == 9 else cls.methods
        key = (ref.name, ref.descriptor)
        why = f"{ref.owner}.{ref.name}{ref.descriptor} in {source.name}"
        require(key in decl, "Missing renderer/bridge symbol: " + why)
        flags = decl[key][0]
        if must_be_public:
            require(flags & 1 and cls.flags & 1, "Non-public symbol: " + why)
        if ref.kind != 9:
            require((ref.kind == 11) == bool(cls.flags & 0x200), "Interface mismatch: " + why)
            for opcode in invocation_kinds.get(index, set()):
                require(bool(flags & 8) == (opcode == 184), "Static call mismatch: " + why)
        used.add(ref)
    return used
