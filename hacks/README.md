# Hosted patches

`hacks/<system>/<base-sha1>/<hack-id>/hack.toml` plus hosted `.ips`, `.bps` or
`.ups` patch and optional PNG screenshots (at most five, native resolution).
Parsed TOML follows [schema](../schema/hack-v1.schema.json). Each hack has its own
public issue with `kind:hack`, including translations and recolors. Never upload
a patched ROM. If an author objects, remove the entry and patch; the owner handles
permissions. A permission note is required and must be reviewed before listing.
Patch files target at most 10 MiB; larger submissions require a storage/LFS review.
Patch downloads served by Pages must contain bytes, never Git LFS pointer text.

```toml
schema_version = 1
id = "example"
name = "Example hack"
author = "Author"
version = "1.0"
description = "What changes"
permission = "Licence or explicit redistribution permission"
game_issue = 122
issue_number = 123
screenshots = []
[patch]
file = "example.bps"
format = "bps"
sha1 = "0000000000000000000000000000000000000000"
[base]
sha1 = "0000000000000000000000000000000000000000"
crc32 = "00000000"
md5 = "00000000000000000000000000000000"
size_bytes = 1048576
[result]
sha1 = "1111111111111111111111111111111111111111"
crc32 = "11111111"
md5 = "11111111111111111111111111111111"
size_bytes = 1048576
```

The hashes are placeholders for documentation, never a real listed hack.
The app will verify base and result hashes and soft-patch in memory; app work is
not part of this scaffold. No source ROM bytes or private paths belong here.

`issue_number` is the issue of the hack and `game_issue` the one of the base game.
The app needs both numbers, also after the issues are closed. Both dumps need a
record in `compat/<system>.json`, and `result.sha1` has kind `hack`. A record with
an issue must have the same number. Hacks of
different dumps of one game share the `game_issue`.

## SNES patch declarations

Every SNES hack, translation, or recolor declares both fields at the top
level of its metadata:

- `base_hash` is the lowercase SHA-1 (40 digits) or SHA-256 (64 digits) of
  the exact input bytes the patch expects.
- `input_representation` is `"unheadered"` for linear ROM bytes without a
  copier header, or `"headered"` for a 512-byte copier header followed by
  the linear ROM bytes. Hash the header too when declaring `"headered"`.

Use `base.sha1` for the canonical game key in either case. For an
unheadered SHA-1 declaration it equals `base_hash`. IPS offsets are used
as authored, with no automatic 512-byte adjustment.

The [translation, Enhanced Colors, and Speed Hack entries](examples/snes.toml)
use placeholder hashes. They identify no real ROMs or patches and provide no
compatibility evidence. The export only reads the hosted directory layout.

For SNES issue submissions, give patch format, digest, and public source as
metadata. Keep patch files, ROMs and patched ROMs out of the report.
