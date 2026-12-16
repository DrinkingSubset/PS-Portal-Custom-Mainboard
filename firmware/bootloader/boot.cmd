# PS Portal Recovery — U-Boot boot / recovery menu ("recovery menu face")
#
# Compile: mkimage -A arm64 -O linux -T script -C none -n "PS Portal Recovery" -d boot.cmd boot.scr   (or ./build.sh)
#
# FLOW (locked design, fixed in v0.1.1): a normal power-on boots the default OS
# SILENTLY. The recovery menu appears ONLY when:
#   - the recovery key (hold-R1) is held at power-on, OR
#   - a one-shot ${force_menu} flag is set (failed boot, or OS "reboot to recovery").
# This matches the schematic note "Hold R1 = recovery".
#
# STATUS: pre-hardware scaffold. [BOARD TBD] marks bindings that need the RK3576
# board port + donor capture: recovery_gpio + active level, boot-target
# partitions/syntax, console device, env storage. The flow + menu logic is real.

# ---- defaults ----------------------------------------------------------------
# These are the DEFAULT ENVIRONMENT. On real hardware they are compiled in via
# CONFIG_EXTRA_ENV_SETTINGS (see uEnv.txt / defconfig-notes.md) — U-Boot does NOT
# scan a uEnv.txt from SPI NOR (no filesystem there). The `if test` guards let
# this script also run standalone for inspection.
if test "${bl_version}"    = ""; then setenv bl_version "0.1.1"; fi
if test "${bootmenu_delay}" = ""; then setenv bootmenu_delay "-1"; fi   # menu waits for input (it only shows on request)
if test "${ab_slot}"       = ""; then setenv ab_slot "a"; fi
if test "${emmc_dev}"      = ""; then setenv emmc_dev "0"; fi
if test "${sd_dev}"        = ""; then setenv sd_dev "1"; fi
if test "${scriptaddr}"    = ""; then setenv scriptaddr "0x00500000"; fi
if test "${recovery_gpio}" = ""; then setenv recovery_gpio "0"; fi       # [BOARD TBD] real pin + active level

# ---- boot targets ([BOARD TBD]: partitions + exact syntax at bring-up) --------
# NOTE: Rockchip boot_android argument syntax is approximate here and WILL need
# correcting against the chosen U-Boot tree + partition layout.
setenv boot_android  'echo "Booting Android (slot ${ab_slot})..."; boot_android mmc ${emmc_dev}'
setenv boot_linux    'echo "Booting Linux (eMMC)..."; sysboot mmc ${emmc_dev}:1 any ${scriptaddr} /extlinux/extlinux.conf'
setenv boot_sd       'echo "Booting from microSD..."; sysboot mmc ${sd_dev}:1 any ${scriptaddr} /extlinux/extlinux.conf'
setenv boot_recovery 'echo "Entering recovery..."; boot_android mmc ${emmc_dev} recovery'
setenv boot_default  'run boot_android'

# ---- menu --------------------------------------------------------------------
setenv bootmenu_0 "Boot Android (slot ${ab_slot})=run boot_android"
setenv bootmenu_1 "Boot Linux (eMMC)=run boot_linux"
setenv bootmenu_2 "Boot from microSD=run boot_sd"
setenv bootmenu_3 "Recovery (repair / reflash)=run boot_recovery"
setenv bootmenu_4 "Fastboot / USB flash mode=fastboot usb 0"
setenv bootmenu_5 "Switch A/B slot=run toggle_slot"
setenv bootmenu_6 "System info=run show_info"
setenv bootmenu_7 "Reboot=reset"
setenv bootmenu_8 "Power off=poweroff"

setenv show_menu 'echo; echo "=================================================="; echo "   PS Portal Recovery   v${bl_version}"; echo "                                 By DrinkingSubset"; echo "   active slot: ${ab_slot}"; echo "=================================================="; echo; bootmenu ${bootmenu_delay}'

# Non-booting entries re-show the menu. This re-invocation nests under hush;
# depth stays tiny in practice. A board build can instead use a menu config that
# returns to the menu natively (see defconfig-notes.md) to avoid the recursion.
# saveenv persists ab_slot — but only if the env is NOT on a write-protected
# region (WP jumper!); and the A/B slot's source of truth is Android's misc/BCB,
# so this toggle must be reconciled with ab_select, not trusted blindly.
setenv toggle_slot 'if test "${ab_slot}" = "a"; then setenv ab_slot b; else setenv ab_slot a; fi; saveenv; echo "Active slot -> ${ab_slot}  (reconcile with Android misc/ab_select)"; run show_menu'
setenv show_info   'echo; echo "Board : PS Portal custom mainboard (RK3576)"; echo "BL ver: ${bl_version}"; echo "Slot  : ${ab_slot}"; echo "eMMC  : mmc ${emmc_dev}   microSD: mmc ${sd_dev}"; run show_menu'

# ---- entry decision ----------------------------------------------------------
# The real flow: silent default boot unless recovery is requested. Set U-Boot's
# bootcmd (or CONFIG_PREBOOT) to `run check_recovery`.
setenv check_recovery 'if test "${force_menu}" = "1"; then setenv force_menu; run show_menu; else echo "Hold R1 for recovery menu..."; if gpio input ${recovery_gpio}; then run show_menu; else run boot_default; fi; fi'

# SCAFFOLD: until recovery_gpio + active level are known, we show the menu
# unconditionally so it stays inspectable. On real hardware, replace the line
# below with `run check_recovery`.
run show_menu
