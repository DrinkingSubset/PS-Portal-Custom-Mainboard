# PS Portal Recovery — open bootloader / recovery menu

The Portal carrier's **"BIOS":** an open **U-Boot**-based boot + recovery menu
(the "recovery menu face"), the spiritual successor to the
[PS Vita Recovery Menu](https://github.com/DrinkingSubset/PS-Vita-Recovery-Menu-Project)
— same idea (a menu you can always get back to), different platform (RK3576).

> ⚠️ **Status: pre-hardware scaffold.** The **menu logic is real and
> board-independent** and can be built now. The **board port** (SPL/DDR init,
> device tree, defconfig) and the boot targets' partition/device numbers are
> `[BOARD TBD]` — blocked on the RK3576 module pinout + donor capture. Nothing
> here flashes to a device yet.

## Boot chain (RK3576)

```
BootROM
  └─ TPL/SPL        DRAM init, from SPI NOR            [BOARD TBD]
      └─ U-Boot proper (in SPI NOR)
          └─ boot.scr  ← THIS recovery/boot menu      ← what we build here
              ├─ Boot Android (slot A / B)   eMMC
              ├─ Boot Linux                  eMMC / microSD
              ├─ Recovery                    eMMC
              └─ Fastboot / USB flash
```

Putting U-Boot **and this menu in SPI NOR** is deliberate: the recovery menu
survives an eMMC wipe or a bad OS flash, so the device is always recoverable —
exactly what a recovery menu is for.

## Files

| File | What |
|---|---|
| `boot.cmd` | the menu source (compiles to `boot.scr`) — menu entries + boot targets |
| `uEnv.txt` | env defaults the menu reads (version, delay, active slot, devices) |
| `build.sh` | `boot.cmd` → `boot.scr` via `mkimage` |
| `bump_version.sh` | bump the version one step (rolls at 9), updates `VERSION` + `uEnv.txt` |
| `VERSION` | current bootloader version |
| `defconfig-notes.md` | which U-Boot defconfig + CONFIG options the menu needs |

## Menu (v0.1.0)

Shown as `PS Portal Recovery  v<version>` / `By DrinkingSubset`, active slot in
the header:

0. Boot Android (slot A/B)
1. Boot Linux (eMMC)
2. Boot from microSD
3. Recovery (repair / reflash)
4. Fastboot / USB flash mode
5. Switch A/B slot
6. System info
7. Reboot
8. Power off

Hold a key at power-on to force the menu; otherwise it auto-boots entry 0 after
`bootmenu_delay` seconds (set `bootmenu_delay=-1` to always wait).

## Build

```sh
./bump_version.sh     # optional: bump before a build (Vita-style)
./build.sh            # needs mkimage (u-boot-tools) → produces boot.scr
```

Then place `boot.scr` where U-Boot scans it (boot partition / a small FAT in
SPI NOR), per the board port.

## Versioning (carried over from the Vita Recovery Menu)

- Bump by one every build; fields roll at 9 (`0.1.9 → 0.2.0 → … → 0.9.9 →
  1.0.0`). `bump_version.sh` does it and keeps `VERSION` and the menu header
  (`bl_version`) in sync.
- Starting at **0.1.0** (pre-hardware). First on-device build becomes the first
  "real" tag once the board boots.

## Roadmap

- [x] Recovery menu logic + version scheme (text `bootmenu`, board-independent)
- [ ] RK3576 board port: SPL/DDR init, device tree, defconfig (needs module pinout)
- [ ] Wire boot targets to real partitions (A/B, recovery, Linux) after capture
- [ ] SPI-NOR image layout + flashing procedure
- [ ] **Graphical menu** (splash + framebuffer UI) once the display is brought up
      — the text menu is the fallback and the bring-up/debug path
