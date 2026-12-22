# Jaguar and Jaguar CD metadata

The library uses No-Intro's [Atari Jaguar DAT, as mirrored by Libretro][dat],
for cartridge identities. The default [EEPROM profile](jag/eeprom.json)
documents the Atari 128-byte PCB. The developer reference also lists larger
EEPROM parts. Add an override only once the part can be tied to the exact
cartridge dump. No title-specific exceptions are established here.

The [session catalogue](jagcd/session-layouts.json) records the original USA
pressings of [Battle Morph][battle] and [Myst][myst]. Track sizes and hashes
use the Redump DAT. The original CUE supplies file-relative indices. The
Redump disc pages supply session starts and inclusive end LBAs, which become
exclusive lead-outs in the catalogue. The two sources agree with the
[TopEmu media audit][audit]. The missing first-track pregaps have unknown
contents. These records describe the dumps and do not qualify BIOS boot.

The SHA-1-named files beside the profiles and layouts identify documented
keypad overlays. Labels name each overlay without reproducing its artwork.
The cartridge variants for Alien vs Predator and Doom share their respective
retail overlays. The retail Battle Morph pressing has one listed overlay.
Other overlay assignments and exact-hash cheat evidence are pending.

[dat]: https://github.com/libretro/libretro-database/blob/c6f7d24ccfaa0c5b39014ba2bce9fb67ef3ae7e7/metadat/no-intro/Atari%20-%20Jaguar.dat
[battle]: https://redump.info/disc/64385
[myst]: https://redump.info/disc/64389
[audit]: https://github.com/Tower-of-Power/topemu/issues/533#issuecomment-7927308833
