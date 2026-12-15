# Changelog

All notable changes to maclib370. Versions follow semantic versioning: a
different source level or any changed member is a minor release, a change
to the tooling alone is a patch.

## [Unreleased]

### Added
- **CMS macro libraries (#10).** `cms/cmslib/` (102 members), `cms/dmsgpi/`
  (102 of the library's 104; `EPLIST` and `USERSAVE` are not taken, their terms
  being undetermined) and `cms/osmacro/` (111) of the VM/370 Community Edition, CMS V1 R1.2
  (image `rosspatterson/vm370:1.6.12`), one `NAME.macro` file per member, with
  `cms/MANIFEST.tsv` (a SHA-256 per member), `cms/VERSION` (1.0.0) and
  `cms/README.md` (image and digest, `q cmslevel`, date stamp and checksum of
  each MACLIB file, and the origin and terms of all 14 libraries of the image:
  the three above are taken, the libraries the Community Edition added
  are not, their terms being undetermined). `tools/extract_cms.py` writes them
  from the guest's MACLIB files and stops on any other input.
- **`cms/SEARCH`**, the order of a `GLOBAL MACLIB` (`cmslib`, `dmsgpi`,
  `osmacro`). `tools/package.py` flattens the libraries into `cms/macros` by
  it: the first library that has a name supplies it, the same-named members
  of later ones are not installed (213 members installed; all 102 `dmsgpi`
  members shadowed, 99 of them identical to `cmslib`'s). Systems without
  `SEARCH` (MVS) still fail the build on a shared name. `tools/checkpkg.sh`
  checks the member count by it and that every library is listed.
- `tools/smoke.sh` assembles `test/cms/hello.assemble` (`SAVE`, `WRTERM`,
  `RETURN`) against `cms/macros` and compares the object with the TEXT deck
  the guest's ASSEMBLE wrote (`test/cms/hello.text`): identical but for the
  assembler identification, version and assembly date in columns 33-52 of the
  END card.

### Changed
- **Layout per system (#9).** `maclib/` and `amodgen/` moved to
  `mvs/maclib/` and `mvs/amodgen/`, `MANIFEST.tsv` to `mvs/MANIFEST.tsv`; the
  MVS source level has its own `mvs/VERSION` (1.0.0) and `mvs/README.md`
  (source, form, reproduction). The members are unchanged: every file is
  byte-identical to 1.0.0. `cms/<maclib>/` is where CMS MACLIBs will go (#10).
- **Install path.** The packages install each system into a directory of its
  own: `<sysroot>/maclib370/mvs/macros` instead of
  `<sysroot>/maclib370/macros`, and `<sysroot>/maclib370/cms/macros` for CMS,
  so the two systems never share a directory. The tarball, `.deb`, `.rpm`
  and the Homebrew formula follow; `maclib370-<v>-metadata.json` is schema 2
  and lists version, member counts and manifest sum per system.
- **Transition copy.** The MVS set is also installed at the old path,
  `<sysroot>/maclib370/macros`, member for member identical to
  `mvs/macros/`, so that cc370 1.x and the mbt workflows, which resolve the
  latest release and expect `macros/`, keep working. MVS only, never from
  `cms/`; removed in 3.0.0. `package.py` makes it at packaging time and
  records it as `"transition"` in the metadata; `checkpkg.sh` compares it with
  `mvs/macros/`.
- `tools/extract.py --verify` checks every system's manifest;
  `tools/package.py` and `tools/checkpkg.sh` work per system.
- `tools/smoke.sh` takes the `mvs/macros` directory; its no-`-I` slot is
  `maclib370/mvs/macros`; an `as370` that only knows the 1.x slot must
  assemble through the transition copy at `maclib370/macros`, or the run
  fails (`MACLIB370_SMOKE_SLOT=1` requires the 2.0 slot itself). It takes the
  copy as an optional third argument.
- `tools/smoke.sh` assembles the smoke test with no `-I`, through the
  directory an `as370` from cc370 1.6.0 on searches by itself
  (`<exedir>/../maclib370/macros`), in a throwaway copy of the toolchain
  tree; a copy without maclib370 is the control, and the `-I` case stays and
  must give the same object (#6).

## [1.0.0] - 2026-10-11

### Added
- `SYS1.MACLIB` (747 members) and `SYS1.AMODGEN` (288 members) of MVS 3.8j at
  the level of TK5 Update 5, one `NAME.macro` file per member, with
  `MANIFEST.tsv` and `tools/extract.py --verify` to check every member against
  the SHA-256 of its EBCDIC bytes.
- Packages: `maclib370-<v>.tar.gz` (no top directory; unpack it into
  `<sysroot>/maclib370`), `maclib370_<v>_all.deb` and
  `maclib370-<v>.noarch.rpm` (under `/usr/lib/cc370/cc370/maclib370`), a
  metadata file and `SHA256SUMS`, plus a Homebrew formula in
  `mvslovers/homebrew-tap`. Installed there, both libraries sit in one
  directory, `macros/`, where `as370` looks for them.
