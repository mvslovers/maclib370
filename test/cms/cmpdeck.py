#!/usr/bin/env python3
"""cmpdeck.py GUEST.text OBJ - compare an as370 object with the TEXT deck of the
guest's ASSEMBLE: every card byte for byte, except columns 33-47 of the END
card, where each assembler writes its own identification (product, version,
date).  RC 0 when they match, 1 otherwise, with the first difference named."""
import sys

a, b = (open(p, "rb").read() for p in sys.argv[1:3])
if len(a) != len(b) or len(a) % 80:
    sys.exit(f"cmpdeck: {len(a)} bytes against {len(b)}, cards are 80")
for i in range(0, len(a), 80):
    x, y = a[i:i + 80], b[i:i + 80]
    if x[1:4] == b"\xc5\xd5\xc4":      # END
        x, y = x[:32] + x[47:], y[:32] + y[47:]
    if x != y:
        sys.exit(f"cmpdeck: card {i // 80 + 1} differs")
