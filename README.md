# PS Portal Custom Mainboard

![status](https://img.shields.io/badge/status-early%20design-orange)
![hardware license](https://img.shields.io/badge/hardware-CERN--OHL--S--2.0-blue)
![SoC](https://img.shields.io/badge/SoC-RK3576-informational)

An open-hardware replacement mainboard that turns a **PlayStation Portal** into a
**standalone PSP-class emulation handheld** — reusing its screen, controls,
battery, antennas, and shell. The only part replaced is the locked Snapdragon
mainboard, swapped for a custom carrier board built around a **Rockchip RK3576**
system-on-module running an open OS.

> ⚠️ **Status: early design / research phase.** No working board exists yet. This
> repo is the design, reverse-engineering, and documentation effort. The board
> outline and all Portal-specific connector pinouts are unmeasured placeholders
> (`[DONOR]`) until a physical unit is captured. **Don't fab this yet.**

## Why

The Portal is great hardware — an 8" 1080p screen and full DualSense-style
controls — welded shut by Sony to do one thing (PS5 Remote Play). Off-the-shelf
emulation handhelds exist, but none of them *is* a Portal. So instead of fighting
the locked firmware, this project replaces the computer inside the body you
already like.

## What it does

- Drop-in custom mainboard shaped to the stock Portal board, mating the original
  display, controls, battery, and antenna connectors.
- **RK3576** SoM (8 GB RAM, eMMC on module) — ample for PSP and below, low enough
  power to stay **passively cooled** (fanless, like the PSP/Vita).
- Open **U-Boot "BIOS"** with a boot-picker to load **Android or Linux**.
- **PPSSPP** + an **XMB-style launcher** as the default experience.
- User-accessible **microSD** cutout for an expandable game library.

## Scope

- **In scope:** PSP (PPSSPP) and earlier systems (PS1, N64, DS, Dreamcast, arcade…).
- **Out of scope:** PS Vita, GameCube/Wii, PS2 — these need a stronger GPU than the
  target chip and aren't goals here.

## Reused vs. replaced

| Reused (stays intact) | Replaced |
|---|---|
| Shell / chassis | Mainboard (Snapdragon → RK3576 SoM) |
| 8" MIPI-DSI display | Bootloader / OS (locked → open) |
| Controls, rumble | — |
| Battery, antennas, USB-C/audio | — |

## Roadmap

- [x] Firmware decryption path (DWCP PUP, public keys)
- [x] Architecture, power, and I/O design brief
- [x] Starter schematic (9 sheets) + placeholder placement for 3D viewing
- [ ] **Donor capture** — scan the physical board; map exact outline, connector
      pinouts, display MIPI init, battery/antenna details (gated here)
- [ ] Bench bring-up of the stock panel + controls on an RK3576 dev board
- [ ] Real MPNs + footprints → ERC → PCB layout → Gerber/BOM/CPL for PCBWay
- [ ] U-Boot board port + multiboot + emulation frontend

## Licensing

This repo mixes hardware, firmware, and docs under different licenses — see
[`LICENSING.md`](LICENSING.md). In short: hardware is **CERN-OHL-S-2.0**,
firmware is **GPL-2.0-only**, standalone scripts are **MIT**, docs are
**CC-BY-4.0**. Full texts in [`LICENSES/`](LICENSES/).

## Disclaimer

Independent homebrew hardware project for devices you own. **Not affiliated with,
endorsed by, or associated with Sony Interactive Entertainment.** "PlayStation",
"Portal", "PSP", and related marks belong to their respective owners. No
copyrighted games or firmware are distributed here — bring your own legally
dumped content. Hardware modification carries risk (including bricking or
damage); proceed at your own risk.

---

## Developer & build notes — KiCad schematic (starter, pre-donor)

Started 2026-12-16 for Jose Juan Paulino. **Board outline/shape and all
Portal-specific connector specs/pinouts are [DONOR] — measure from the
physical unit, do not invent.** All parts are ordered via PCBWay BOM
turnkey; Jose buys no components individually.

### Toolchain
- KiCad **7.0.11** installed on the VM via apt (Ubuntu 24.04 noble universe,
  `kicad` + `kicad-libraries`, `--no-install-recommends`). Note: apt mirrors
  azure/cogent hung; sources switched to archive.ubuntu.com.
- Project generated programmatically (`generate_schematic.py`, kept here for
  regeneration) embedding real KiCad library symbols; files are standard
  KiCad 7 s-expressions and open in KiCad 7/8/9.
- Open `portal-carrier.kicad_pro` in KiCad.

### Sheets (root + 8 hierarchical)
| Sheet | Contents |
|---|---|
| `portal-carrier.kicad_sch` | Root: project notes + 8 sheet blocks |
| `01_power` | USB-C receptacle (real symbol), CC 5.1k Rd ×2, USB PD sink controller block (HUSB238/CYPD3177-class), USB ESD block, BQ25-class charger/power-path block, BQ27-class fuel-gauge block, battery connector [DONOR], **5V BOOST** + 3.3V/1.8V buck blocks, 100nF+10uF decoupling per rail |
| `02_som` | RK3576 module block (8GB RAM, 64–128GB eMMC, Wi-Fi 6 on module; 2×100-pin B2B pinout TBD from module docs), decoupling, reset RC, SPI NOR (real W25Q32JVSS symbol, W25Q128-class value, SOIC-8) + 10k pull-ups + WP jumper + 8-pin programming header |
| `03_display` | Display FPC [DONOR], MIPI-DSI CLK+D0–D3 ± labels, backlight CC boost block + PWM, panel rail block, touch I2C 4.7k pull-ups |
| `04_controls` | Controls FPC [DONOR] with 16 button nets, 16-bit I2C GPIO expander block (PCA9535/TCA9535-class), 8-ch ADC block (6 used: 4 stick axes + 2 triggers), DRV8833-class motor driver block, motor bulk caps |
| `05_storage` | microSD push-push socket block (no KiCad 7 library symbol; pin assignment TBD vs chosen socket), 22Ω series ×6, ESD block, card-detect 10k pull-up |
| `06_audio` | I2S codec block, headphone amp block, 3.5mm jack (real AudioJack3 symbol), speaker amp blocks + stock speakers [DONOR] |
| `07_rf` | Stock antenna socket/keep-out planning ×3 — ANT0-Top/ANT1-Left/ANT2-Right ZXX20B8, photo-confirmed 2026-12-16 [DONOR feed/assignment/X/Y]; spring-contact pad map is a blocking capture — mechanical only, **no RF nets on carrier** (module U.FL → stock cables directly) |
| `08_io_misc` | Debug UART 4-pin header, status LEDs ×3 + 1k resistors, PWR/VOL button inputs + 10k pull-ups, test points |

Cross-sheet nets use global labels with skeleton net names (VBUS, VSYS, VBAT,
VDD_5V/3V3/1V8, MIPI_DSI_*, SD_*, I2S_*, CTRL_BTN_1..16, GPIO_INT, PD_STAT, UART_*, …).

### Real vs placeholder
- **Real KiCad symbols:** USB-C receptacle, SPI NOR (W25Q32JVSS), resistors,
  capacitors, LEDs, pin headers, audio jack.
- **Custom block symbols (PortalBlocks):** everything with TBD MPN or [DONOR]
  interface — charger, fuel gauge, regulators, SoM, display/controls FPCs,
  ADC, motor driver, codec/amps, ESD arrays, microSD socket, antenna sockets.
  Their pin names are functional placeholders, **not** vendor pinouts.
- Starter values (5.1k CC, 4.7k I2C, 10k pull-ups, 1k LED, 22Ω SD series,
  100nF+10uF decoupling) are typical starting points — verify vs datasheets.

### Validation (2026-12-16)
- `kicad-cli sch export pdf` — OK, no warnings (9 pages: root + 8 sheets)
  → `portal-carrier-schematic.pdf`
- `kicad-cli sch export netlist` — OK → `portal-carrier.net`
  (116 nets, 79 components after review fixes; only single-node nets are
  USB_SBU1/SBU2, expected unused)
- `kicad-cli sch export python-bom` — OK → `bom.xml`, plus `bom.csv`
- ERC: KiCad 7.0's kicad-cli has no `sch erc` subcommand (added in KiCad 8),
  so ERC was not run headless; run ERC in the KiCad GUI. Expect warnings for
  placeholder block pins / power-pin types until real MPNs are captured.

### Review-fix changelog (2026-12-16, SCHEMATIC-REVIEW-2026-12-16.md)
Applied fixes 1, 2, 3, 4, 7 + notes for 6, 8 (item 5 already decided:
RK3576 locked, Vita3K dropped 2026-12-15 — chip unchanged).
1. **01_power:** VDD_5V regulator → **BOOST converter** block (1S VSYS
   up to 4.45V → 5V, ~3A class; see photo update below), feeding motor driver, speaker amps,
   backlight-boost input, possibly SoM. 3.3V/1.8V renamed bucks.
   Charger OTG_5V pin removed (would have fought the boost output).
2. **04_controls:** buttons expanded CTRL_BTN_1..16 into a new **16-bit I2C
   GPIO expander** block (PCA9535/TCA9535-class, TBD MPN, GPIO_INT → SoM);
   4 discrete button pull-ups removed (expander internal pull-ups).
   [DONOR] confirm raw buttons vs encoded I2C/matrix on FPC.
3. **04_controls:** ADC → **8-channel class** block, 6 channels used
   (4 stick axes + TRIG_L/R now have an ADC home; TRIG pins removed from SoM).
4. **01_power:** added **USB PD sink controller** block
   (HUSB238/CYPD3177-class, TBD MPN) on CC1/CC2 + VBUS, PD_STAT → SoM.
   Without it, 5.1k Rd = Type-C 5V/3A 15W only; Jose decides if 15W is enough.
6. **02_som note:** Seeed reComputer RK3576 module verified to exist —
   SKU 100076682 (8/64), 55×40mm, 2×100-pin B2B; published pinout still
   to obtain before layout.
7. **02_som + 07_rf:** RF_ANT1/2 carrier nets **removed**. Wi-Fi RF path is
   module U.FL → stock antenna cables directly; nothing RF crosses the B2B.
   07_rf is now socket/keep-out planning only (shield/ground pins, no RF net).
8. **02_som note:** module input voltage spec TBD — VSYS_IN from VSYS is a
   placeholder; if module wants regulated 5V, VDD_5V boost feeds SoM (~3A).
Validation after fixes: PDF export OK (9 pages), netlist OK
(116 nets, 79 components; single-node nets only USB_SBU1/SBU2, expected),
BOM re-exported (bom.xml + bom.csv).

### Photo update (2026-12-16, Jose's teardown screenshots)
- Battery is a **high-voltage 1S cell**: Sony SNYGGV3, typ 4370 mAh/16.9 Wh,
  nominal 3.87 V, **charge cutoff 4.45 V**. Schematic power notes corrected
  from 3.0–4.2 V: charger MPN must support programmable 4.45 V charge (not
  fixed 4.2 V), fuel gauge needs an HV-cell profile, all VSYS loads must
  tolerate up to 4.45 V. Stock input label is 5 V ⎓ 3 A (15 W class).
- **Three** stock antennas (ANT0-Top, ANT1-Left, ANT2-Right, ZXX20B8), not
  two. Do not assume all three are Wi-Fi feeds — assignment is [DONOR].
- Spring/pressure contact pads are everywhere; carrier must replicate them
  at exact X/Y. Contact map added to blocking donor captures.
- Applied to `generate_schematic.py`, `01_power.kicad_sch`, `07_rf.kicad_sch`
  (07_rf third antenna block lands on next regeneration). PDF/netlist/BOM
  not yet re-exported — KiCad was not present in the VM that morning and
  the apt reinstall hung; re-export on next KiCad session.

### Next steps
1. Donor arrives → capture blocking measurements (outline, connectors,
   display, controls, battery, antennas, microSD edge, z-height).
2. Get RK3576 module pinout doc (Seeed lead) → replace SoM block pins with
   real B2B connector symbols/pinout; confirm SPI NOR boot pins, Wi-Fi
   antenna connector variant vs stock antennas, charging/fuel-gauge split.
3. Choose exact MPNs (charger, fuel gauge, regulators, codec, amps, ESD,
   sockets) → replace blocks with real symbols + footprints; BOM gets MPNs
   for PCBWay turnkey sourcing.
4. Run ERC in GUI, fix, then PCB layout (outline from donor scan), impedance
   stackup (MIPI 90–100Ω diff, USB 90Ω diff, RF 50Ω), Gerber/BOM/CPL export
   for PCBWay. Nothing ordered without Jose's explicit go-ahead.

### MPN + footprint pass (2026-12-16)
Jose has KiCad 10.0 on his MacBook; we do design here and send updated zips
(`~/workspace/your_files/portal-carrier-kicad.zip`). KiCad 7 files migrate on
open in KiCad 10 (accept + save).

**Footprints:** all generic passives now **0603** (21 R, 13 C, 3 LED) for
hand-rework friendliness; motor bulk cap stays 0805. USB-C =
`Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12`, SPI NOR SOIC-8, pin
headers 2.54mm, audio jack CUI SJ-3523-SMT footprint, microSD Hirose
DM3AT footprint. ~54 footprint assignments total. Block parts got package
footprints where the MPN choice is solid (below); their pinouts are still
functional placeholders, NOT vendor pinouts — real symbols at capture.

**Proposed MPNs** (in schematic Value + MPN fields; all via PCBWay BOM,
prefer LCSC-class sourcing):
| Function | MPN | Why / datasheet-check notes |
|---|---|---|
| SPI NOR 16MB | W25Q128JVSIQ | SOIC-8, ubiquitous, LCSC stock; verify RK3576 SPI boot voltage/mode |
| USB-C receptacle | TYPE-C-31-M-12 (HRO) | 16P USB2.0, LCSC staple, KiCad footprint exists; stock position [DONOR] |
| PD sink ctrl | HUSB238A-BB001-QN16R | Beats CYPD3177: autonomous GPIO mode (2 resistors set V/I) + I2C, QFN-16 3x3, LCSC C24833806; CYPD3177 = QFN-24, historically stock-outs. Cap request ≤12V to suit BQ25895 input; exact VSET/ISET TBD |
| Charger/power-path | BQ25895RTWR | VREG programmable 3.84–4.608V in 16mV steps → 4.45V HV cell OK; NVDC power path, 3.9–14V in, I2C. Watchdog: firmware must service or charge params revert. Inductor 2.2uH class per datasheet |
| Fuel gauge | BQ27220YZFR (candidate) | CEDV + custom chemistry params via TI GAUGEPARCAL for 4.45V cell — BQ27441-G1B only profiles to 4.35V, so NOT that. Risk: 9-ball DSBGA assembly + profile generation effort; fallback MAX17055-class. Sense resistor 10mΩ |
| 5V boost ~3A | TPS61088RHLR | 2.7–12V in, 10A switch, sync boost, single-cell proven; set current limit via resistor, thermal check at 3A out |
| 3.3V / 1.8V bucks | TPS62826DMQR ×2 | 2.4–5.5V in (covers VSYS to 4.45V), 3A, 4uA Iq, 470nH inductor. 1.5x1.5 QFN — PCBWay fine, hand-rework hard |
| GPIO expander 16b | TCA9535PWR | TSSOP-24 (rework-friendly), internal pull-ups, INT; PCA9535 pin-compatible alt |
| ADC 8-ch | TLA2528IRTER | 8-ch 12-bit I2C SAR, 3x3 QFN, averaging; spare 2 ch = adaptive-trigger feedback |
| Motor driver | DRV8833PWPR | Dual H-bridge TSSOP-16, 2.7–10.8V, LCSC staple; rumble current [DONOR] |
| Codec + HP amp | ES8388 | I2C+I2S, built-in 40mW HP amp (ext HP amp likely unnecessary), LCSC C365736 ~$0.56; needs MCLK — confirm module I2S MCLK pin; Linux/Android driver work TBD |
| Speaker amps | PAM8403DR ×2 | 3W class-D SOIC-16, LCSC staple; gain/filter vs stock speaker spec [DONOR]; alt MAX98357A (I2S direct) if codec path changes |
| microSD socket | DM3AT-SF-PEJM5 | Push-push, card-detect switch, 1.68mm height, LCSC C114218; edge/cutout [DONOR] |
| ESD USB | USBLC6-2SC6 | Low-cap SOT-23-6, LCSC staple |
| ESD microSD | TPD4E05U06DQAR ×2 | 4-ch low-cap; 6 SD lines need 2 parts |
| Audio jack | SJ-3523-SMT (candidate) | Verify pad mapping + stock position [DONOR] before layout |
Passives: generic 0603 (PCBWay sources by value; specify 1% resistors,
X7R caps, voltage ratings at BOM freeze). Still TBD: backlight boost driver
(panel V/I [DONOR]), panel rail, SoM B2B connectors (module pinout),
display/controls FPCs + battery connector [DONOR], antenna feed [DONOR].

**Validation this pass:** regenerated via `generate_schematic.py`;
`kicad-cli` 7.0.11 (already present in VM) PDF/netlist/BOM exports OK —
116 nets, 80 components (3rd antenna block now in). bom.csv regenerated
with MPN column.

### Starter PCB layout for 3D viewing (2026-12-16)
`portal-carrier.kicad_pcb` created via pcbnew Python API (`generate_pcb.py`)
so Jose can open the PCB editor in KiCad 10 and press **Alt+3** for the 3D
viewer. **This is a placement/3D starter, NOT a manufacturable board:**
- **PLACEHOLDER outline 220×50 mm** (~photo aspect 4.4:1) with silkscreen
  "PLACEHOLDER OUTLINE - NOT FINAL - DONOR MEASUREMENTS REQUIRED".
  These are NOT real Portal dimensions — do not quote or design around them.
- **65 footprints placed**, grouped per placement concept: RK3576 SoM as a
  55×40 mm silkscreen rectangle center (B2B footprint TBD), power cluster
  right (USB-C at edge, PD ctrl, charger, boost, bucks, fuel gauge), SPI NOR
  + programming header + WP jumper left of SoM, controls left (GPIO expander,
  ADC, motor driver), audio (codec, speaker amps, 3.5mm jack), microSD at
  bottom edge, debug UART header, LEDs, test points, passives in rows.
  Display/controls FPCs and antennas are silkscreen zones [DONOR].
- Representative package footprints used where none was assigned yet
  (boost/bucks/ESD/fuel gauge/WP jumper) — package-class only, pinouts TBD.
- **59 of 65 footprints reference standard KiCad 3D models**, so bodies show
  in the 3D viewer (models resolve from Jose's KiCad 10 install; the VM has
  no 3dmodels package). Test-point pads have no 3D body, as expected.
- **No routing, no pours, no nets assigned** (ratsnest only after a future
  schematic update). Real layout waits for donor outline/connector capture.
- Validated: pcbnew reload OK (65 footprints, bbox 220×50 mm placeholder),
  top-view PDF/SVG exported (`portal-carrier-pcb-top.pdf/.svg`).

### Connector positions estimated from photos (2026-12-16)
Per Jose: connectors must sit at correct/estimated positions from his photos.
Placement revised in `generate_pcb.py` — **proportional estimates on the
220×50 placeholder outline, NOT measurements**; every item labeled
"est. [DONOR]" and silkscreen adds "connector positions ESTIMATED FROM
PHOTOS - [DONOR] verify":
- **3 FPC/ZIF placeholders at each end** mirroring front photo (2 stacked at
  edge + 1 inner lower): J20/J21/J22 left (controls end, +J6 controls FPC
  inner-top), J23/J24/J25 right (display end, +J5 display FPC inner-top).
  Generic Hirose FH12 package-class footprints — type/pitch/pins [DONOR].
- **2 fine-pitch B2B placeholders near center** (J26 vertical, J27
  horizontal below it, left of SoM block as in photo).
- **Mounting ring holes** H1/H2 near ends top (photo plated rings).
- **Battery connector** J2 at top edge left-of-center (orange flex in
  teardown).
- **Antenna feed zones** ANT1-Left / ANT0-Top / ANT2-Right with U.FL-class
  placeholders J10/J9/J11 at estimated spots; assignment [DONOR].
- **Spring/grounding contact pad rows** along both long edges, labeled
  "contact map [DONOR]".
- 81 footprints placed (73 with 3D model refs); pcbnew reload OK;
  top PDF/SVG/PNG re-exported. Still no routing; outline/positions remain
  placeholder until donor capture.
