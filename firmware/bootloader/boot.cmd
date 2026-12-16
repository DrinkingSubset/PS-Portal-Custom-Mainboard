# PS Portal Recovery — U-Boot boot / recovery menu ("recovery menu face")
#
# Source for the boot script. Compile to boot.scr with:
#   mkimage -A arm64 -O linux -T script -C none -n "PS Portal Recovery" -d boot.cmd boot.scr
# (or run ./build.sh)
#
# STATUS: pre-hardware scaffold. Device/partition numbers and the boot targets
# below are PLACEHOLDERS marked [BOARD TBD] — wire them to real partitions once
# the RK3576 board port + donor capture are done. The MENU LOGIC is real and
# board-independent; only the boot targets need finishing.
#
# This script is meant to live in SPI NOR alongside U-Boot so the menu survives
# an eMMC wipe (that's the whole point of a recovery menu). See README.md.

# ---- defaults (overridable via uEnv.txt or saved env) ----
if test "${bl_version}" = ""; then setenv bl_version "0.1.0"; fi
if test "${bootmenu_delay}" = ""; then setenv bootmenu_delay "10"; fi
if test "${ab_slot}" = ""; then setenv ab_slot "a"; fi
if test "${emmc_dev}" = ""; then setenv emmc_dev "0"; fi
if test "${sd_dev}" = ""; then setenv sd_dev "1"; fi
if test "${scriptaddr}" = ""; then setenv scriptaddr "0x00500000"; fi

# ---- banner ----
echo
echo "=================================================="
echo "   PS Portal Recovery   v${bl_version}"
echo "                                 By DrinkingSubset"
echo "   active slot: ${ab_slot}"
echo "=================================================="
echo

# ---- boot targets ([BOARD TBD]: wire to real partitions after bring-up) ----
# Android A/B: needs CONFIG_ANDROID_BOOT_IMAGE + Rockchip boot_android/ab_select.
setenv boot_android 'echo "Booting Android (slot ${ab_slot})..."; boot_android mmc ${emmc_dev}#boot_${ab_slot}'
# Linux via distro/extlinux on eMMC and microSD.
setenv boot_linux 'echo "Booting Linux (eMMC)..."; sysboot mmc ${emmc_dev}:1 any ${scriptaddr} /extlinux/extlinux.conf'
setenv boot_sd 'echo "Booting from microSD..."; sysboot mmc ${sd_dev}:1 any ${scriptaddr} /extlinux/extlinux.conf'
# Recovery image (repair / reflash).
setenv boot_recovery 'echo "Entering recovery (slot ${ab_slot})..."; boot_android mmc ${emmc_dev}#recovery'
# Toggle active A/B slot and persist.
setenv toggle_slot 'if test "${ab_slot}" = "a"; then setenv ab_slot b; else setenv ab_slot a; fi; saveenv; echo "Active slot -> ${ab_slot}"; bootmenu ${bootmenu_delay}'
# System info, then back to the menu.
setenv show_info 'echo; echo "Board : PS Portal custom mainboard (RK3576)"; echo "BL ver: ${bl_version}"; echo "Slot  : ${ab_slot}"; echo "eMMC  : mmc ${emmc_dev}   microSD: mmc ${sd_dev}"; echo; bootmenu ${bootmenu_delay}'

# ---- menu entries ----
setenv bootmenu_0 "Boot Android (slot ${ab_slot})=run boot_android"
setenv bootmenu_1 "Boot Linux (eMMC)=run boot_linux"
setenv bootmenu_2 "Boot from microSD=run boot_sd"
setenv bootmenu_3 "Recovery (repair / reflash)=run boot_recovery"
setenv bootmenu_4 "Fastboot / USB flash mode=fastboot usb 0"
setenv bootmenu_5 "Switch A/B slot=run toggle_slot"
setenv bootmenu_6 "System info=run show_info"
setenv bootmenu_7 "Reboot=reset"
setenv bootmenu_8 "Power off=poweroff"

# ---- show the menu ----
# Hold a key at power-on to force the menu; otherwise it auto-boots entry 0
# after ${bootmenu_delay}s. Set bootmenu_delay=-1 to always wait for input.
bootmenu ${bootmenu_delay}

# If bootmenu returns (nothing selected / all failed), fall back to recovery.
echo "Menu exited without a successful boot — entering recovery."
run boot_recovery
