#!/bin/sh
# smoke.sh AS370 MACROS [COPY [CMSMACROS]] - assemble test/smoke.s with an
# as370 against an installed or staged <system>/macros directory of the MVS
# system (#3, #6, #9), and with CMSMACROS the CMS sample (#10).
# MACROS is the directory that holds mvs/macros' members, e.g.
# <sysroot>/maclib370/mvs/macros.  COPY is the transition copy of the MVS set
# at <sysroot>/maclib370/macros (default: MACROS, which has the same members).
# CMSMACROS is the directory of the CMS system, <sysroot>/maclib370/cms/macros.
#
#   1. slot: a copy of the as370 in a throwaway tree that has MACROS at
#      <exedir>/../maclib370/mvs/macros assembles it with no -I (an as370 that
#      knows the 2.0 layout searches that directory by itself)
#   1a. an as370 that only knows the 1.x slot, <exedir>/../maclib370/macros
#      (cc370 1.6.x), does not find MACROS there.  The transition copy exists
#      for it: with COPY at that slot it must assemble with no -I, or the
#      copy is no use to the 1.x toolchain and this FAILs.  That is the
#      outcome when the 2.0 slot is not found; with MACLIB370_SMOKE_SLOT=1
#      (CI sets it once the latest cc370 release knows the 2.0 layout) the
#      2.0 slot itself is required
#   2. control: the same copy in a tree without maclib370 does not assemble --
#      so in 1 the macros came from MACROS, not from anything the as370 found
#      elsewhere
#   3. with -I MACROS it assembles at RC 0, for any as370, to the same
#      object as in 1
#
# With CMSMACROS, test/cms/hello.assemble (SAVE, WRTERM, RETURN):
#   4. with -I CMSMACROS it assembles, for any as370, to the TEXT deck the
#      guest's ASSEMBLE wrote for it (test/cms/hello.text; test/cms/cmpdeck.py:
#      every card the same but the assembler identification on the END card)
#   5. control: against MACROS (the MVS set) it does not assemble: the macros
#      of 4 came from CMSMACROS
#   6. slot: with -mcms and CMSMACROS at <exedir>/../maclib370/cms/macros it
#      assembles with no -I to the same object as in 4.  An as370 without
#      -mcms (before the cc370 release that has maclib370 2.x support) skips
#      this; with MACLIB370_SMOKE_CMS=1 it is required
#
# The copies keep an installed as370 out of it: cc370's install.sh puts
# maclib370 beside its as370, and that copy must not stand in for MACROS.
#
# RC: 0 when all of it passed, 1 otherwise.

AS=$1
MAC=$2
COPY=${3:-$2}
CMS=$4
[ -x "$AS" ] && [ -d "$MAC" ] && [ -d "$COPY" ] && { [ -z "$CMS" ] || [ -d "$CMS" ]; } \
    || { echo "usage: smoke.sh AS370 MACROS [COPY [CMSMACROS]]"; exit 2; }
ROOT=$(cd "$(dirname "$0")/.." && pwd)
W=$(mktemp -d)
fail=0
slot=0

# the trees: <W>/slot/{bin/as370,maclib370/mvs/macros}, <W>/old/{bin/as370,
# maclib370/macros}, <W>/bare/bin/as370
mkdir -p "$W/slot/bin" "$W/slot/maclib370/mvs" "$W/old/bin" "$W/old/maclib370" \
    "$W/bare/bin"
cp "$AS" "$W/slot/bin/as370"
cp "$AS" "$W/old/bin/as370"
cp "$AS" "$W/bare/bin/as370"
cp -R "$MAC" "$W/slot/maclib370/mvs/macros"
cp -R "$COPY" "$W/old/maclib370/macros"

if "$W/slot/bin/as370" "$ROOT/test/smoke.s" -o "$W/a.obj" > "$W/log1" 2>&1 \
        && [ -s "$W/a.obj" ]; then
    echo "ok    slot: smoke.s assembles with no -I, maclib370/mvs/macros beside as370"; slot=1
elif [ "$MACLIB370_SMOKE_SLOT" != 1 ]; then
    if "$W/old/bin/as370" "$ROOT/test/smoke.s" -o "$W/o.obj" > "$W/log0" 2>&1 \
            && [ -s "$W/o.obj" ]; then
        echo "ok    transition copy: smoke.s assembles with no -I, maclib370/macros beside as370 (the 1.x layout)"
    else
        echo "FAIL  transition copy: smoke.s does not assemble with no -I through maclib370/macros"
        tail -20 "$W/log0"; fail=1
    fi
else
    echo "FAIL  slot: smoke.s does not assemble with no -I"; tail -20 "$W/log1"; fail=1
fi
if "$W/bare/bin/as370" "$ROOT/test/smoke.s" -o "$W/b.obj" > "$W/log2" 2>&1; then
    echo "FAIL  control: smoke.s assembles without maclib370"; fail=1
else
    echo "ok    control: without maclib370 it does not assemble"
fi
if "$W/bare/bin/as370" "$ROOT/test/smoke.s" -I "$MAC" -o "$W/c.obj" > "$W/log3" 2>&1 \
        && [ -s "$W/c.obj" ]; then
    echo "ok    -I: smoke.s assembles against $MAC"
else
    echo "FAIL  -I: smoke.s does not assemble against $MAC"; tail -20 "$W/log3"; fail=1
fi
if [ $slot = 1 ] && [ -s "$W/c.obj" ]; then
    if cmp -s "$W/a.obj" "$W/c.obj"; then
        echo "ok    slot and -I give the same object"
    else
        echo "FAIL  slot and -I give different objects"; fail=1
    fi
fi
if [ -n "$CMS" ]; then
    H="$ROOT/test/cms/hello.assemble"
    if "$W/bare/bin/as370" "$H" -I "$CMS" -o "$W/h.obj" > "$W/log4" 2>&1 \
            && [ -s "$W/h.obj" ]; then
        if python3 "$ROOT/test/cms/cmpdeck.py" "$ROOT/test/cms/hello.text" "$W/h.obj"; then
            echo "ok    cms: hello.assemble assembles against $CMS to the guest's TEXT deck"
        else
            echo "FAIL  cms: hello.assemble does not give the guest's TEXT deck"; fail=1
        fi
    else
        echo "FAIL  cms: hello.assemble does not assemble against $CMS"; tail -20 "$W/log4"; fail=1
    fi
    if "$W/bare/bin/as370" "$H" -I "$MAC" -o "$W/n.obj" > "$W/log5" 2>&1; then
        echo "FAIL  cms control: hello.assemble assembles against the MVS macros"; fail=1
    else
        echo "ok    cms control: against the MVS macros it does not assemble"
    fi
    mkdir -p "$W/cslot/bin" "$W/cslot/maclib370/cms"
    cp "$AS" "$W/cslot/bin/as370"
    cp -R "$CMS" "$W/cslot/maclib370/cms/macros"
    if "$W/cslot/bin/as370" -mcms "$H" -o "$W/s.obj" > "$W/log6" 2>&1 && [ -s "$W/s.obj" ]; then
        if cmp -s "$W/h.obj" "$W/s.obj"; then
            echo "ok    cms slot: -mcms with maclib370/cms/macros beside as370, no -I, same object"
        else
            echo "FAIL  cms slot and -I give different objects"; fail=1
        fi
    elif [ "$MACLIB370_SMOKE_CMS" = 1 ]; then
        echo "FAIL  cms slot: -mcms does not assemble hello.assemble"; tail -20 "$W/log6"; fail=1
    else
        echo "skip  cms slot: this as370 has no working -mcms"
    fi
fi
rm -rf "$W"
exit $fail
