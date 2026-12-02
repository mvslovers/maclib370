# maclib370

The system macro libraries of the operating systems cc370 targets, as files
for the cc370 toolchain, so that `as370` assembles against the same macros the
system itself would give its assembler.

| system | directory | libraries | version | details |
|---|---|---|---|---|
| MVS 3.8j (TK5) | `mvs/` | `maclib/` (`SYS1.MACLIB`, 747 members), `amodgen/` (`SYS1.AMODGEN`, 288 members) | `mvs/VERSION` | [`mvs/README.md`](mvs/README.md) |
| VM/370 CMS | `cms/` | one directory per CMS MACLIB (not yet populated, #10) | `cms/VERSION` | `cms/README.md` (with #10) |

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
    cms/macros/        every CMS MACLIB's members, flat
    cms/MANIFEST.tsv   cms/VERSION   cms/README.md
    README.md   LICENSE
```

The two systems never share a directory: CMS ships its own versions of the OS
macros, and a CMS assembly must not see MVS's. Within one system the libraries
are flattened into one `macros/` directory; the build fails on a member name
two libraries of one system share (compared without case, because a Homebrew
install can land on a case-insensitive file system).

The consumers of the old path `<sysroot>/maclib370/macros` -- `as370` (cc370),
libc370 (`sdk/maclib370.json`, `include/sys/_cc370.h`, `sdk/pairtest.sh`) and
the mbt workflows -- move to `maclib370/mvs/macros` in the same release train.

### Compatibility

**Open decision, for the maintainer.** As written, maclib370 2.0.0 installs
**no** compatibility copy at the old `maclib370/macros` path: the path
changes, which is why this is a major version, and a second copy of the MVS
macros would be a directory CMS work could find by accident. A transition
copy for MVS only (one release, removed in the next) is a small addition to
`tools/package.py` if it is wanted; this section records whichever way it goes.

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
`MANIFEST.tsv`; `tools/smoke.sh` assembles a sample against an installed or
staged `<system>/macros`.

## Origin and licenses

- `mvs/maclib/`, `mvs/amodgen/` and the other systems' libraries: IBM's
  macros, as distributed with the system named in that system's README.
  This repository records where they came from; it makes no statement about
  them beyond that, and `LICENSE` does not cover them.
- Everything else (`tools/`, the `MANIFEST.tsv` and `VERSION` files, the
  READMEs): MIT, see `LICENSE`.
