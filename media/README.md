# Hosted media

`media/<system>/<sha1>/media.json` describes hosted PNG files beside it.
System keys match compat exports (`md` is GEN). SHA-1 is the canonical cartridge
hash. At least one picture is required: `front` cover, `title` screen or one of
`screenshots` (0–5); `back` and `cart` are optional. Metadata: `schema_version = 1`, `source`, `permission`.
See [schema](../schema/media-v1.schema.json). Sources and permission notes must
be public and reviewed. Screenshots may be captured by our emulator at native
resolution, without filters or upscaling. This permission covers curated media;
ROMs, BIOS, disc images, dumps and arbitrary extracted assets remain prohibited.

PNG budget: front/back at most 1 MiB each, cart 512 KiB, title/screenshots 256 KiB
each; covers at most 1200×1800, cart 1200×1200, captures at most 512×512 and
native to the game mode. Record provenance; never inflate native captures.
Target at most 4 MiB per game. Reject files above these budgets rather than
silently reducing quality. Review Git LFS before 500 MiB of repository media or
any proposed asset above 10 MiB. LFS is not a Pages delivery mechanism: materialize
objects into the publication artifact, budget LFS bandwidth, and keep the total
Pages site below 1 GiB. If that cannot fit, use a separately hosted asset service
and version the index contract before changing URLs.

For Jaguar and Jaguar CD, a cover already published by an approved catalogue
can be referenced in `media/<system>/<sha1>/front.json` with
`schema_version`, `source`, `permission` and an external `front` URL.
See [the reference schema](../schema/cover-reference-v1.schema.json).
The media endpoint uses the same `{data, url}` structure. The exporter
publishes the metadata and the client retrieves the cover from its source.
