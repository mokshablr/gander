"""The damage both fuzzers do to a file: this folder's fuzz.py, and scripts/zip-fuzz/fuzz.py."""

import random
import struct

BIG = [0xFFFF, 0x7FFF, 0x8000, 0xFFFFFFFF, 0x7FFFFFFF, 0x80000000, 0x10000000, 0x0FFFFFFF]


def mutate(data: bytes, rng: random.Random) -> tuple[bytes, str]:
    """
    The file damaged in one way, and that way's name. A seed makes the same cases again only
    while the calls to [rng] stay in this order.
    """
    out = bytearray(data)
    n = len(out)
    kind = rng.choice(["flip", "flip", "zero", "cut", "inflate", "inflate", "inflate", "shuffle"])
    if n < 16:
        return bytes(out), "tiny"
    if kind == "flip":
        for _ in range(rng.randint(1, max(1, n // 200))):
            out[rng.randrange(n)] ^= 1 << rng.randrange(8)
    elif kind == "zero":
        at = rng.randrange(n)
        length = rng.randint(1, min(512, n - at))
        out[at:at + length] = bytes(length)
    elif kind == "cut":
        out = out[:rng.randrange(1, n)]
    elif kind == "inflate":
        for _ in range(rng.randint(1, 4)):
            at = rng.randrange(n - 4)
            width = rng.choice([1, 2, 4])
            value = rng.choice(BIG) & ((1 << (8 * width)) - 1)
            out[at:at + width] = struct.pack("<I", value)[:width]
    elif kind == "shuffle":
        a, b = sorted(rng.sample(range(n), 2))
        length = rng.randint(1, min(256, n - b))
        out[a:a + length], out[b:b + length] = out[b:b + length], out[a:a + length]
    return bytes(out), kind
