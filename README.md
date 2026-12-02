# maclib370

The system macro libraries of the operating systems cc370 targets, as files
for the cc370 toolchain, so that `as370` assembles against the same macros the
system itself would give its assembler.

| system | directory | libraries | version | details |
|---|---|---|---|---|
| MVS 3.8j (TK5) | `mvs/` | `maclib/` (`SYS1.MACLIB`, 747 members), `amodgen/` (`SYS1.AMODGEN`, 288 members) | `mvs/VERSION` | [`mvs/README.md`](mvs/README.md) |
| VM/370 CMS (Community Edition 1.2) | `cms/` | `cmslib/` (102 members), `dmsgpi/` (102, none installed), `osmacro/` (111), installed 213 by the order in `cms/SEARCH` | `cms/VERSION` | [`cms/README.md`](cms/README.md) |

Each system has its own source, version and provenance record (`VERSION`,
`MANIFEST.tsv` and `README.md` in its directory), so a new CMS level does not
make a new MVS level and the other way round. The version of the *package*
(`VERSION` at the top, the release tag) moves when the layout, the tooling or
any system's content changes.

## Installed

Each system installs into a directory of its own, `<sysroot>/maclib370/<system>/macros`:

```
<sysroot>/maclib370/
    mvs/macros/        SYS1.MACLIB + SYS1.AMODGEN members, flat
    mvs/MANIFEST.tsv   mvs/VERSION   mvs/README.md
    macros/            transition copy of mvs/macros/ (2.x only, see below)
    cms/macros/        every CMS MACLIB's members, flat (by cms/SEARCH)
    cms/MANIFEST.tsv   cms/VERSION   cms/SEARCH   cms/README.md
    README.md   LICENSE
```

The two systems never share a directory: CMS ships its own versions of the OS
macros, and a CMS assembly must not see MVS's. Within one system the libraries
are flattened into one `macros/` directory; the build fails on a member name
two libraries of one system share (compared without case, because a Homebrew
install can land on a case-insensitive file system) -- unless the system has
a `SEARCH` file, as `cms/` has: CMS resolves a macro through the libraries of
`GLOBAL MACLIB` in order, so there the first library in `SEARCH` supplies a
name and the same-named members of the later ones are not installed (the
build lists them; `cms/README.md` says which and why).

The consumers of the old path `<sysroot>/maclib370/macros` -- `as370` (cc370),
libc370 (`sdk/maclib370.json`, `include/sys/_cc370.h`, `sdk/pairtest.sh`) and
the mbt workflows -- move to `maclib370/mvs/macros` in the same release train.

### Compatibility

2.0.0 installs the MVS set twice: `mvs/macros/` is the canonical location and
`macros/` is a transition copy of it, member for member identical. The copy is
MVS only and never takes anything from `cms/`; it is removed in 3.0.0.

The reason is the consumers that resolve maclib370's *latest* release and
expect `macros/` in it: the installer and the `.deb`/`.rpm` of cc370 1.x
(whose dependency on maclib370 has no upper bound) and the mbt workflows. Without
the copy they would all stop working the day 2.0.0 is released. The copy is made by
`tools/package.py` when it stages the package, so the repository holds one set,
not two; `tools/checkpkg.sh` compares the two directories member for member and
`tools/smoke.sh` assembles through the copy with an `as370` that only knows the
1.x layout. The metadata file lists it as `"transition": {"macros": "mvs"}`.

## Packages

`tools/package.py build --version V` writes, once for all hosts:

- `maclib370-<v>.tar.gz` -- no top directory; unpack it into
  `<sysroot>/maclib370`
- `maclib370_<v>_all.deb`, `maclib370-<v>.noarch.rpm` -- the same tree under
  `/usr/lib/cc370/cc370/maclib370`
- `maclib370-<v>-metadata.json` (per system: version, member counts), and
  `SHA256SUMS`

plus the Homebrew formula in `mvslovers/homebrew-tap`.

`tools/extract.py --verify` checks every system's members against its
`MANIFEST.tsv`; `tools/extract_cms.py` writes the CMS libraries from MACLIB
files of a VM/370 CE guest; `tools/smoke.sh` assembles a sample against an
installed or staged `<system>/macros` (and the CMS sample, `test/cms/`,
against `cms/macros`).

## Origin and licenses

- `mvs/maclib/`, `mvs/amodgen/` and the other systems' libraries: IBM's
  macros, as distributed with the system named in that system's README.
  For `cms/`, the three libraries taken are of VM/370 Release 6 origin, which
  the Community Edition's own documents call the last unlicensed version and a
  public domain system; no explicit licence for the libraries was found. The
  libraries the Community Edition added (`CMSHRC`, `DMKHRC`, `DMSLCL`,
  `XMACRO`, `XMSOURCE`) are not taken, their terms being undetermined:
  `cms/README.md` has the table of all 14 libraries of the image.
  This repository records where they came from; it makes no statement about
  them beyond that, and `LICENSE` does not cover them.
  [`THIRD-PARTY.md`](THIRD-PARTY.md) lists it with the origin and terms.
- Everything else (`tools/`, the `MANIFEST.tsv` and `VERSION` files, the
  READMEs): MIT, see `LICENSE`.
