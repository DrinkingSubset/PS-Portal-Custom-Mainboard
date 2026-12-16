# Licensing

This project mixes **hardware**, **firmware/code**, and **documentation**, which
are best covered by different licenses. Each part is licensed as below. Full
license texts are in [`LICENSES/`](LICENSES/).

| Part of the project | What it covers | License | SPDX ID |
|---|---|---|---|
| **Hardware** | KiCad schematics, PCB, Gerbers, BOM, footprints, board design files (`*.kicad_*`, `*.net`, `bom.*`, placement/generation outputs) | CERN Open Hardware Licence v2 — Strongly Reciprocal | `CERN-OHL-S-2.0` |
| **Firmware** | Bootloader work (U-Boot board port, device trees) and anything derived from GPL'd upstream | GNU General Public License v2.0 only | `GPL-2.0-only` |
| **Standalone scripts / tooling** | Generator scripts and other original helper code that is **not** derived from GPL'd upstream (e.g. `generate_schematic.py`, `generate_pcb.py`) | MIT | `MIT` |
| **Documentation** | README, design docs, notes, images authored for this repo | Creative Commons Attribution 4.0 International | `CC-BY-4.0` |

The repository's root `LICENSE` file is the **hardware** license
(`CERN-OHL-S-2.0`), since the custom mainboard is the primary deliverable.

## Why this split

- **Hardware → CERN-OHL-S-2.0.** The standard, legally-vetted open-hardware
  license. "Strongly reciprocal" means anyone who makes or distributes a
  modified board must share their design changes back under the same license —
  keeping derivatives open, which fits the homebrew ethos.
- **Firmware → GPL-2.0-only.** Any U-Boot port inherits U-Boot's GPLv2, so
  firmware derived from it **must** be GPL-2.0-compatible. This is not optional.
- **Scripts → MIT.** Permissive, so the small generator/tooling scripts can be
  reused freely.
- **Docs → CC-BY-4.0.** Lets people reuse the documentation with attribution.

## Notes

- Third-party inputs keep their own licenses. In particular, **KiCad library
  symbols/footprints** carry KiCad's library license exception, and any vendor
  files, reference designs, or upstream firmware remain under their original
  terms — this project's licenses do not relicense them.
- Marking files per-license (e.g. SPDX headers / a REUSE `.reuse/dep5`) can be
  added later for machine-readable compliance; this file is the human-readable
  source of truth until then.
- Not legal advice. If precise license boundaries matter to you, confirm with
  the license texts in [`LICENSES/`](LICENSES/).
