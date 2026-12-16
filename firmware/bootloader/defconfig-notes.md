# U-Boot defconfig notes (RK3576)

Base defconfig and the options the recovery menu / flow need. **The RK3576 base
defconfig currently lives in Rockchip's U-Boot fork** (mainline support is
landing gradually). Board bring-up (SPL/DDR init, device tree, pin GPIOs) is
`[BOARD TBD]` and blocked on the RK3576 module pinout — these notes are for the
parts the menu depends on.

## Base
- Start from the nearest `rk3576_*_defconfig` (Rockchip U-Boot) and create a
  Portal-carrier board variant.

## Entry flow (hold-R1 gating) — audit fix #1
- Set the boot entry point to the recovery check:
  `CONFIG_BOOTCOMMAND="run check_recovery"` (or `CONFIG_PREBOOT`).
- `check_recovery` boots the default OS **silently** unless the recovery key is
  held (`gpio input ${recovery_gpio}`) or `${force_menu}=1`. Fill
  `recovery_gpio` + active level once the button/GPIO mapping is known.
- Only when the menu is actually entered does `bootmenu_delay` apply (set `-1`
  so it waits for input rather than re-arming a 10 s autoboot).

## Console + input (screen/buttons) — audit fix #2
As written, the menu is **UART-only** (serial console). That is the correct
**bring-up order** — debug over the debug-UART header first — but to show on the
Portal panel and take button presses you need:
| Config | Why |
|---|---|
| `CONFIG_DM_VIDEO=y`, `CONFIG_VIDEO_ROCKCHIP=y`, panel driver, `stdout=serial,vidconsole` | menu on the display (needs the panel brought up — `[DONOR]`) |
| `CONFIG_BUTTON=y`, `CONFIG_BUTTON_GPIO=y`, `CONFIG_CMD_BUTTON=y` (or adc/gpio-keys) | D-pad/buttons as menu input (needs the controls FPC mapping) |
Until the panel + controls are captured, menu I/O stays on UART by design.

## Environment (uEnv.txt not auto-loaded) — audit fix #3
- U-Boot does not scan a `uEnv.txt` from SPI NOR (no filesystem). Ship the
  `uEnv.txt` values as `CONFIG_EXTRA_ENV_SETTINGS` (compiled-in default env).
- For a persistent `ab_slot`: `CONFIG_ENV_IS_IN_SPI_FLASH=y` + `CONFIG_CMD_SAVEENV=y`.
- **WP-jumper conflict:** if the env is in the WP-protected SPI NOR region,
  `saveenv` fails while WP is engaged. Put the env in a non-WP region (eMMC) or
  accept a read-only env (ab_slot won't persist) when WP is on.

## A/B robustness (important) 
- Use `CONFIG_ANDROID_AB=y` + `CONFIG_CMD_AB_SELECT=y` and treat Android's
  **misc/BCB** partition as the slot source of truth — the menu toggle must
  reconcile with `ab_select`, not override it.
- Add retry-count + **corrupt-slot fallback** (boot the other slot after N
  failed tries) via the AB metadata, so a bad OS flash can't brick the device.

## Other required options
| Config | Why |
|---|---|
| `CONFIG_CMD_BOOTMENU=y`, `CONFIG_MENU=y` | the `bootmenu` command |
| `CONFIG_CMD_MMC=y`, `CONFIG_SUPPORT_EMMC_BOOT=y` | eMMC boot + A/B partitions |
| `CONFIG_CMD_SF=y`, `CONFIG_SPI_FLASH=y` | U-Boot + script resident in SPI NOR |
| `CONFIG_ANDROID_BOOT_IMAGE=y` | Android boot image (fix `boot_android` arg syntax here) |
| `CONFIG_CMD_FASTBOOT=y`, `CONFIG_FASTBOOT=y`, USB gadget | fastboot entry |
| `CONFIG_CMD_SYSBOOT=y`, `CONFIG_DISTRO_DEFAULTS=y` | Linux via extlinux |
| `CONFIG_CMD_POWEROFF=y` (+ PMIC) | "Power off" entry |

## Menu re-entry (minor)
Non-booting entries (`System info`, `Switch A/B slot`) re-invoke the menu, which
nests under hush. Depth stays tiny in practice; a board build can use a
menu-return config instead of the manual re-invoke if desired.

## Open items before this builds/flashes
- RK3576 module pinout → device tree + board defconfig.
- `recovery_gpio` pin + active level (hold-R1).
- SPI NOR part + boot mode (schematic: W25Q128-class) + env region vs WP.
- Correct `boot_android` syntax against the chosen U-Boot tree.
