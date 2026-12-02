# TODO

- Once a cc370 release's `as370` has `-mcms`, set `MACLIB370_SMOKE_CMS=1` in
  `build.yml` so that `tools/smoke.sh` requires the `-mcms` slot instead of
  skipping it.
- CMS libraries not taken (`cms/README.md`): the Community Edition's own
  (`CMSHRC`, `DMKHRC`, `DMSLCL`, `XMACRO`, `XMSOURCE`) and `EPLIST`/`USERSAVE`
  of `DMSGPI` wait for their terms; the other R6 libraries wait for a consumer.
- 3.0.0: drop the transition copy `macros/` (`package.py` `transition()`,
  `checkpkg.sh` transition checks, `smoke.sh` transition-copy branch, the
  README Compatibility section) and the `macros/GETMAIN.macro` Homebrew test.
- Once the latest cc370 release's `as370` searches `maclib370/mvs/macros`
  (cc370#974), set `MACLIB370_SMOKE_SLOT=1` in `build.yml`.
- Done since 1.0.0: the CMS macro libraries `cms/cmslib`, `cms/dmsgpi`,
  `cms/osmacro` with `cms/SEARCH` and the CMS smoke test (#10); the smoke assembly without `-I` through as370's
  maclib370 slot (#6, cc370 1.6.0); cc370 1.6.0 and libc370 2.7.0 depend on the package,
  and libc370 2.8.0 builds against it (mbt#234).
