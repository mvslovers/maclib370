# TODO

- CMS MACLIBs under `cms/<maclib>/` with their own `cms/VERSION` and
  `cms/MANIFEST.tsv` (#10); `tools/package.py` and `tools/checkpkg.sh`
  already pick `cms/` up.
- 3.0.0: drop the transition copy `macros/` (`package.py` `transition()`,
  `checkpkg.sh` transition checks, `smoke.sh` transition-copy branch, the
  README Compatibility section) and the `macros/GETMAIN.macro` Homebrew test.
- Once the latest cc370 release's `as370` searches `maclib370/mvs/macros`
  (cc370#974), set `MACLIB370_SMOKE_SLOT=1` in `build.yml`.
- Done since 1.0.0: the smoke assembly without `-I` through as370's maclib370
  slot (#6, cc370 1.6.0); cc370 1.6.0 and libc370 2.7.0 depend on the package,
  and libc370 2.8.0 builds against it (mbt#234).
