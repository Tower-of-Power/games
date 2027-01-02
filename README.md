# Tower of Power games

Compatibility records, hosted media, validated cheats and hosted hack patches for
Tower of Power. Compatibility is one record per dump, keyed by SHA-1, in
[compat/](compat/). Exact editions can behave differently, so each dump has its own
record. Tooling and original documentation are MIT licensed; media, cheats
and patches retain the licences/permissions recorded in their metadata.

An issue is for a **problem**: one issue per game that does not work as it should,
linked from the record with `issue_number`. A game without a known problem has no
issue. Each hosted hack also has its own issue, where the author can object.

Issue title: `[SYS] Game (Region)`. SYS is GEN, SMS, GG, SG-1000, MCD, 32X,
32X-CD, MEGA-LD, GEN-MSU, GEN-MDPLUS, FULL-TOWER, NGP, NGPC, SNES, 3DO, PCE, SGX,
PCE-CD, LD-ROM2, PC-FX, GBA, JAG, JAGCD or A2600. World omits the suffix:
`[GEN] 3 Block Match`; multiple regions retain their list: `(USA, Europe)`.
Remove revision/version, language and other parenthesized flags from the title.

| Part | Source | Pages JSON per system |
| --- | --- | --- |
| Compatibility | [compat/<system>.json](compat/) | `compat/<system>.json` |
| Hosted covers, title screen, up to 5 screenshots | [media/<system>/<sha1>/](media/README.md) | `index/media/<system>.json` |
| Validated Game Genie / PAR / RAM codes | [cheats/<system>/<sha1>.toml](cheats/README.md) | `index/cheats/<system>.json` |
| Hosted IPS/BPS/UPS patch plus hack.toml | [hacks/<system>/<base-sha1>/<hack-id>/](hacks/README.md) | `index/hacks/<system>.json` |

Every index has `schema_version`, `system`, and `games` keyed by full SHA-1;
asset indices map each hash to an array of `{data, url}` source records. See
[schema/](schema/) for contracts for parsed TOML, media metadata and JSON exports.
All fifty-three systems publish all four endpoints, including empty indices.

**Never attach ROMs or BIOS.** Do not upload disc images, dumps, extracted assets,
raw logs, private paths or links to private reports. Curated box art, native
screenshots and permission-reviewed patches belong in the documented hosted directories.

## States and evidence

| State | What the test actually established for this edition/build |
| --- | --- |
| perfect | Full playthrough completed without known problems in the tested configuration |
| playable | Full playthrough completed, with documented problems |
| ingame | Reaches gameplay; completion unproven or blocked |
| intro | Title/menu screen or a response to Start actually checked |
| loads | Begins execution; title screen or Start response not checked |
| nothing | Boot failure or no observable progress |
| untested | No accepted test evidence for this hash |

An AI sets only the state it actually evidenced. The historical 2,700-field
(about 45-second) sweep checked image/audio signals but did **not** check a title
screen, Start response or playthrough. It therefore establishes at most
`state:loads`, with `state:nothing` on boot failure. A short sweep could establish
`state:intro` only with an actual title/Start check. AI may claim `ingame` with a full commit, positive field count, configuration
and a public native capture reference showing gameplay in `observed.gameplay`.
Without gameplay evidence, a title/Start check establishes at most `intro`.
The automated contract rejects playable/perfect: they need a human result. Image/audio detection and
`auto:runs` alone never prove playability.

`tested-by:ai` and `tested-by:human` may coexist. They identify who tested; they
are not claims of perfection. Every report states version/commit, fields or
progress, configuration and observed evidence. The initial `fec6b405` sweep is
stale; newer fixes may already resolve its failures. Raw source classes such as
`hypotheses` remain in the record. A record holds the latest automated
observation; older ones are in the Git history. A human state is preserved when
the automated observation is updated.

## Report a result

If a game has a problem, look for its issue by full SHA-1 and catalogue title and
comment there with [the test report template](templates/test-report.md). If there
is none, open a **Game problem** issue. If a game works, change its record in
`compat/<system>.json` with a pull request; see [contributing](CONTRIBUTING.md).

Include **CRC32, MD5, SHA-1 and file size in bytes** of the dump. If unavailable,
write **pending**; never guess or mass-download to complete metadata.
Include emulator version/full commit, OS, configuration, reproduction, observed
progress and expected result.

Hacks, recolors, translations and other modifications have their own record, with
`kind` `hack` and the original dump in `base`. Never reuse the issue of the
original game for a problem of a modification. Say so in `note` when a dump is
known to be bad; do not silently treat it as an equivalent good edition.

For Super Nintendo / Super Famicom, use the SNES forms for cheats and
hacks/translations. Put MSU-1 pack details in the **Game problem** issue. See the [cheat formats](cheats/README.md#snes-code-formats)
and [SNES patch declarations](hacks/README.md#snes-patch-declarations).

## Labels

The complete approved taxonomy, with group-consistent colors, lives in
[config/labels.json](config/labels.json). `sys:*` identifies hardware; `state:*`
records evidenced progress; `tested-by:*` identifies testers; `kind:*`, `region:*`,
`feat:*` and `issue:*` describe known metadata. Features are added only with
evidence. Unknown region has no region label, rather than a guessed value.
Labels sort the issues; they are never read into the records.
`sys:full-tower` means games using the full cartridge-based hardware stack.

Sweep labels: `auto:runs`, `auto:stuck-boot`, `auto:no-picture`, `auto:black`,
`auto:vdp-stop`, `auto:load-error`, `auto:needs-board`. Raw automatic results never
replace a human state.

## Public JSON v1

Stable endpoint: `https://tower-of-power.github.io/games/compat/<system>.json`.
[MD JSON](https://tower-of-power.github.io/games/compat/md.json).
Each file contains `schema_version: 1`, `system`, and `games` keyed by lowercase,
40-character SHA-1. [Contract](schema/compat-v1.schema.json).
The historical API key `md` maps to label `sys:gen`; other keys match their `sys:`
suffix. All fifty-three hardware profiles have an endpoint. Disc identity is not yet
defined for `mcd`, `32x-cd`, `mega-ld`, `ldrom2` and `pcfx`, so they remain empty. `neogeo` (SNK - Neo Geo,
AES and MVS cartridges; the emulator's library id is `snk.neogeo`) is empty too:
a Neo Geo set is several ROM regions, and its identity is not yet defined.
`ngp` (SNK - Neo Geo Pocket; library id `snk.ngp`) and `ngpc` (SNK - Neo Geo
Pocket Color; library id `snk.ngpc`) are empty until a report exists. Hash the
raw cartridge bytes. Issue titles use `[NGP]` and `[NGPC]`; labels are
`sys:ngp` and `sys:ngpc`.
`snes` is the Super Nintendo / Super Famicom API key (library id
`nintendo.snes`). Use `[SNES]` in issue titles and the `sys:snes` label.
The compatibility endpoint starts empty. `tdo` (3DO Interactive Multiplayer;
library id `3do.tdo`) uses the raw Redump data-track SHA-1 as disc identity,
supports `ram` cheats validated against that SHA-1, and defers disc-image
patching until a disc patch format is added to the schema. Issue titles use
`[3DO]` and label `sys:tdo`.

The PC Engine family has four API keys: `pce` (PC Engine / TurboGrafx-16;
library id `nec.pce`), `sgx` (SuperGrafx; `nec.sgx`), `pcecd` (CD-ROM² and
TurboGrafx-CD; `nec.pcecd`) and `ldrom2` (LD-ROM²; `nec.ldrom2`). Issue titles
use `[PCE]`, `[SGX]`, `[PCE-CD]` and `[LD-ROM2]`; labels are `sys:pce`,
`sys:sgx`, `sys:pcecd` and `sys:ldrom2`. All four start empty. For `pce` and
`sgx`, hash the HuCard image without its 512-byte copier header and with
TurboGrafx-16 bit-swapped dumps restored to PC Engine bit order.

A `pcecd` disc is identified by the SHA-1 of its normalized program data, the
key the emulator computes (`nec.pcecd`). The input is the ASCII string
`TOP-PCECD-PROGRAM-v1` and its terminating zero byte, one byte with the track
count, then for each track in disc order: its number (one byte), its kind (one
byte, 0 audio and 1 data), its program sector count (little-endian 32-bit) and
its program sectors from INDEX 01. A data sector contributes its 2,048 user
bytes and an audio sector its 2,352 bytes of little-endian stereo PCM. Gaps,
subcode, raw sector framing and container metadata are excluded, so a CUE/BIN
set and a CHD of the same disc share one key. `crc32`, `md5` and `size_bytes`
may stay `pending`. Disc identity for `ldrom2` is not yet defined. `pcfx` (NEC PC-FX; library id
`nec.pcfx`) is a disc system too and starts empty until disc identity is defined.
Issue titles use `[PC-FX]` and label `sys:pcfx`.

`a2600` (Atari - 2600; library id `atari.2600`) uses `[A2600]` and `sys:a2600`.
Hash the raw cartridge bytes.

`gba` (Nintendo - Game Boy Advance; library id `nintendo.gba`) uses `[GBA]` and
`sys:gba`. Hash the raw cartridge bytes.

`jag` (Atari Jaguar, library id `atari.jaguar`) uses the SHA-1 of the
normalized No-Intro cartridge bytes. Use `[JAG]` and `sys:jag`.
`jagcd` (Atari Jaguar CD, library id `atari.jaguarcd`) uses
`[JAGCD]` and `sys:jagcd`. The Jaguar CD key is SHA-1 over
`TOP-JAGUARCD-REDUMP-v1` followed by a zero byte and, in disc track order,
each Redump BIN's byte count (unsigned 64-bit little-endian) and binary
SHA-1 (20 bytes). Exclude CUE metadata, subcode, and synthesized gaps.
The track hashes include pregap sectors stored in the BINs. The key is
only available after matching and restoring a reviewed session layout.
See [Jaguar metadata](metadata/README.md).

The systems in `RESERVED` in [export-compat.py](scripts/export-compat.py) are the
others that the app asks for. They use the app's own keys and stay empty until this
file says how to hash their games. The checks of a pull request compare this
repository with [the app's list](https://github.com/Tower-of-Power/topemu/blob/main/crates/top-families/database-systems.txt).
To add a system, put its key in `RESERVED` and in the `system` list of the four index
schemas, then run `python3 scripts/export-compat.py --format`, which writes the empty file.

A record may have optional fields. `issue_number` and `issue_url` are present only
when the game has an issue. `kind` says what the dump is, `note` is a short remark,
`catalogue` links where the identity was read, and `base` is the dump that a
modification was made from.

A game may have the optional field `names`: its names by region, each with the
source where it was read. It lets the emulator show the name of the release the
player chose. A reader that does not know the field can ignore it, so the schema
version stays 1. See [the format](CONTRIBUTING.md#the-record-of-a-dump).

Hash canonical cartridge bytes without an archive or copier header; normalize
interleaved formats first. The initial MD journals hash extracted `.md` bytes,
not the ZIP.

Invalid records fail the entire build and preserve the last deployed snapshot.
Generation is deterministic; `updated_at` is the date of the latest accepted
observation or approval, never the generation time.

The Action validates every pull request. On a push to `main` it also rebuilds all
systems, validates the three hosted catalogues, and publishes the records and the
listed assets as one atomic Pages artifact. It does not read issues. This is data
publication, not an emulator CI gate. There are no ROMs or emulator source here.
See [contributing](CONTRIBUTING.md).
