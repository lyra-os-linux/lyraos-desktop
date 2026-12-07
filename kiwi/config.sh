#!/bin/bash
#
# Lyra OS - Odisseia (desktop)
# KIWI config.sh: runs chrooted into the image after packages are installed.

set -euo pipefail

test -f /.kconfig && . /.kconfig
test -f /.profile && . /.profile

echo "Configuring image: [$kiwi_iname]..."

RELEASE_METADATA=/usr/lib/lyra-os/release
if [ ! -r "$RELEASE_METADATA" ]; then
    echo "Missing generated release metadata: $RELEASE_METADATA" >&2
    exit 1
fi
# shellcheck source=/dev/null
. "$RELEASE_METADATA"

if [ "$kiwi_iversion" != "$LYRA_ARTIFACT_VERSION" ]; then
    echo "KIWI version $kiwi_iversion does not match $LYRA_ARTIFACT_VERSION" >&2
    exit 1
fi

BUILD_SOURCE_METADATA=/usr/lib/lyra-os/build-source
if [ -r "$BUILD_SOURCE_METADATA" ]; then
    # OBS receives this generated file with the exported KIWI description.
    # Local builds keep using the environment fallbacks below.
    # shellcheck source=/dev/null
    . "$BUILD_SOURCE_METADATA"
fi

LYRA_BUILD_SOURCE_COMMIT="${LYRA_BUILD_SOURCE_COMMIT:-unknown}"
LYRA_BUILD_SOURCE_EPOCH="${LYRA_BUILD_SOURCE_EPOCH:-unknown}"
LYRA_IMAGE_BUILT_AT="${LYRA_IMAGE_BUILT_AT:-unknown}"
LYRA_BUILD_SOURCE_DIRTY="${LYRA_BUILD_SOURCE_DIRTY:-unknown}"
if ! [[ "$LYRA_BUILD_SOURCE_COMMIT" =~ ^[0-9a-f]{40}$ ]]; then
    LYRA_BUILD_SOURCE_COMMIT=unknown
fi
if [[ "$LYRA_BUILD_SOURCE_EPOCH" =~ ^[0-9]+$ ]]; then
    LYRA_BUILD_ID="$(date -u -d "@$LYRA_BUILD_SOURCE_EPOCH" +%Y%m%d)"
else
    LYRA_BUILD_ID="$(date -u +%Y%m%d)"
fi
if [[ "$LYRA_BUILD_SOURCE_DIRTY" != 0 && "$LYRA_BUILD_SOURCE_DIRTY" != 1 ]]; then
    LYRA_BUILD_SOURCE_DIRTY=unknown
fi
if ! [[ "$LYRA_BUILD_SOURCE_EPOCH" =~ ^[0-9]+$ ]]; then
    LYRA_BUILD_SOURCE_EPOCH=unknown
fi
cat > /usr/lib/lyra-os/build-info <<EOF
# Generated during the KIWI build; do not edit.
LYRA_SOURCE_COMMIT="$LYRA_BUILD_SOURCE_COMMIT"
LYRA_SOURCE_DIRTY="$LYRA_BUILD_SOURCE_DIRTY"
LYRA_SOURCE_EPOCH="$LYRA_BUILD_SOURCE_EPOCH"
LYRA_IMAGE_BUILT_AT="$LYRA_IMAGE_BUILT_AT"
EOF

# Leap's filesystem package does not own /etc/mtab, and a KIWI-built root can
# therefore leave the path absent.  Snapper still opens /etc/mtab while
# detecting the filesystem for `create-config`; point it at the kernel's live
# mount table, as on a normally installed system.  The relative target keeps
# the link valid both in the live image and in the installer's target root.
ln -sfn ../proc/self/mounts /etc/mtab

# Networking / firewall - Leap defaults, enabled explicitly for the live boot
suseInsertService NetworkManager
suseInsertService firewalld

# Modular libvirt daemons are activated locally on demand. Keep remote
# TCP/TLS listeners disabled and use the vendor Polkit rules. Only liveuser
# belongs to libvirt; installed administrators authenticate with their own
# password through the existing wheel admin rule.
/usr/libexec/lyra/configure-virtualization

# Display manager
baseUpdateSysConfig /etc/sysconfig/displaymanager DISPLAYMANAGER gdm
suseInsertService gdm

# bluez is present but its service isn't enabled by default - without
# this, Bluetooth stays off even with the adapter and driver both
# working (confirmed on a real installed image: hardware/kernel side
# was fine, bluetooth.service just didn't exist as an enabled unit).
suseInsertService bluetooth

# GNOME power profiles (#167): tuned-ppd provides net.hadess.PowerProfiles on
# top of TuneD. D-Bus activation alone would start it only when a client asks;
# enable both so the balanced/battery profile is applied from boot.
suseInsertService tuned
suseInsertService tuned-ppd

# Live-session autologin as liveuser. This is a live-boot convenience
# only; the installed system's login/account model is set up by the
# Lyra Installer (root disabled, sudo user), not here.
mkdir -p /etc/gdm
cat > /etc/gdm/custom.conf <<EOF
[daemon]
AutomaticLoginEnable=true
AutomaticLogin=liveuser
EOF

# Passwordless sudo for the live session only. liveuser's password is
# locked ("!" in config.xml), so without this it cannot authenticate to
# sudo at all - this is what lets a live-session terminal actually run
# admin commands (e.g. cfdisk to inspect a disk before installing). The
# Rust installer removes this file during deployment (LIVE_ONLY_ARTIFACTS
# in deploy.rs); it must never reach an installed system, which gets its
# own sudo user with a real password instead.
cat > /etc/sudoers.d/00-liveuser-nopasswd <<EOF
liveuser ALL=(ALL) NOPASSWD: ALL
EOF
chmod 0440 /etc/sudoers.d/00-liveuser-nopasswd
visudo -cf /etc/sudoers.d/00-liveuser-nopasswd

# The polkit side of the same problem: liveuser is in wheel, so every
# auth_admin action (installing software in Vega, for instance) prompts for
# the locked password and can never succeed. Authorize liveuser's local,
# active session directly. The installer removes this file too
# (LIVE_ONLY_ARTIFACTS), and it deletes the liveuser account.
cat > /etc/polkit-1/rules.d/49-lyra-liveuser.rules <<'EOF'
// Lyra OS live session only; removed by the installer.
polkit.addRule(function(action, subject) {
    if (subject.user == "liveuser" && subject.local && subject.active) {
        return polkit.Result.YES;
    }
});
EOF
chmod 0644 /etc/polkit-1/rules.d/49-lyra-liveuser.rules

# zram-generator activates its own systemd generator at boot from
# /etc/systemd/zram-generator.conf - no service to enable here.

# Verify Btrfs checksums monthly on the live and installed systems.  Keep the
# vendor configuration file complete and update only the policy values owned
# by Lyra.  Scrub may repair metadata from its DUP copy; user data remain
# single-profile, so detection does not replace backups.  Balance runs
# monthly but only with openSUSE's light usage filters: it compacts nearly
# empty chunks (data <=5%/<=10%, metadata <=5%) so unallocated space does not
# run out on long-lived installs, without rewriting the whole filesystem
# (16.1-1, approved by the maintainer on 07/12/2026).  Keep the write-heavy
# defrag job disabled, and leave trim to the async-discard mount policy
# instead of scheduling a second mechanism.
if [ ! -r /etc/sysconfig/btrfsmaintenance ]; then
    echo "btrfsmaintenance configuration is missing" >&2
    exit 1
fi
baseUpdateSysConfig /etc/sysconfig/btrfsmaintenance BTRFS_SCRUB_MOUNTPOINTS /
baseUpdateSysConfig /etc/sysconfig/btrfsmaintenance BTRFS_SCRUB_PERIOD monthly
baseUpdateSysConfig /etc/sysconfig/btrfsmaintenance BTRFS_SCRUB_PRIORITY idle
baseUpdateSysConfig /etc/sysconfig/btrfsmaintenance BTRFS_SCRUB_READ_ONLY false
baseUpdateSysConfig /etc/sysconfig/btrfsmaintenance BTRFS_BALANCE_MOUNTPOINTS /
baseUpdateSysConfig /etc/sysconfig/btrfsmaintenance BTRFS_BALANCE_PERIOD monthly
baseUpdateSysConfig /etc/sysconfig/btrfsmaintenance BTRFS_BALANCE_DUSAGE "5 10"
baseUpdateSysConfig /etc/sysconfig/btrfsmaintenance BTRFS_BALANCE_MUSAGE 5
baseUpdateSysConfig /etc/sysconfig/btrfsmaintenance BTRFS_DEFRAG_PERIOD none
baseUpdateSysConfig /etc/sysconfig/btrfsmaintenance BTRFS_TRIM_PERIOD none
baseUpdateSysConfig /etc/sysconfig/btrfsmaintenance BTRFS_ALLOW_CONCURRENCY false
systemctl enable btrfsmaintenance-refresh.path btrfs-scrub.timer btrfs-balance.timer
systemctl disable btrfs-defrag.timer btrfs-trim.timer

# Flathub is shipped as a versioned remote definition in root/. Keeping
# its URL and signing key in the source prevents a network fetch during
# the build.
if [ ! -r /etc/flatpak/remotes.d/flathub.flatpakrepo ]; then
    echo "Missing versioned Flathub remote definition" >&2
    exit 1
fi

# Compile the image-owned GNOME defaults after KIWI has overlaid root/.
# This activates the system-installed Lyra extensions for the live
# account and for users subsequently created by the installer, while
# allowing each user to disable it normally.
glib-compile-schemas /usr/share/glib-2.0/schemas

# Compile the system dconf database named by /etc/dconf/profile/user. It
# holds defaults a gschema override cannot express, such as the Ctrl+Shift+Esc
# custom keybinding. The installer writes the same profile and runs
# dconf update again on the installed system.
dconf update

# A successful OBS upload alone must not allow a stale GNOME image. Preserve
# the separate signed-RPM/provenance gates and reject old feature packages here.
if rpm -q gnome-shell >/dev/null 2>&1; then
    python3 /usr/libexec/lyra/check-gnome-image.py
fi

# Fish plugin set, resolved once here instead of on every machine's first
# terminal. Fisher has no RPM upstream and pulls its plugins from GitHub,
# so doing this at first login would mean every new installation hitting
# the network - and an installation done offline would simply never get
# the plugins. Seeding /etc/skel moves that cost to this build: useradd
# -m copies it into every account the installer creates afterwards, and
# conf.d/lyra-fish-bootstrap.fish then finds the marker and stays quiet.
#
# This is the one step in the build that needs the network. Lyra builds
# its images locally (image-build.toml pins OBS to "packages-only"), so
# that is available here; the failure is fatal on purpose, because an ISO
# that silently ships without the plugins is a regression nobody notices
# until it is installed.
LYRA_FISH_SKEL=/etc/skel
if ! HOME="$LYRA_FISH_SKEL" \
     XDG_CONFIG_HOME="$LYRA_FISH_SKEL/.config" \
     XDG_STATE_HOME="$LYRA_FISH_SKEL/.local/state" \
     LYRA_FISH_SEED=1 \
     fish --command fish_setup_lyra_plugins; then
    echo "Failed to seed the Lyra fish plugin set into $LYRA_FISH_SKEL" >&2
    exit 1
fi

# Never carry a build-time z/zoxide data path into accounts copied from
# /etc/skel. The universal-variable file is loaded before normal Fish
# config snippets and can otherwise retain /root from the privileged
# image build, causing a permission error on every new terminal.
LYRA_FISH_VARIABLES="$LYRA_FISH_SKEL/.config/fish/fish_variables"
if [ -f "$LYRA_FISH_VARIABLES" ]; then
    sed -i \
        -e '\|SETUVAR Z_DATA:/root/|d' \
        -e '\|SETUVAR Z_DATA_DIR:/root/|d' \
        "$LYRA_FISH_VARIABLES"
fi

# fish_plugins is Fisher's manifest; fish_prompt.fish only exists if hydro
# actually activated. Checking both turns a half-finished seed into a
# build failure rather than a surprise on the installed system.
for lyra_fish_artifact in fish_plugins functions/fish_prompt.fish; do
    if [ ! -e "$LYRA_FISH_SKEL/.config/fish/$lyra_fish_artifact" ]; then
        echo "Incomplete fish seed: missing $lyra_fish_artifact" >&2
        exit 1
    fi
done

# liveuser's home was created by KIWI from the pre-seed /etc/skel (its
# useradd -m runs before this script), so the live session needs an
# explicit copy to match what an installed account gets.
if [ ! -d /home/liveuser ]; then
    echo "liveuser home is missing; cannot seed the live session" >&2
    exit 1
fi
install -d -m 0755 /home/liveuser/.config /home/liveuser/.local/state
cp -a "$LYRA_FISH_SKEL/.config/fish" /home/liveuser/.config/
cp -a "$LYRA_FISH_SKEL/.local/state/lyra-fish-productivity" \
    /home/liveuser/.local/state/

# The live session logs in automatically and liveuser's password is locked
# ("!" in config.xml), so GNOME's screen lock after 5 idle minutes could
# never be unlocked: whoever stepped away during an installation lost the
# live session. liveuser's own dconf database turns off the lock and the
# idle blanking. It lives in liveuser's home, which the installer deletes
# with the account (userdel --remove), so installed accounts keep GNOME's
# defaults.
lyra_live_dconf="$(mktemp -d)"
cat > "$lyra_live_dconf/00-lyra-live-session" <<'EOF'
[org/gnome/desktop/screensaver]
lock-enabled=false

[org/gnome/desktop/session]
idle-delay=uint32 0
EOF
install -d -m 0700 /home/liveuser/.config/dconf
dconf compile /home/liveuser/.config/dconf/user "$lyra_live_dconf"
rm -rf "$lyra_live_dconf"
chown -R liveuser:"$(id -gn liveuser)" /home/liveuser/.config /home/liveuser/.local

# Product identity (PROMPT-LYRA-OS.md: "Lyra OS", not "Lyra Linux" or
# "Lyra Enterprise Linux" - those are historical/discontinued names).
# ID_LIKE keeps openSUSE/SUSE tooling that branches on it (package
# managers, some installers) working correctly; everything user-visible
# says Lyra OS. Overwrites whatever openSUSE-release just installed.
#
# Deliberately no HOME_URL/BUG_REPORT_URL here: there's no
# confirmed project website or issue tracker in this image contract.
# The distro logo is provided by lyra-os-icons (including hicolor).
cat > /etc/os-release <<EOF
NAME="Lyra OS"
PRETTY_NAME="$LYRA_PRETTY_NAME"
ID=lyra-os
ID_LIKE="opensuse suse"
VERSION="$LYRA_VERSION_NAME"
VERSION_ID="$LYRA_VERSION_ID"
VERSION_CODENAME="$LYRA_CODENAME_ID"
BUILD_ID="$LYRA_BUILD_ID"
IMAGE_ID="$LYRA_IMAGE_NAME"
IMAGE_VERSION="$LYRA_ARTIFACT_VERSION"
CPE_NAME="cpe:/o:rodrigosbrito:lyra_os:$LYRA_VERSION_ID"
LOGO="distributor-logo-lyra"
EOF

# O lyra-release é quem mantém a identidade exibida depois das atualizações.
# Reaplicada aqui, a imagem sai com a mesma identidade que o pacote grava, em
# vez de deixar este arquivo sobrescrever o %posttrans dele (lyraos-desktop#531).
# Os metadados da imagem (IMAGE_ID, IMAGE_VERSION, BUILD_ID) são preservados.
/usr/libexec/lyra-release-identity

exit 0
