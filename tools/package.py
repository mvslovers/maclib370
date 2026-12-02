#!/usr/bin/env python3
"""package -- maclib370's release artifacts, one per channel (#3, #9).

The macros are the same whatever the host, so there is one artifact per
channel, not one per host:

    maclib370-<v>.tar.gz             <system>/ README.md LICENSE for every
                                     system, and macros/ (see below), no top
                                     directory: unpack it INTO
                                     <sysroot>/maclib370
    maclib370_<v>_all.deb            /usr/lib/cc370/cc370/maclib370/...
    maclib370-<v>.noarch.rpm         the same tree
    maclib370-<v>-metadata.json      version, commit, per system: version and
                                     member counts
    SHA256SUMS                       over all of the above

A system is a top-level directory (mvs/, cms/) with a VERSION, a MANIFEST.tsv
and one directory per library of .macro files.  Each system lands in its own
<system>/macros, its libraries flattened into one directory, which is how
as370 finds them; the systems never share a directory.

A system whose libraries share member names (CMS: CMSLIB and DMSGPI) has a
SEARCH file, the libraries in the order of a GLOBAL MACLIB: the first library
with a member of that name supplies it, the others' members of that name stay
in their library directory and are not installed.  Every library directory
must be in SEARCH and every name in SEARCH must be a library.  A system
without SEARCH (MVS) must have no shared names at all.

2.0.0 also carries macros/, a transition copy of the MVS set only, made here
from the staged mvs/macros (the repository holds no second copy): the cc370 1.x
installers and mbt workflows look for <sysroot>/maclib370/macros in the latest
release.  It never takes anything from cms/, and it goes in 3.0.0.  Flattening stops on a
name two libraries of one system share, compared without case: a Homebrew
install lands on a case-insensitive file system.

Usage:  python3 tools/package.py build --version V [--out dist] [--no-nfpm]

.deb/.rpm need nfpm on PATH (CI installs a pinned release); --no-nfpm writes
the tarball, the metadata and the nfpm configs only.
"""
import argparse, gzip, hashlib, json, os, shutil, subprocess, sys, tarfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYSTEMS = ("mvs", "cms")
FILES = ("README.md", "LICENSE")
TRANSITION = "macros"
TRANSITION_FROM = "mvs"
SYSROOT = "/usr/lib/cc370/cc370/maclib370"
LICENSE = "MIT (tooling); IBM material, see README"


def gitrev():
    try:
        return subprocess.check_output(["git", "-C", ROOT, "rev-parse", "HEAD"],
                                       text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def systems():
    """The systems present in the repository: those with a library."""
    out = []
    for sysname in SYSTEMS:
        base = os.path.join(ROOT, sysname)
        if os.path.isdir(base) and libs(sysname):
            out.append(sysname)
    return out


def libs(sysname):
    """The library directories of one system: subdirectories with members."""
    base = os.path.join(ROOT, sysname)
    return sorted(d for d in os.listdir(base)
                  if os.path.isdir(os.path.join(base, d))
                  and any(f.endswith(".macro")
                          for f in os.listdir(os.path.join(base, d))))


def version_of(sysname):
    with open(os.path.join(ROOT, sysname, "VERSION")) as f:
        return f.read().strip()


def search_order(sysname):
    """The libraries of a system in search order from its SEARCH file, or
    None when it has none."""
    path = os.path.join(ROOT, sysname, "SEARCH")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return [l.strip() for l in f if l.strip() and not l.lstrip().startswith("#")]


def stage_system(dst, sysname):
    """Copy one system's members into dst/<sysname>/macros and its VERSION,
    MANIFEST.tsv, SEARCH and README.md beside them.  Returns
    ({library: installed members}, {library: shadowed members}), or None on
    a collision (no SEARCH file) or a SEARCH file that does not match the
    library directories."""
    seen, count, shadowed = {}, {}, {}
    src = os.path.join(ROOT, sysname)
    mac = os.path.join(dst, sysname, "macros")
    os.makedirs(mac)
    order = search_order(sysname)
    present = libs(sysname)
    if order is not None and sorted(order) != present:
        print(f"[package] {sysname}/SEARCH lists {sorted(order)}, the libraries are {present}")
        return None
    for lib in order if order is not None else present:
        names = sorted(f for f in os.listdir(os.path.join(src, lib))
                       if f.endswith(".macro"))
        count[lib], shadowed[lib] = 0, 0
        for f in names:
            key = f.lower()
            if key in seen:
                if order is None:
                    print(f"[package] {sysname}/{lib}/{f} collides with {seen[key]}")
                    return None
                shadowed[lib] += 1
                continue
            seen[key] = f"{sysname}/{lib}/{f}"
            shutil.copy(os.path.join(src, lib, f), os.path.join(mac, f))
            count[lib] += 1
    for f in ("VERSION", "MANIFEST.tsv", "SEARCH", "README.md"):
        if os.path.exists(os.path.join(src, f)):
            shutil.copy(os.path.join(src, f), os.path.join(dst, sysname, f))
        elif f not in ("README.md", "SEARCH"):
            print(f"[package] {sysname}/{f} is missing")
            return None
    return count, shadowed


def transition(names):
    """The top-level directories of the stage that are no system: the
    transition copy of the MVS set, when there is an MVS set."""
    return [TRANSITION] if TRANSITION_FROM in names else []


def stage(dst, names):
    """Stage every system, the transition copy and the top-level files.
    Returns ({system: {library: installed}}, {system: {library: shadowed}}),
    or None when a system does not stage."""
    counts, shadowed = {}, {}
    for sysname in names:
        got = stage_system(dst, sysname)
        if got is None:
            return None
        counts[sysname], shadowed[sysname] = got
    if transition(names):
        shutil.copytree(os.path.join(dst, TRANSITION_FROM, "macros"),
                        os.path.join(dst, TRANSITION))
    for f in FILES:
        shutil.copy(os.path.join(ROOT, f), os.path.join(dst, f))
    return counts, shadowed


def entries(stage_dir, names):
    """Every path under the stage, sorted, directories before their files."""
    out = []
    for top in list(names) + transition(names) + list(FILES):
        base = os.path.join(stage_dir, top)
        out.append(base)
        for d, dirs, files in os.walk(base):
            dirs.sort()
            out += [os.path.join(d, x) for x in dirs]
            out += [os.path.join(d, x) for x in sorted(files)]
    return out


def tarball(stage_dir, path, names):
    """Reproducible: sorted, fixed owner, mtime and mode, no top directory."""
    def norm(ti):
        ti.uid = ti.gid = 0
        ti.uname = ti.gname = "root"
        ti.mtime = 0
        ti.mode = 0o755 if ti.isdir() else 0o644
        return ti
    # gzip writes a timestamp into its header: fix it too
    with open(path, "wb") as raw, \
            gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz, \
            tarfile.open(fileobj=gz, mode="w", format=tarfile.PAX_FORMAT) as t:
        for e in entries(stage_dir, names):
            t.add(e, arcname=os.path.relpath(e, stage_dir), recursive=False,
                  filter=norm)


def nfpm_yaml(stage_dir, version, names):
    lines = [
        "# rendered by tools/package.py - do not edit",
        "name: maclib370",
        "arch: all",
        "platform: linux",
        f"version: {version}",
        "version_schema: none",
        "maintainer: mvslovers <https://github.com/mvslovers>",
        "description: |",
        "  The system macro libraries of the systems cc370 targets (MVS 3.8j,",
        "  VM/370 CMS) as files for the cc370 toolchain, each system in a",
        "  directory of its own: as370 finds them with no -I.  A copy of the",
        "  MVS set stays at maclib370/macros for one release.",
        "homepage: https://github.com/mvslovers/maclib370",
        f"license: {LICENSE}",
        "section: devel",
        "contents:",
    ]
    for top in list(names) + transition(names):
        lines += [f"  - src: {stage_dir}/{top}/",
                  f"    dst: {SYSROOT}/{top}",
                  "    type: tree"]
    for f in FILES:
        lines += [f"  - src: {stage_dir}/{f}",
                  f"    dst: {SYSROOT}/{f}"]
    lines += ["rpm:", "  packager: mvslovers"]
    return "\n".join(lines) + "\n"


def cmd_build(a):
    out = os.path.abspath(a.out)
    st = os.path.join(out, "stage")
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(st)
    names = systems()
    if not names:
        print("[package] no system with a library under " + ROOT)
        return 1
    staged = stage(st, names)
    if staged is None:
        return 1
    counts, shadowed = staged
    total = 0
    for sysname, count in counts.items():
        n = sum(count.values())
        total += n
        print(f"[package] {sysname} {version_of(sysname)}: {n} members "
              + ", ".join(f"{k} {v}" for k, v in count.items())
              + f" -> {sysname}/macros/"
              + (f" (shadowed, not installed: "
                 + ", ".join(f"{k} {v}" for k, v in shadowed[sysname].items() if v) + ")"
                 if any(shadowed[sysname].values()) else ""))

    v = a.version
    tgz = os.path.join(out, f"maclib370-{v}.tar.gz")
    tarball(st, tgz, names)
    if transition(names):
        print(f"[package] {TRANSITION}/: transition copy of {TRANSITION_FROM}/macros "
              f"({sum(counts[TRANSITION_FROM].values())} members)")

    meta = {
        "schema": 2,
        "name": "maclib370",
        "version": v,
        "commit": gitrev(),
        "members": total,
        "transition": {TRANSITION: TRANSITION_FROM} if transition(names) else {},
        "systems": {
            sysname: {
                "version": version_of(sysname),
                "members": dict(count, total=sum(count.values())),
                **({"search": search_order(sysname),
                    "shadowed": shadowed[sysname]} if search_order(sysname) else {}),
                "manifest_sha256": sha256(os.path.join(ROOT, sysname, "MANIFEST.tsv")),
            } for sysname, count in counts.items()
        },
    }
    mj = os.path.join(out, f"maclib370-{v}-metadata.json")
    with open(mj, "w") as f:
        json.dump(meta, f, indent=2)
        f.write("\n")

    files = [tgz, mj]
    for packager, target in (("deb", f"maclib370_{v}_all.deb"),
                             ("rpm", f"maclib370-{v}.noarch.rpm")):
        cfg = os.path.join(out, f"nfpm-{packager}.yaml")
        with open(cfg, "w") as f:
            f.write(nfpm_yaml(st, v, names))
        if a.no_nfpm:
            continue
        path = os.path.join(out, target)
        subprocess.check_call(["nfpm", "package", "--config", cfg,
                               "--packager", packager, "--target", path])
        files.append(path)

    with open(os.path.join(out, "SHA256SUMS"), "w") as f:
        for p in files:
            f.write(f"{sha256(p)}  {os.path.basename(p)}\n")
    for p in files + [os.path.join(out, "SHA256SUMS")]:
        print(f"[package] {os.path.relpath(p, ROOT)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--version", required=True)
    b.add_argument("--out", default=os.path.join(ROOT, "dist"))
    b.add_argument("--no-nfpm", action="store_true")
    a = ap.parse_args()
    return cmd_build(a)


if __name__ == "__main__":
    sys.exit(main())
