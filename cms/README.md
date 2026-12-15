# maclib370: VM/370 CMS

The CMS macro libraries of the VM/370 Community Edition (CMS V1 R1.2) as files
for the cc370 toolchain, so that `as370 -mcms` assembles against the macros
CMS's own ASSEMBLE command would give the assembler. Version of this set: see
`VERSION` (source level and content, independent of the other systems).

| directory | CMS file | members | installed | stamp (CMS, mm/dd/yy) | records | SHA-256 of the MACLIB file |
|---|---|--:|--:|---|--:|---|
| `cmslib/` | `CMSLIB MACLIB` | 102 | 102 | 03/11/18 19:40 | 5907 | `b457698e5589ccc5fc281da412887edf9a8ab698a86e32b3528e63335751bd8d` |
| `dmsgpi/` | `DMSGPI MACLIB` | 102 of 104 | 0 | 02/07/21 10:13 | 5956 | `f3112c5eda2d3ac102b69c0253c319bccd6cf0d20d4161c458ce791bc90160d5` |
| `osmacro/` | `OSMACRO MACLIB` | 111 | 111 | 06/06/09 16:37 | 13227 | `7076c3f9abf28d5e88fa844f623b19936c6ffe14d2de2418fcfedbf5eb15580b` |

Installed, the three go into one directory, `<sysroot>/maclib370/cms/macros`
(213 members). The SHA-256 of every member is in `MANIFEST.tsv`, twice: of the
80-byte EBCDIC records as CMS holds them (`sha256_ebcdic`) and of the file in
this directory (`sha256_macro`).

## Source

| | |
|---|---|
| Image | `rosspatterson/vm370:1.6.12`, `sha256:4806c35af52214432b08e5dfa0d0434065e4301814202a978196dc8446d59439` |
| `q cmslevel` | `VM/370 CMS Community Edition Version 1 Release 1.2` |
| Where | the libraries are files on the system disk `S2` (label `CMSDSK`) of the guest; the date stamps above are what `LISTFILE * MACLIB * ( DATE LABEL` shows there |
| How | each library was punched to a file of the host with `PUNCH <name> MACLIB * (NOHEADER` (Hercules `devinit 00d ... ebcdic`), so that the bytes are CMS's own and no translation sits in between |
| Tool | `tools/extract_cms.py`; it pins the SHA-256 and record count of each library file and refuses any other input |

The MACLIB files are 80-byte fixed-record files: a header record (`DMSLIB`,
the number of the directory's first record and its length), the members one
after another, each closed by a delimiter record (`X'61FFFF61'` and blanks),
and the directory of 12 bytes per member (name, number of the member's first
record, two bytes CMS does not use and that hold stale data in some
entries). A member may be followed by `X'00'` padding records, which belong to
no member. `tools/extract_cms.py` stops on anything it cannot place: a record
that is no member, delimiter, padding, header or directory, a directory that
disagrees with the delimiters, a name twice. `MACLIB MAP` agrees with the
extraction on the member names and, except for two members, on the
record counts; for those two (`ADTGEN` of `CMSLIB`, `GFEF` of `OSMACRO1`) it
reports one record more than the member has, the padding record that follows
the delimiter.

Members are written in the form `tools/extract.py` uses for MVS: cp037
decoded, 80 columns with the sequence numbers kept, one record per line, LF,
UTF-8. `python3 tools/extract.py --verify` encodes every file back and
compares it with `sha256_ebcdic`.

## Selection rule

CMS resolves a macro through the libraries of `GLOBAL MACLIB`, in the order
given: the first library that holds the name wins. `SEARCH` records that order,
`cmslib`, `dmsgpi`, `osmacro`, which is the order the spike used to assemble
on the guest (`GLOBAL MACLIB CMSLIB OSMACRO`) with `DMSGPI` after the other
two. `tools/package.py` flattens the libraries into `cms/macros` by it:

- a name is taken from the first library in `SEARCH` that has it;
- the same-named members of later libraries stay in their directory here and
  are not installed (the build prints them and writes them to the metadata
  as `"shadowed"`);
- every library directory must be listed in `SEARCH`, and a name that two
  members of one library share is an error.

Where the libraries overlap:

- `DMSGPI` is an earlier state of `CMSLIB`, not a later one: 99 of its 104
  members are byte-identical to the `CMSLIB` member of the same name, and the
  three that differ (`EDCB`, `LDRST`, `NUCON`) lack lines that the `CMSLIB`
  versions carry (the APAR lines `@VA09973`, `@VA11353`, `@VA12384`). The
  stamp 02/07/21 is the date the Community Edition rebuilt the file, not the
  age of the content. The `CMSLIB` versions are installed; no member of
  `DMSGPI` is, so the library is here as the R6 reference only.
- `OSMACRO` shares no member name with the other two.

`EPLIST` and `USERSAVE` of `DMSGPI` are **not taken**. Their text says nothing
about the release they come from, and they are not in `CMSLIB`; `USERSAVE` is
byte-identical to the member of the same name in `CMSHRC` (below, "not
taken"), and `CMSHRC` carries an `EPLIST` of its own (different text).
`CMSHRC`'s index lists `HRC309DM`, "add EPLIST to NUCON": they look like
additions of the Community Edition's HRC updates, not like R6 members, and the
terms of those are not established (next section). `tools/extract_cms.py`
leaves them out (`NOT_TAKEN`) and `MANIFEST.tsv` says so in its header. If a
consumer needs them, the question goes to the Community Edition's maintainers
first, as for the libraries below.

## Origin and terms

What is known about where the libraries come from, as stated by the project
that ships them:

- The SixPack 1.2 readme: "The base operating system is IBM's VM/370 Release 6
  operating system, the last unlicensed version of VM/370."
- vm370.org, entry Six Pack V1.2: "This is the latest version of the VM/370R6
  Public Domain system."
- The VM/370 Community Edition's own readme (`readme-vmce-1_1_0.txt`) builds on
  that base and adds to it.

That is a statement about the base system. It is not a licence for any
individual library, and none was found: the macro texts carry no copyright
notice, and the only author named in any of them that turned up is the line of two `XMACRO`
members (`XHEXI`, `XHEXO`: "written by Alan Artz 4/17/72"). Whether a
library is of R6 origin is therefore judged from the libraries' own content:
the member history lines (`R6M193`, `R6M293`, IBM APAR numbers such as
`UV02814`, `M12058DS`) that CMS's and CP's maintenance put in the index member of
a library, and the member names. It was not checked against an R6 tape.

| library | content | members | stamp | origin | decision |
|---|---|--:|---|---|---|
| `CMSLIB` | CMS macros | 102 | 03/11/18 | R6, member history `R6M193`/`R6M293` with IBM APARs (`DMSGPI`'s `CMSLIB` member lists them) | **taken** |
| `DMSGPI` | CMS macros, earlier state of `CMSLIB` | 104 (102 written) | 02/07/21 | R6 (99 members identical to `CMSLIB`; `EDCB`, `LDRST`, `NUCON` differ) plus `EPLIST`, `USERSAVE` of probable CE origin | **taken** but `EPLIST` and `USERSAVE`, which are not taken: terms not established |
| `OSMACRO` | OS macros (`SAVE`, `RETURN`, `GETMAIN`, `WTO`, ...); `WRTERM` is in `CMSLIB` | 111 | 06/06/09 | R6 | **taken** |
| `OSMACRO1` | more OS macros | 168 | 03/11/03 | R6 by its content (IBM OS macro names) and by the stamp it shares with `TSOMAC`, `DOSMACRO`, `DMMMAC` | not taken: no consumer yet. No name in common with the taken libraries; can be added with one line in `SEARCH` and the extraction table |
| `TSOMAC` | TSO macros | 75 | 03/11/03 | R6 by its content (IBM TSO macro names) and its stamp | not taken: as `OSMACRO1` |
| `DOSMACRO` | DOS macros (`DOSAVE`, `DTFCP`, ...) | 32 | 03/11/03 | R6 | not taken: for DOS programs; two names shared with the taken libraries (`ANCHTAB`, `EXCP`; `ANCHTAB` identical), which would need an order in `SEARCH` |
| `DMKMAC` | CP macros | 99 | 02/08/06 | R6 (CP maintenance `R...DK` / `MNT294`) | not taken: CP macros are out of scope unless a consumer needs them; four names shared with `OSMACRO` (`ABEND`, `CALL`, `SAVE`, `TRACE`), different text, so they must never be in one search path with it |
| `DMMMAC` | DMM macros (`DMMSAVE`, `MSGCNTRL`, ...) | 7 | 03/11/03 | R6 by its stamp group and names | not taken: no consumer |
| `CMSHRC` | CMS updates of the CE | 18 | 04/12/21 | CE-added (HRC update list in its index member `CMSHRC`) | not taken: terms not established |
| `DMKHRC` | CP updates of the CE | 33 | 06/11/18 | CE-added | not taken: terms not established |
| `DMSLCL` | local CMS macro | 1 | 04/12/21 | CE-added | not taken: terms not established |
| `XMACRO` | `X...` macros (`XHEXI`, `XDECO`, `XPRNT`, ...) | 29 | 12/31/21 | not IBM; author line `XHEXI`/`XHEXO` "written by Alan Artz 4/17/72", otherwise no author or terms | not taken: terms not established |
| `XMSOURCE` | sources of the `X...` macros | 9 | 12/31/21 | as `XMACRO` | not taken: as `XMACRO` |
| `OS360` | OS/360 generation members (`IEX50T`, `SGIEX001`, ...) | 4 | 10/12/03 | not stated; on the guest's maintenance disk, not on `CMSDSK` | not taken: origin not established |

The result for the libraries the Community Edition added (`CMSHRC`,
`DMKHRC`, `DMSLCL`, `XMACRO`, `XMSOURCE`): **undetermined**. The sources
named above say nothing about them beyond belonging to the Community Edition,
and there is nothing in the files either. None of them is taken. If a
consumer needs one, the question goes to the Community Edition's maintainers before the library is added, and the answer
goes into this table.

## Verification

`test/cms/hello.assemble` is the spike's three-statement program (`SAVE`,
`WRTERM`, `RETURN`). On the guest, `GLOBAL MACLIB CMSLIB OSMACRO` and
`ASSEMBLE HELLO` write `HELLO TEXT`, 7 cards; `test/cms/hello.text` is that
deck. `tools/smoke.sh` assembles the same source with `as370` against this
directory's `cms/macros` as installed (`-I`, and `-mcms` with the packaged
tree) and compares the object card by card with `test/cms/cmpdeck.py`: six of
the seven cards are identical; the `END` card differs in columns 33-52 only,
where each assembler puts its own identification, version and the date of the
assembly (the guest's `15741SC103` 0201, `as370`'s `ASM370` 0100). The control, the same program against
`mvs/macros`, must fail: MVS's `SAVE` does not know CMS's `SAVE` operands.

## Reproduction

```
python3 tools/extract_cms.py --punch DIR      # DIR/cmslib.ebc, dmsgpi.ebc, osmacro.ebc
python3 tools/extract_cms.py --maclibs DIR    # DIR/CMSLIB.maclib, ... (raw records)
python3 tools/extract.py --verify
```

Both inputs give the same `MANIFEST.tsv`. The guest is a throwaway container
of the image above; nothing is written to it that stays.
