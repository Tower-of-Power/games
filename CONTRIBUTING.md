# Contributing

Results go in `compat/<system>.json`, one record per dump. Open an issue only for a
game with a problem, and search existing issues by SHA-1 first. Original documentation/code contributions are MIT; hosted contributions retain their recorded licences/permissions.
**Never attach ROMs or BIOS**, disc images, dumps, unapproved assets, raw logs,
private paths or links to private reports. Maintainers remove prohibited uploads.

## Dump identity and issue boundaries

Every record and report lists **CRC32, MD5, SHA-1 and byte size of the dump**.
Unknown CRC32/MD5/size must say `pending`. Do not invent values
or mass-download games to fill them. Only normalized cartridge bytes are hashed;
never ZIP/7z bytes. Normalize copier headers/interleaving before hashing.
Disc identity remains reserved until documented.

One issue represents one game with a problem, in one system and region. List the
affected dumps in it, and set `issue_number` and `issue_url` in the record of each.
When the problem is solved, close the issue, and remove both fields once a new
result is in the record. Hacks, recolors, translations and other modifications
have **their own records**, and their own issue if they have a problem. Do not infer
identity or behavior from a similar title, serial or region. Never silently approve
another hash.

Use the exact labels in `config/labels.json`, with exactly one `sys:*` and one
conservative `state:*` per game issue. Unknown regions get no region label.
`tested-by:ai` and `tested-by:human` may coexist. `feat:*` and `issue:*` require
actual evidence. `sys:full-tower` is the full cartridge-based hardware stack.

## Honest state assignment

AI tests set **only the state actually evidenced**, with version/commit, fields
run, configuration and observed signals in the record. The current 2,700-field
sweep did not check a title screen or Start response: it establishes `loads` when
execution begins, or `nothing` for a boot failure. `intro` requires an actual
verified title/menu or Start response. AI may use `playable` or `perfect` **only
with recorded evidence of a full playthrough** (for example a public playthrough
video), not from screenshots, audio activity, frame counts or `auto:runs`.
The validator intentionally rejects a short sweep that claims gameplay or completion. `tested-by:human` identifies human evidence, not perfection.

Raw source classes are retained in the records. The matching issue labels map
`ok`/`hypotheses` to `auto:runs`, `stuck` to `auto:stuck-boot`, `no_picture` to
`auto:no-picture`, `black` to `auto:black`, `device_stop` to `auto:vdp-stop`,
`load_error` to `auto:load-error`, and `needs_board_profile` to `auto:needs-board`.
A skip has no raw-result label. These labels never replace a human state.

## The record of a dump

Add or change a record in `compat/<system>.json`, keyed by the lowercase SHA-1, then
run `python3 scripts/export-compat.py --format`. This is a new game without a
result; the [schema](schema/compat-v1.schema.json) describes every field:

```json
"0000000000000000000000000000000000000000": {
  "title": "Synthetic Test (World)", "regions": ["world"], "serial": null,
  "crc32": "pending", "md5": "pending", "size_bytes": "pending",
  "state": "untested", "tested_by": [], "updated_at": "2027-01-01T00:00:00Z",
  "auto_class": null, "auto_build": null, "auto_version": null,
  "auto_fields": null, "auto_observed": null, "auto_stale": false,
  "human_build": null, "evidence": []
}
```

`title` is the full catalogue name. Empty `regions` mean unknown.

An automated result fills every `auto_*` field and adds `ai` to `tested_by`. The
validator derives the state from that evidence and rejects any other state.

A human result sets `state`, `human_build` (full Git commit) and `evidence` (public
issue, pull request or comment links in this organization), and adds `human` to
`tested_by`. It applies to that hash only. The review of the pull request is the
approval. A new automated result does not change a human state.

One dump can be sold under other names in other regions. A record may then have
an optional `names` list, sorted by region, with at most one name for each region:

```json
"names": [
  {"region": "brazil", "name": "Teste Sintético!", "source": "Cover of the manual"},
  {"region": "usa", "name": "Synthetic Test!", "source": "Front of the box"}
]
```

A region is one of `usa`, `europe`, `france`, `japan`, `brazil`, `korea`, `asia`
and `world`. `source` says where the name was read. Write the name as it is
printed there; do not translate one, and leave out a region whose name is not
known. When a region has a dump of its own, the name belongs to that dump only.
`title` stays the full catalogue name, and `regions` keeps its own list.

## Validation and publication

Install Python 3.11+ dependencies with `python3 -m pip install -r requirements.txt`,
then run `python3 -m unittest discover -s tests`. Run both export scripts into the
same temporary site directory (`--output <folder>`) to generate all four catalogue
families; without `--output`, `export-compat.py` only validates. Validation rejects
repeated hashes, unsupported classes, invalid evidence/state combinations and
malformed metadata. Every system is validated before artifact upload; invalid data
keeps the previous deployment intact. All systems publish in one Pages artifact.

Schema v1 additive optional fields are compatible; breaking changes require a
new endpoint and migration period. Consumers should keep their last valid cache
if a newer schema is unsupported. Dates are source metadata, not build clocks.


## Games repository additions

Use `[SYS] Game (Region)`; omit `(World)` and all revision/language/other flags.
Keep full catalogue names and hashes of the affected dumps in the body. Never group a
translation, recolor or hack with an original.
Media and patches are allowed only through the reviewed [media](media/README.md)
and [hacks](hacks/README.md) layouts; this exception supersedes the blanket
attachment prohibition for those curated assets only. Cheats follow
[their TOML contract](cheats/README.md). Never submit ROMs or patched ROMs.
Author objections remove the hack from the catalogue; the owner handles permissions.
