# Contributing

Search existing issues by SHA-1 before posting. Add a report to the canonical
issue using `templates/test-report.md`. Intake report issues are closed with a
canonical reference after incorporation. Original documentation/code contributions are MIT; hosted contributions retain their recorded licences/permissions.
**Never attach ROMs or BIOS**, disc images, dumps, unapproved assets, raw logs,
private paths or links to private reports. Maintainers remove prohibited uploads.

## Dump identity and thread boundaries

Every game body and report/comment lists **CRC32, MD5, SHA-1 and byte size per
dump**. Unknown CRC32/MD5/size must say `pending` with a TODO. Do not invent values
or mass-download games to fill them. Only normalized cartridge bytes are hashed;
never ZIP/7z bytes. Normalize copier headers/interleaving before hashing.
Disc identity remains reserved until documented.

One issue represents a system + game + region, with multiple revisions/dumps. Hacks, recolors, translations
and other modifications **always have separate issues**, using `kind:hack` for hacks, recolors and translations; add other applicable kinds. Never place a modification in
the original game's thread. Keep distinct revisions explicit. List good dump
hashes; mark known bad dumps explicitly as bad. Do not infer identity or behavior
from a similar title, serial or region. Never silently approve another hash.

Use the exact labels in `config/labels.json`, with exactly one `sys:*` and one
conservative `state:*` per canonical issue. Unknown regions get no region label.
`tested-by:ai` and `tested-by:human` may coexist. `feat:*` and `issue:*` require
actual evidence. `sys:full-tower` is the full cartridge-based hardware stack.

## Honest state assignment

AI tests set **only the state actually evidenced**, with version/commit, fields
run, configuration and observed signals in the comment. The current 2,700-field
sweep did not check a title screen or Start response: it establishes `loads` when
execution begins, or `nothing` for a boot failure. `intro` requires an actual
verified title/menu or Start response. AI may use `playable` or `perfect` **only
with recorded evidence of a full playthrough** (for example a public playthrough
video), not from screenshots, audio activity, frame counts or `auto:runs`.
This importer/exporter intentionally cannot promote a short sweep to gameplay
or completion states. `tested-by:human` identifies human evidence, not perfection.

Raw source classes are retained in comments/JSON. Latest-result labels map
`ok`/`hypotheses` to `auto:runs`, `stuck` to `auto:stuck-boot`, `no_picture` to
`auto:no-picture`, `black` to `auto:black`, `device_stop` to `auto:vdp-stop`,
`load_error` to `auto:load-error`, and `needs_board_profile` to `auto:needs-board`.
A skip has no raw-result label. These labels never replace a human state.

## Maintainer identity and approval

A canonical issue from a trusted identity author contains the following block
(the SHA-1 is synthetic). `md` is the JSON/API key for `sys:gen`; other hardware
keys match their `sys:` label suffix. Empty regions mean pending/unknown.

```text
<!-- top-identity-v1
{"schema_version":1,"system":"md","hashes":[{"sha1":"0000000000000000000000000000000000000000","crc32":"pending","md5":"pending","size_bytes":"pending","title":"Synthetic Test (World)","regions":["world"],"serial":null}]}
-->
```

One dump can be sold under other names in other regions. An entry may then have
an optional `names` list, with at most one name for each region:

```json
"names": [
  {"region": "usa", "name": "Synthetic Test!", "source": "Front of the box"},
  {"region": "brazil", "name": "Teste Sintético!", "source": "Cover of the manual"}
]
```

A region is one of `usa`, `europe`, `france`, `japan`, `brazil`, `korea`, `asia`
and `world`. `source` says where the name was read. Write the name as it is
printed there; do not translate one, and leave out a region whose name is not
known. When a region has a dump of its own, the name belongs to that dump only.
`title` stays the full catalogue name, and `regions` keeps its own list.

TODO: complete pending checksums/size from an approved catalogue or local test.
One hash belongs to only one canonical issue per system. Close duplicates with a
structured `duplicate_of` canonical issue number; closing alone does not remove
an entry. Canonical identities edited by community authors must be transferred
to an explicitly trusted maintainer identity before publication.

Human approval requires a reviewed `curation` record in `config/trust.json`,
keyed `md:<sha1>` (or the correct system), containing `state`, `build` (full Git
commit), `date` (UTC timestamp) and `evidence` (public report comment URLs on the
canonical issue). These records supply per-hash human states and the human tester
in JSON. Without an approval, the exact hash uses its evidenced AI state, or
untested when there is no evidence. Labels summarize an issue and never copy an
approval across revisions. Preserve old reports and describe regressions.

The importer creates evidenced AI state labels only when creating an issue. On
existing issues it changes individual `auto:*` labels, adds `tested-by:ai` and
updates its own single `top-auto-v1` comment. It never rewrites human state,
`tested-by:human`, title or body. Per-build history stays in the comment;
observation date determines the latest result, so old imports do not roll it back.
New hashes on an existing game require manual curation. Authorized GitHub logins
are explicit; a copied marker is not authority. Comments never execute code and
attachments are never fetched.

## Validation and publication

Install Python 3.11+ dependencies with `python3 -m pip install -r requirements.txt`,
then run `python3 -m unittest discover -s tests`. Run both export scripts into the
same temporary site directory to generate all four catalogue families. For a live read-only export, run
`python3 scripts/export-compat.py --output /tmp/compat-site` with gh authentication,
then delete that output. Validation rejects conflicting hashes, unsupported
classes, invalid evidence/state combinations, malformed metadata and untrusted
identity authors. Every system is validated before artifact upload; invalid data
keeps the previous deployment intact. All systems publish in one Pages artifact.

Schema v1 additive optional fields are compatible; breaking changes require a
new endpoint and migration period. Consumers should keep their last valid cache
if a newer schema is unsupported. Dates are source metadata, not build clocks.


## Games repository additions

Use `[SYS] Game (Region)`; omit `(World)` and all revision/language/other flags.
Keep full catalogue names and hashes per dump in the body. Group by system, game
and region; never group a translation, recolor or hack with an original.
Media and patches are allowed only through the reviewed [media](media/README.md)
and [hacks](hacks/README.md) layouts; this exception supersedes the blanket
attachment prohibition for those curated assets only. Cheats follow
[their TOML contract](cheats/README.md). Never submit ROMs or patched ROMs.
Author objections remove the hack from the catalogue; the owner handles permissions.
