#!/usr/bin/env python3
"""Extract maclib370's CMS libraries from MACLIB files of a VM/370 CE guest.

    python3 tools/extract_cms.py --maclibs DIR      # DIR/CMSLIB.maclib, ...
    python3 tools/extract_cms.py --punch DIR        # DIR/cmslib.ebc, ...

A CMS MACLIB is a file of 80-byte records: a header record (DMSLIB or MACLIB,
the record number of the directory, its length in bytes), the members one
after another, each closed by a delimiter record X'61FFFF61' + blanks, and the
directory, 12 bytes per member (name, 2-byte number of the member's first
record, 2 bytes CMS does not use and that hold stale data in some entries,
so they are not checked), six to a record.  A member
may be followed by X'00' padding records; they belong to no member.

--maclibs reads the files as CMS holds them.  --punch reads what the guest's
virtual punch wrote with PUNCH <fn> MACLIB * (NOHEADER, captured as EBCDIC
(Hercules devinit ... ebcdic): five spool-header records in front and one
blank record behind, removed here after the first of them is checked to name
the file.  The SHA-256 of each library file is pinned below; the run stops
without writing anything on any other input, and on anything it cannot place:
a record that is no member, delimiter, padding, header or directory, a
directory that disagrees with the delimiters, a name twice.

Every member is written as cms/<lib>/NAME.macro in the form extract.py uses
for MVS: cp037, 80 columns, one record per line, LF, UTF-8.  The result is
cms/<lib>/, cms/MANIFEST.tsv; cms/VERSION, cms/SEARCH and cms/README.md are
written by hand.  Members in NOT_TAKEN are left out.  --verify (tools/extract.py)
checks the tree afterwards.
"""
import argparse, hashlib, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CMS = os.path.join(ROOT, "cms")
DELIM = bytes.fromhex("61ffff61") + b"\x40" * 76

IMAGE = "rosspatterson/vm370:1.6.12"
DIGEST = "sha256:4806c35af52214432b08e5dfa0d0434065e4301814202a978196dc8446d59439"
CMSLEVEL = "VM/370 CMS Community Edition Version 1 Release 1.2"

# The input, pinned: the libraries as LISTFILE showed them on the guest
# (disk S2, label CMSDSK; date stamp mm/dd/yy hh:mm, CMS's own format).
LIBS = (
    # (name, records, date stamp, sha256 of the MACLIB file)
    ("CMSLIB", 5907, "03/11/18 19:40",
     "b457698e5589ccc5fc281da412887edf9a8ab698a86e32b3528e63335751bd8d"),
    ("DMSGPI", 5956, "02/07/21 10:13",
     "f3112c5eda2d3ac102b69c0253c319bccd6cf0d20d4161c458ce791bc90160d5"),
    ("OSMACRO", 13227, "06/06/09 16:37",
     "7076c3f9abf28d5e88fa844f623b19936c6ffe14d2de2418fcfedbf5eb15580b"),
)

# Members of the pinned libraries that are not written: of probable Community
# Edition origin, terms not established (cms/README.md, "Selection rule").
NOT_TAKEN = {"DMSGPI": ("EPLIST", "USERSAVE")}


def die(msg):
    sys.exit("extract_cms: " + msg)


def unpunch(data, name):
    recs = [data[i:i + 80] for i in range(0, len(data), 80)]
    if len(data) % 80 or len(recs) < 7:
        die(f"{name}: not a punch capture of 80-byte records")
    card = recs[4].decode("cp037")
    if not re.match(rf"USERID \S+\s+CLASS \S NAME {name}\s+MACLIB\s", card):
        die(f"{name}: record 5 is not the spool USERID card: {card.strip()!r}")
    if recs[-1].strip(b"\x40") != b"":
        die(f"{name}: the capture does not end in a blank record")
    return b"".join(recs[5:-1])


def parse(name, data):
    """{member: records} of one library, or die."""
    if len(data) % 80:
        die(f"{name}: {len(data)} bytes, not whole 80-byte records")
    recs = [data[i:i + 80] for i in range(0, len(data), 80)]
    h = recs[0]
    if h[:6].decode("cp037") not in ("DMSLIB", "MACLIB"):
        die(f"{name}: no DMSLIB/MACLIB header")
    dstart = int.from_bytes(h[6:8], "big")
    dlen = int.from_bytes(h[8:12], "big")
    n = dlen // 12
    if dlen % 12 or dstart + (n + 5) // 6 - 1 != len(recs):
        die(f"{name}: the directory ({n} entries at record {dstart}) does not end the file")
    entries = []
    for i in range(n):
        e = recs[dstart - 1 + i // 6][(i % 6) * 12:(i % 6) * 12 + 12]
        nm = e[:8].decode("cp037").rstrip()
        if not re.fullmatch(r"[A-Z0-9@#$_]{1,8}", nm):
            die(f"{name}: odd member name {nm!r}")
        entries.append((nm, int.from_bytes(e[8:10], "big")))
    if len({nm for nm, _ in entries}) != n:
        die(f"{name}: a member name twice")

    out, covered = {}, {0}
    for nm, first in sorted(entries, key=lambda e: e[1]):
        j = first - 1
        k = j
        while k < dstart - 1 and recs[k] != DELIM:
            k += 1
        if k >= dstart - 1 or k == j:
            die(f"{name}: {nm}: no delimiter after record {first}, or no records")
        out[nm] = b"".join(recs[j:k])
        covered.update(range(j, k + 1))
    for r in range(1, dstart - 1):
        if r not in covered:
            if recs[r] != b"\0" * 80:
                die(f"{name}: record {r + 1} belongs to no member and is not padding")
            covered.add(r)
    covered.update(range(dstart - 1, len(recs)))
    if len(covered) != len(recs):
        die(f"{name}: records not accounted for")
    return out


def render(data):
    t = data.decode("cp037")
    return "".join(t[i:i + 80] + "\n" for i in range(0, len(t), 80)).encode("utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--maclibs", help="DIR with NAME.maclib, raw 80-byte records")
    g.add_argument("--punch", help="DIR with name.ebc, punch captures")
    a = ap.parse_args()

    libs = {}
    for name, nrec, stamp, want in LIBS:
        if a.maclibs:
            data = open(os.path.join(os.path.expanduser(a.maclibs), name + ".maclib"), "rb").read()
        else:
            data = unpunch(open(os.path.join(os.path.expanduser(a.punch),
                                             name.lower() + ".ebc"), "rb").read(), name)
        got = hashlib.sha256(data).hexdigest()
        if got != want or len(data) != nrec * 80:
            die(f"{name}: sha256 {got}, {len(data) // 80} records; expected {want}, "
                f"{nrec} -- not the pinned input")
        libs[name] = parse(name, data)
        for m in NOT_TAKEN.get(name, ()):
            if m not in libs[name]:
                die(f"{name}: {m} is not in the library")
            del libs[name][m]

    for name in libs:
        out = os.path.join(CMS, name.lower())
        if os.path.isdir(out):
            shutil.rmtree(out)
        os.makedirs(out)
    rows = []
    for name, members in libs.items():
        for m, data in sorted(members.items()):
            r = render(data)
            open(os.path.join(CMS, name.lower(), m + ".macro"), "wb").write(r)
            rows.append(f"{name.lower()}\t{m}\t{len(data) // 80}\t{hashlib.sha256(data).hexdigest()}"
                        f"\t{hashlib.sha256(r).hexdigest()}\n")
    with open(os.path.join(CMS, "MANIFEST.tsv"), "w") as f:
        f.write("# maclib370 cms -- written by tools/extract_cms.py, do not edit\n")
        f.write(f"# image {IMAGE} {DIGEST}\n")
        f.write(f"# q cmslevel: {CMSLEVEL}\n")
        for name, ms in NOT_TAKEN.items():
            f.write(f"# not taken from {name.lower()}: {' '.join(ms)}\n")
        for name, nrec, stamp, want in LIBS:
            f.write(f"# {name.lower()}: {name} MACLIB S2 (CMSDSK), {nrec} records, "
                    f"stamp {stamp}, file sha256 {want}\n")
        f.write("library\tmember\trecords\tsha256_ebcdic\tsha256_macro\n")
        f.writelines(rows)
    for name in libs:
        print(f"extract_cms: {name}: {len(libs[name])} members")
    return subprocess.call([sys.executable, os.path.join(ROOT, "tools", "extract.py"), "--verify"])


if __name__ == "__main__":
    sys.exit(main())
