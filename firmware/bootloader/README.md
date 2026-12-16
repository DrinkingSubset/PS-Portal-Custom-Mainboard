# PS Portal Recovery — open bootloader / recovery menu

The Portal carrier's **"BIOS":** an open **U-Boot**-based boot + recovery menu
(the "recovery menu face"), the spiritual successor to the
[PS Vita Recovery Menu](https://github.com/DrinkingSubset/PS-Vita-Recovery-Menu-Project)
— same idea (a menu you can always get back to), different platform (RK3576).

> ⚠️ **Status: pre-hardware scaffold.** The **flow + menu logic is real and
> board-independent**. The **board port** (SPL/DDR init, device tree, defconfig,
> GPIOs) and the boot targets' partitions/syntax are `[BOARD TBD]` — blocked on
> the RK3576 module pinout + donor capture. Nothing here flashes to a device yet.

## Boot flow (locked design — fixed in v0.1.1)

```
power on
  └─ bootcmd = run check_recovery
       ├─ hold-R1 held? ──┐ no  →  boot default OS SILENTLY (Android, active slot)
       │                  └ yes →  show recovery menu
       └─ force_menu=1?  ────────→  show recovery menu   (failed boot / "reboot to recovery")
```

A normal power-on boots straight to the OS with **no menu and no delay**. The
menu only appears on **hold-R1** or a one-shot `force_menu` flag — matching the
schematic's "Hold R1 = recovery".

Putting U-Boot **and this menu in SPI NOR** is deliberate: the menu survives an
eMMC wipe or a bad OS flash, so the device is always recoverable.

## Files

| File | What |
|---|---|
| `boot.cmd` | menu + flow source (compiles to `boot.scr`) |
| `uEnv.txt` | the **default environment** (compiled in; not auto-loaded — see below) |
| `build.sh` | `boot.cmd` → `boot.scr` via `mkimage` |
| `bump_version.sh` | bump the version one step (rolls at 9), updates `VERSION` + `uEnv.txt` |
| `VERSION` | current bootloader version |
| `defconfig-notes.md` | U-Boot defconfig + the CONFIGs the flow needs |

## Menu (v0.1.1)

`PS Portal Recovery  v<version>` / `By DrinkingSubset`, active slot in the header:

0. Boot Android (slot A/B)
1. Boot Linux (eMMC)
2. Boot from microSD
3. Recovery (repair / reflash)
4. Fastboot / USB flash mode
5. Switch A/B slot
6. System info
7. Reboot
8. Power off

## Audit fixes (v0.1.1)

From Muse's audit:
1. **hold-R1 gating** — default boot is now **silent**; the menu only shows on
   hold-R1 / `force_menu`. Set `bootcmd=run check_recovery`. (`recovery_gpio` +
   active level are `[BOARD TBD]`.)
2. **console/input** — the menu is **UART-only by design** until the panel is
   brought up; `defconfig-notes.md` lists the video-console + button-input
   CONFIGs to add once the display + controls are captured.
3. **env loading** — `uEnv.txt` is **not** auto-scanned (no filesystem in SPI
   NOR); it's the compiled-in default env (`CONFIG_EXTRA_ENV_SETTINGS`).
- Also noted: A/B must reconcile with Android **misc/ab_select** (+ corrupt-slot
  fallback), **WP jumper vs `saveenv`** conflict, `boot_android` syntax is a
  placeholder, and the minor menu-re-entry recursion — all documented in
  `defconfig-notes.md` for the board port.

## Build

```sh
./bump_version.sh     # bump before a build (Vita-style)
./build.sh            # needs mkimage (u-boot-tools) → boot.scr
```

## Versioning (carried over from the Vita Recovery Menu)

Bump by one every build; fields roll at 9 (`0.1.9 → 0.2.0 → …`). `bump_version.sh`
keeps `VERSION` and the menu header (`bl_version`) in sync. Now at **0.1.1**.

## Roadmap

- [x] Recovery menu logic + Vita-style versioning (board-independent)
- [x] Hold-R1 silent-default flow; env/role + A/B/WP caveats documented (v0.1.1)
- [ ] RK3576 board port: SPL/DDR init, device tree, defconfig, `recovery_gpio`
- [ ] Wire boot targets to real partitions + fix `boot_android` syntax
- [ ] SPI-NOR image layout + env region (vs WP) + flashing procedure
- [ ] A/B via misc/ab_select + corrupt-slot fallback
- [ ] Video console + button input (on-screen menu) once the display is up
- [ ] **Graphical menu** (splash + framebuffer UI); text menu stays the fallback
