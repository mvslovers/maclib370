#!/bin/sh
# checkpkg.sh DIST VERSION - check the artifacts tools/package.py made (#3).
#
# Needs dpkg-deb and rpm (CI: Ubuntu).  The systems and their member counts are
# taken from the repository, not written down here: every system directory
# (mvs/, cms/) that has a library must be in the packages, in a directory of
# its own, and no file may sit where two systems would share it.  A system with
# a SEARCH file (cms/) installs the first library's member of each name, see
# package.py.  The one exception is macros/, the transition copy of the MVS set
# (removed in 3.0.0): it holds exactly mvs/macros' members, byte for byte.
#
# RC: 0 when every check passed, 1 otherwise; each check prints one line.

D=$1
V=$2
[ -n "$D" ] && [ -n "$V" ] || { echo "usage: checkpkg.sh DIST VERSION"; exit 2; }
ROOT=$(cd "$(dirname "$0")/.." && pwd)
SYS=usr/lib/cc370/cc370/maclib370
DEB="$D/maclib370_${V}_all.deb"
RPM="$D/maclib370-${V}.noarch.rpm"
TGZ="$D/maclib370-${V}.tar.gz"
META="$D/maclib370-${V}-metadata.json"
fail=0

check() {   # check "what" "got" "want"
    if [ "$2" = "$3" ]; then
        echo "ok    $1"
    else
        echo "FAIL  $1"
        echo "      got:  $2"
        echo "      want: $3"
        fail=1
    fi
}

( cd "$D" && sha256sum -c --quiet SHA256SUMS ) && echo "ok    SHA256SUMS" \
    || { echo "FAIL  SHA256SUMS"; fail=1; }

check "deb Package"      "$(dpkg-deb -f "$DEB" Package)"      "maclib370"
check "deb Architecture" "$(dpkg-deb -f "$DEB" Architecture)" "all"
check "deb Version"      "$(dpkg-deb -f "$DEB" Version)"      "$V"
check "deb Depends"      "$(dpkg-deb -f "$DEB" Depends)"      ""

check "rpm Name"    "$(rpm -qp --qf '%{NAME}' "$RPM" 2>/dev/null)" "maclib370"
check "rpm Arch"    "$(rpm -qp --qf '%{ARCH}' "$RPM" 2>/dev/null)" "noarch"
# rpmlib(...) capabilities are rpm's own, not a dependency on a package
check "rpm Requires" \
    "$(rpm -qpR "$RPM" 2>/dev/null | grep -vc '^rpmlib(')" "0"

check "metadata version" \
    "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$META")" \
    "$V"

# the same files in all three, under the sysroot in the packages
t=$(tar tzf "$TGZ" | grep -v '/$' | sort)
d=$(dpkg-deb -c "$DEB" | awk '{print $NF}' | grep -v '/$' \
    | sed "s|^\./$SYS/||" | sort)
# rpm -qlp lists directories without a trailing slash: keep regular files
r=$(rpm -qp --qf '[%{FILEMODES:perms} %{FILENAMES}\n]' "$RPM" 2>/dev/null \
    | awk '/^-/ {print $2}' | grep "^/$SYS/" | sed "s|^/$SYS/||" | sort)
same() {    # same "what" "list" "reference list"
    if [ "$2" = "$3" ]; then
        echo "ok    $1"
    else
        echo "FAIL  $1"
        printf '%s\n' "$2" > "$D/.checkpkg.a"
        printf '%s\n' "$3" > "$D/.checkpkg.b"
        diff "$D/.checkpkg.a" "$D/.checkpkg.b" | head -20 | sed 's/^/      /'
        rm -f "$D/.checkpkg.a" "$D/.checkpkg.b"
        fail=1
    fi
}
same "deb files = tarball files" "$d" "$t"
same "rpm files = tarball files" "$r" "$t"
check "files outside the sysroot (deb)" \
    "$(dpkg-deb -c "$DEB" | awk '{print $NF}' | grep -v '/$' \
       | grep -vc "^\./$SYS/")" "0"
check "files outside the sysroot (rpm)" \
    "$(rpm -qp --qf '[%{FILEMODES:perms} %{FILENAMES}\n]' "$RPM" 2>/dev/null \
       | awk '/^-/ {print $2}' | grep -vc "^/$SYS/")" "0"

for mf in "$ROOT"/*/MANIFEST.tsv; do
    [ -f "$mf" ] || continue
    sys=$(basename "$(dirname "$mf")")
    if [ -f "$ROOT/$sys/SEARCH" ]; then
        # libraries sharing names: the installed members are the distinct
        # names of the libraries in SEARCH (first library wins, none twice)
        members=$(for l in $(grep -v '^[[:space:]]*#' "$ROOT/$sys/SEARCH"); do
                      ls "$ROOT/$sys/$l"; done | grep '\.macro$' \
                  | tr a-z A-Z | sort -u | wc -l | tr -d ' ')
        check "tarball has $sys/SEARCH" "$(echo "$t" | grep -cx "$sys/SEARCH")" "1"
        check "$sys: every library directory is in SEARCH" \
            "$(ls -d "$ROOT/$sys"/*/ | xargs -n1 basename | sort | tr '\n' ' ')" \
            "$(grep -v '^[[:space:]]*#' "$ROOT/$sys/SEARCH" | sort | tr '\n' ' ')"
    else
        members=$(find "$ROOT/$sys" -name '*.macro' | wc -l | tr -d ' ')
    fi
    [ "$members" -gt 0 ] || continue
    check "tarball $sys members = repository members" \
        "$(echo "$t" | grep -c "^$sys/macros/[^/]*\.macro\$")" "$members"
    for f in VERSION MANIFEST.tsv; do
        check "tarball has $sys/$f" "$(echo "$t" | grep -cx "$sys/$f")" "1"
    done
    check "metadata $sys version" \
        "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["systems"][sys.argv[2]]["version"])' "$META" "$sys")" \
        "$(tr -d '[:space:]' < "$ROOT/$sys/VERSION")"
    got_sys=$((got_sys + 1))
done
check "at least one system packaged" "$([ "${got_sys:-0}" -gt 0 ] && echo yes)" "yes"
# the systems never share a directory: no member outside <system>/macros/,
# except the transition copy macros/ (MVS only)
check "no member outside <system>/macros/ and the transition copy" \
    "$(echo "$t" | grep '\.macro$' | grep -vc '^[a-z]*/macros/[^/]*\.macro$\|^macros/[^/]*\.macro$')" "0"
check "no file in macros/ but members" \
    "$(echo "$t" | grep '^macros/' | grep -vc '^macros/[^/]*\.macro$')" "0"
check "transition copy macros/ = mvs member count" \
    "$(echo "$t" | grep -c '^macros/[^/]*\.macro$')" \
    "$(echo "$t" | grep -c '^mvs/macros/[^/]*\.macro$')"
U=$(mktemp -d)
tar xzf "$TGZ" -C "$U"
if diff -r "$U/mvs/macros" "$U/macros" > "$U/diff" 2>&1; then
    echo "ok    macros/ is member for member identical to mvs/macros/"
else
    echo "FAIL  macros/ differs from mvs/macros/"; head -20 "$U/diff" | sed 's/^/      /'
    fail=1
fi
rm -rf "$U"
check "metadata transition" \
    "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["transition"])' "$META")" \
    "{'macros': 'mvs'}"
check "tarball has mvs/macros/GETMAIN.macro" \
    "$(echo "$t" | grep -cx 'mvs/macros/GETMAIN.macro')" "1"
check "tarball has macros/GETMAIN.macro (transition copy)" \
    "$(echo "$t" | grep -cx 'macros/GETMAIN.macro')" "1"
check "tarball has mvs/macros/CVT.macro" \
    "$(echo "$t" | grep -cx 'mvs/macros/CVT.macro')" "1"
for f in README.md LICENSE; do
    check "tarball has $f" "$(echo "$t" | grep -cx "$f")" "1"
done
echo "tarball: $(echo "$t" | wc -l | tr -d ' ') files"

exit $fail
