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
