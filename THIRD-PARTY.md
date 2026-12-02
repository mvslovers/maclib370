# Third-party content

Everything in this repository that is not written by this project: what it is,
where it comes from, under which terms, and where it lies in the tree. The
terms column says what the files themselves state. Where a file states none,
the entry says so and grants nothing.

`tools/`, `test/` (apart from `test/cms/hello.text`, below), the `MANIFEST.tsv`,
`VERSION`, `SEARCH` and README files are written here (MIT, `LICENSE`) and are
not listed. Checksums stay in each system's `MANIFEST.tsv`.

## MVS 3.8j macros

| | |
|---|---|
| What | `SYS1.MACLIB` and `SYS1.AMODGEN` of MVS 3.8j, 1035 members |
| Origin | TK5 Update 5, read from a frozen copy of its DASD; [`mvs/README.md`](mvs/README.md) |
| Terms | IBM macros. Members carry IBM's own headers, some with "LICENSED MATERIAL - PROGRAM PROPERTY OF IBM". The repository states no licence for them and grants none |
| Path | `mvs/maclib/`, `mvs/amodgen/` |

## VM/370 CMS macros

| | |
|---|---|
| What | three of the 14 MACLIBs of the VM/370 Community Edition's CMS V1 R1.2: `CMSLIB`, `DMSGPI`, `OSMACRO`, 315 members |
| Origin | the image `rosspatterson/vm370:1.6.12`, files on its system disk; [`cms/README.md`](cms/README.md) has the digest, the date stamps and the origin of each library |
| Terms | of VM/370 Release 6 origin, which the Community Edition's documents call the last unlicensed version of VM/370 and a public domain system. No licence statement for the libraries was found; the member texts carry no copyright notice or licence. The repository states no licence for them and grants none |
| Not taken | `EPLIST` and `USERSAVE` of `DMSGPI` look like additions of the Community Edition, not like R6 members; terms not established, so they are not in the tree (`cms/README.md`, "Selection rule") |
| Path | `cms/cmslib/`, `cms/dmsgpi/`, `cms/osmacro/` |

The Community Edition's own libraries (`CMSHRC`, `DMKHRC`, `DMSLCL`,
`XMACRO`, `XMSOURCE`) and the other R6 libraries of the image are not in
this repository; `cms/README.md` says why for each.

## Test fixture of the CMS smoke test

| | |
|---|---|
| What | `test/cms/hello.text`, the TEXT deck (7 cards) the guest's ASSEMBLE wrote for `test/cms/hello.assemble`; `hello.assemble` is a three-statement program written for the spike |
| Origin | the same guest as above; the deck is the assembler's output for that source and contains no macro text beyond the generated instructions |
| Terms | IBM assembler output, none stated |
| Path | `test/cms/` |
