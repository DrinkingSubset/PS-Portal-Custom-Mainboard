# U-Boot defconfig notes (RK3576)

Base defconfig and the options the recovery menu needs. **The RK3576 base
defconfig currently lives in Rockchip's U-Boot fork** (mainline support is
landing gradually); confirm which tree you build against once the module is in
hand. Board bring-up (SPL/DDR init, device tree) is `[BOARD TBD]` and blocked on
the RK3576 module pinout — these notes are for the parts the menu depends on.

## Base
- Start from the nearest `rk3576_*_defconfig` (Rockchip U-Boot) and create a
  board variant for the Portal carrier.

## Options the menu/recovery flow needs
| Config | Why |
|---|---|
| `CONFIG_CMD_BOOTMENU=y`, `CONFIG_MENU=y` | the `bootmenu` command used by `boot.cmd` |
| `CONFIG_AUTOBOOT_KEYED` / menu-on-keypress | hold a key at power-on to force the menu |
| `CONFIG_CMD_MMC=y`, `CONFIG_SUPPORT_EMMC_BOOT=y` | eMMC boot + A/B partitions |
| `CONFIG_CMD_SF=y`, `CONFIG_SPI_FLASH=y` | U-Boot + this script resident in **SPI NOR** |
| `CONFIG_ANDROID_BOOT_IMAGE=y`, `CONFIG_CMD_AB_SELECT=y` | Android boot image + A/B slot select |
| `CONFIG_CMD_FASTBOOT=y`, `CONFIG_FASTBOOT=y`, USB gadget (`CONFIG_USB_GADGET`, `CONFIG_USB_FUNCTION_FASTBOOT`) | "Fastboot / USB flash mode" entry |
| `CONFIG_CMD_SYSBOOT=y`, distro/extlinux (`CONFIG_DISTRO_DEFAULTS`) | Linux boot via `/extlinux/extlinux.conf` |
| `CONFIG_CMD_POWEROFF=y` (+ PMIC support) | "Power off" entry; depends on the board PMIC |
| `CONFIG_ENV_IS_IN_SPI_FLASH=y` (+ `CONFIG_CMD_SAVEENV`) | persist `ab_slot` / env across reboots |

## Env
- Ship `uEnv.txt` values as the default environment (or compile them in).
- Keep `bl_version` in the env in sync with `VERSION` (handled by
  `bump_version.sh`).

## Open items before this builds/flashes
- RK3576 module pinout → device tree + board defconfig (blocked on Seeed docs).
- SPI NOR part + boot mode confirmed (schematic: W25Q128-class).
- Confirm Android vs Linux-first as the default menu entry (entry 0).
