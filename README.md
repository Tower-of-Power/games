# Tower of Power game compatibility

Public compatibility reports and SHA-1-keyed JSON for Tower of Power. One issue
per distinct game/dump family; exact editions can behave differently. All data,
documentation and tooling in this repository are MIT licensed.

**Never attach ROMs or BIOS.** Do not upload disc images, dumps, extracted assets,
raw logs, captures, private paths or links to private reports. Publish catalogue
titles, checksums, file sizes and concise observations only.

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
`state:intro` only with an actual title/Start check. AI may claim playable/perfect
only with recorded evidence of a full playthrough. Image/audio detection and
`auto:runs` alone never prove playability.

`tested-by:ai` and `tested-by:human` may coexist. They identify who tested; they
are not claims of perfection. Every report states version/commit, fields or
progress, configuration and observed evidence. The initial `fec6b405` sweep is
stale; newer fixes may already resolve its failures. Raw source classes such as
`hypotheses` remain in comments/JSON; labels summarize only the latest sweep.
Human states and reports are preserved when automated observations are updated.

## Report a result

Search by full SHA-1 and catalogue title. Comment on the canonical issue with
[the test report template](templates/test-report.md), or open **Game entry** if
missing. The assisted **Test report** form is an intake issue requiring the
canonical issue number; maintainers incorporate it and close the duplicate intake.

For **each dump**, include **CRC32, MD5, SHA-1 and file size in bytes**. If unavailable,
write **pending** and a TODO; never guess or mass-download to complete metadata.
Include emulator version/full commit, OS, configuration, reproduction, observed
progress and expected result. The initial journals retained SHA-1 only; their
CRC32, MD5 and size are explicitly pending.

Hacks, recolors, translations and other modifications **always get their own
issue**, tagged `kind:hack` (or `kind:homebrew`/`kind:aftermarket` as appropriate).
Never reuse the original game's thread. Within the same unmodified family, list
the good dump hashes and explicitly note a known bad dump as bad; do not silently
treat it as an equivalent good edition. Do not group by base title alone.

## Labels

The complete approved taxonomy, with group-consistent colors, lives in
[config/labels.json](config/labels.json). `sys:*` identifies hardware; `state:*`
records evidenced progress; `tested-by:*` identifies testers; `kind:*`, `region:*`,
`feat:*` and `issue:*` describe known metadata. Features are added only with
evidence. Unknown region has no region label, rather than a guessed value.
`sys:full-tower` means games using the full cartridge-based hardware stack.

Latest sweep labels: `auto:runs`, `auto:stuck-boot`, `auto:no-picture`, `auto:black`,
`auto:vdp-stop`, `auto:load-error`, `auto:needs-board`. `ok` and `hypotheses` map to
`auto:runs`; a skipped run has no result label. Raw automatic results never
replace a human state.

## Public JSON v1

Stable endpoint: `https://tower-of-power.github.io/game-compatibility/compat/<system>.json`.
[MD JSON](https://tower-of-power.github.io/game-compatibility/compat/md.json).
Each file contains `schema_version: 1`, `system`, and `games` keyed by lowercase,
40-character SHA-1. [Contract](schema/compat-v1.schema.json).
The historical API key `md` maps to label `sys:gen`; other keys match their `sys:`
suffix. All eleven hardware profiles have an endpoint. Disc identity is not yet
defined, so `mcd`, `32x-cd` and `mega-ld` remain empty.

Hash canonical cartridge bytes without an archive or copier header; normalize
interleaved formats first. The initial MD journals hash extracted `.md` bytes,
not the ZIP. A canonical issue contains a `top-identity-v1` JSON block from an
explicitly trusted identity author. Human approval lives per hash in reviewed
`config/trust.json` records, so labels alone do not approve other revisions.
AI evidence is accepted only from authorized comment authors, never just a marker.

Closed canonical issues remain in JSON. Structured `duplicate_of` points to a
canonical issue and excludes a duplicate. Invalid metadata fails the entire
build and preserves the last deployed snapshot. Generation is deterministic;
`updated_at` comes from accepted observation/approval dates and issue creation,
never generation time or unrelated discussion edits.

The Action rebuilds all systems on issue/comment events and daily, then publishes
one Pages artifact. This is data publication, not an emulator CI gate. There is
no game content or emulator source here. See [contributing](CONTRIBUTING.md).

## Resumo em português

Uma issue por família de jogo/dump; hacks, traduções e recolorações sempre têm
issue própria. Informe CRC32, MD5, SHA-1 e tamanho por dump; ausentes ficam
`pending` com TODO. IA só marca o progresso comprovado: este sweep sem conferir
título/Start chega no máximo a `loads`, e falhas de boot são `nothing`.
Playable/perfect exigem uma partida completa com evidência gravada. Nunca anexe
ROMs ou BIOS, discos, dumps ou assets. Dados e ferramentas sob licença MIT.
