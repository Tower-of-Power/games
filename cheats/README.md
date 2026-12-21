# Cheats

One UTF-8 TOML file at `cheats/<system>/<sha1>.toml`, validated against the
canonical ROM hash. Parsed TOML must satisfy [schema](../schema/cheats-v1.schema.json).
Codes are strings; never execute metadata as code. `validated_sha1` on every
cheat must equal `rom.sha1`; validation records name a public test/evidence source.
Do not claim validation from a matching filename alone.

```toml
schema_version = 1
name = "Example cheats"
source = "Public source and validation evidence"
permission = "Licence or permission note"
[rom]
sha1 = "0000000000000000000000000000000000000000"
crc32 = "00000000"
md5 = "00000000000000000000000000000000"
size_bytes = 1048576
[[cheats]]
name = "Example (not a real code)"
type = "ram" # game-genie | par | ram
codes = ["000000:00"]
validated_sha1 = "0000000000000000000000000000000000000000"
evidence = "Public validation report"
```

The example is schematic and must never be published as a validated cheat.
RAM code byte/address semantics are system-specific; consumer support is a later
app phase. Disable cheats by default and record enabled codes in session state.

## SNES code formats

- **Game Genie** (`type = "game-genie"`) uses `XXXX-XXXX`. Its eight
  characters use a substitution alphabet (`DF4709156BC8A23E`) and encode
  a replacement byte and a permuted 24-bit address.
- **Pro Action Replay** (`type = "par"`) uses `BBAAAADD`. The first six
  hexadecimal digits give the 24-bit CPU address (`BB` is the bank and `AAAA`
  is the address within it). The last two give the replacement byte (`DD`).

Record each code as a separate string in `codes` and provide evidence for
the exact SNES ROM SHA-1.
