from __future__ import annotations

import importlib.util
import json
import stat
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("lyra_image_build", ROOT / "scripts/image-build.py")
assert SPEC and SPEC.loader
image_build = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = image_build
SPEC.loader.exec_module(image_build)


class ImagePolicyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = image_build.Manifest.load()

    def test_recovery_editors_are_available_in_every_profile(self) -> None:
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        shared_image_packages = {
            package.attrib["name"]
            for packages in root.findall("packages")
            if packages.attrib.get("type") == "image"
            and "profiles" not in packages.attrib
            for package in packages.findall("package")
        }
        self.assertTrue({"vim", "neovim", "nano"}.issubset(shared_image_packages))

    def test_man_is_available_in_every_profile(self) -> None:
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        shared_image_packages = {
            package.attrib["name"]
            for packages in root.findall("packages")
            if packages.attrib.get("type") == "image"
            and "profiles" not in packages.attrib
            for package in packages.findall("package")
        }
        self.assertIn("man", shared_image_packages)

    def test_btrfs_scrub_and_light_balance_are_monthly_without_defrag(self) -> None:
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        shared_image_packages = {
            package.attrib["name"]
            for packages in root.findall("packages")
            if packages.attrib.get("type") == "image"
            and "profiles" not in packages.attrib
            for package in packages.findall("package")
        }
        self.assertIn("btrfsmaintenance", shared_image_packages)

        config_sh = (ROOT / "kiwi/config.sh").read_text(encoding="utf-8")
        maintenance = config_sh[
            config_sh.index("# Verify Btrfs checksums monthly") :
            config_sh.index("# Flathub is shipped")
        ]
        for setting in (
            "BTRFS_SCRUB_MOUNTPOINTS /",
            "BTRFS_SCRUB_PERIOD monthly",
            "BTRFS_SCRUB_PRIORITY idle",
            "BTRFS_SCRUB_READ_ONLY false",
            "BTRFS_BALANCE_MOUNTPOINTS /",
            "BTRFS_BALANCE_PERIOD monthly",
            'BTRFS_BALANCE_DUSAGE "5 10"',
            "BTRFS_BALANCE_MUSAGE 5",
            "BTRFS_DEFRAG_PERIOD none",
            "BTRFS_TRIM_PERIOD none",
            "BTRFS_ALLOW_CONCURRENCY false",
        ):
            self.assertIn(setting, maintenance)
        self.assertIn(
            "systemctl enable btrfsmaintenance-refresh.path btrfs-scrub.timer btrfs-balance.timer",
            maintenance,
        )
        self.assertIn(
            "systemctl disable btrfs-defrag.timer btrfs-trim.timer",
            maintenance,
        )

    def test_product_release_identity_is_owned_by_an_rpm(self) -> None:
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        packages = {node.attrib["name"] for node in root.findall("packages/package")}
        self.assertIn("lyra-release", packages)
        spec = (ROOT / "packaging/lyra-release/lyra-release.spec").read_text(
            encoding="utf-8"
        )
        self.assertIn("%{_prefix}/lib/lyra-os/product-release", spec)

    def test_vm_helper_distinguishes_product_and_artifact_versions(self) -> None:
        helper = (ROOT / "kiwi/test/build-and-run-vm.sh").read_text(encoding="utf-8")
        self.assertIn('field product_version)', helper)
        self.assertIn('field version_id)', helper)
        self.assertIn('IMAGE_VERSION=', helper)

    def test_zypper_cache_policy_matches_vega_update_flow(self) -> None:
        config = (
            ROOT / "kiwi/root/etc/zypp/zypp.conf.d/90-lyra-refresh.conf"
        ).read_text(encoding="utf-8")
        self.assertIn("repo.refresh.delay = 2880", config)
        self.assertIn("download.max_concurrent_connections = 5", config)
        self.assertIn("download.use_deltarpm = false", config)

    def test_localsearch_failure_is_contained(self) -> None:
        preflight = ROOT / "kiwi/root/usr/libexec/lyra-localsearch-preflight"
        self.assertTrue(preflight.stat().st_mode & stat.S_IXUSR)
        script = preflight.read_text(encoding="utf-8")
        self.assertIn("localsearch-extractor-3", script)
        self.assertIn("=> not found", script)

        drop_in = (
            ROOT
            / "kiwi/root/usr/lib/systemd/user/localsearch-3.service.d/90-lyra-stability.conf"
        ).read_text(encoding="utf-8")
        for policy in (
            "ExecStartPre=/usr/libexec/lyra-localsearch-preflight",
            "Environment=LD_LIBRARY_PATH=/usr/lib64/zlib-ng-compat",
            "StartLimitBurst=3",
            "CPUWeight=10",
            "MemoryHigh=512M",
            "MemoryMax=1G",
            "TasksMax=64",
            "LogRateLimitBurst=100",
        ):
            self.assertIn(policy, drop_in)

    def test_vega_update_indicator_is_enabled_by_default(self) -> None:
        override = (
            ROOT
            / "kiwi/root/usr/share/glib-2.0/schemas/99-lyra-sheliak.gschema.override"
        ).read_text(encoding="utf-8")
        for role in ("dock", "panel", "menus", "search", "animations", "desktop-icons"):
            self.assertIn(role + "@lyraos.com.br", override)
        self.assertNotIn("sheliak@lyraos.com.br", override)
        self.assertNotIn("ding@rastersoft.com", override)
        self.assertIn("updates-indicator@lyraos.com.br", override)
        # Win+V clipboard history (Sheliak 2.0.7).
        self.assertIn("clipboard@lyraos.com.br", override)
        # Super+F1 lists the active shortcuts (Sheliak 2.0.8).
        self.assertIn("shortcuts@lyraos.com.br", override)
        # Lyra Encaixe, Windows 11-style snapping (Sheliak 2.1.0).
        self.assertIn("snap@lyraos.com.br", override)
        # Super+arrows are freed from Mutter for it; Alt+F5 still restores.
        defaults = (
            ROOT
            / "kiwi/root/usr/share/glib-2.0/schemas/99-lyra-desktop-defaults.gschema.override"
        ).read_text(encoding="utf-8")
        for line in ("toggle-tiled-left=@as []", "toggle-tiled-right=@as []",
                     "maximize=@as []", "unmaximize=['<Alt>F5']"):
            self.assertIn(line, defaults)
        self.assertIn("[org.gnome.mutter.keybindings]", defaults)

        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        desktop_packages = {
            node.attrib["name"] for node in root.findall("packages/package")
        }
        self.assertIn("vega-gtk", desktop_packages)

    def test_canonical_sources_pass_repository_and_signature_policy(self) -> None:
        image_build.validate_sources(self.manifest)

    def test_empty_personal_obs_repository_is_not_configured(self) -> None:
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        repository = root.find("repository[@alias='repo-rodrigosbrito']")
        self.assertIsNone(repository)

    def test_release_evidence_tools_are_executable(self) -> None:
        for name in (
            "lyra-hardware-matrix",
            "lyra-live-smoke",
            "lyra-performance",
            "lyra-report",
            "lyra-system-smoke",
            "lyra-update-smoke",
        ):
            path = ROOT / "kiwi/root/usr/bin" / name
            self.assertTrue(path.is_file(), name)
            self.assertNotEqual(path.stat().st_mode & 0o111, 0, name)

    def test_installer_identity_matches_tauri_desktop_and_rpm(self) -> None:
        image_build.validate_installer_identity()

        config = json.loads(
            (ROOT / "installer/src-tauri/tauri.conf.json").read_text(encoding="utf-8")
        )
        self.assertEqual(config["identifier"], image_build.INSTALLER_APP_ID)
        self.assertTrue(config["app"]["enableGTKAppId"])

    def test_obs_is_restricted_to_ordered_rpm_package_sources(self) -> None:
        self.assertEqual(self.manifest.obs_role, "packages-only")
        projects = [source.project for source in self.manifest.package_sources]
        self.assertEqual(
            projects,
            [
                "home:rodrigosbrito:lyra",
                "home:rodrigosbrito:vega",
                "home:rodrigosbrito:fina",
            ],
        )
        self.assertEqual(
            {source.repository for source in self.manifest.package_sources},
            {"openSUSE_Leap_16.1"},
        )
        self.assertFalse(hasattr(self.manifest, "project"))
        self.assertFalse(hasattr(self.manifest, "package"))

    def test_distribution_policy_uses_github_and_sourceforge(self) -> None:
        self.assertEqual(self.manifest.source_repository, "https://github.com/lyra-os-linux/lyraos-desktop")
        self.assertEqual(self.manifest.iso_provider, "sourceforge")
        help_text = image_build.parser().format_help()
        self.assertNotIn("publish", help_text)
        self.assertNotIn("check-remote", help_text)

    def test_manifest_rejects_an_obs_image_publication_target(self) -> None:
        source = (ROOT / "image-build.toml").read_text(encoding="utf-8")
        source = source.replace(
            'role = "packages-only"',
            'project = "home:rodrigosbrito:lyra:images"\nrole = "packages-only"',
        )
        with tempfile.TemporaryDirectory() as temporary:
            manifest = Path(temporary) / "image-build.toml"
            manifest.write_text(source, encoding="utf-8")
            with self.assertRaisesRegex(image_build.PolicyError, "publication targets"):
                image_build.Manifest.load(manifest)

    def test_live_module_is_part_of_the_installed_image(self) -> None:
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        image_packages = root.find("packages[@type='image']")
        assert image_packages is not None
        self.assertIsNotNone(image_packages.find("package[@name='dracut-kiwi-live']"))
        self.assertIsNone(root.find("packages[@type='iso']/package[@name='dracut-kiwi-live']"))

    def test_desktop_image_has_emoji_and_microsoft_compatible_fonts(self) -> None:
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        packages = {node.attrib["name"] for node in root.findall("packages/package")}
        self.assertIn("google-noto-coloremoji-fonts", packages)
        self.assertIn("liberation-fonts", packages)
        self.assertIn("google-carlito-fonts", packages)
        self.assertIn("google-noto-sans-cjk-fonts", packages)

    def test_fish_and_nvm_are_available(self) -> None:
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        packages = {node.attrib["name"] for node in root.findall("packages/package")}

        for package in ("fish", "nvm-fish", "git", "lyra-welcome"):
            self.assertIn(package, packages)
        # Available in repo-lyra, not installed by default (26/10/2026).
        self.assertNotIn("linuxtoys", packages)

        live_user = root.find("users/user[@name='liveuser']")
        assert live_user is not None
        self.assertEqual(live_user.attrib["shell"], "/usr/bin/fish")

        prompt = ROOT / "kiwi/root/usr/share/fish/vendor_functions.d/fish_prompt.fish"
        defaults = ROOT / "kiwi/root/usr/share/fish/vendor_conf.d/lyra-defaults.fish"
        self.assertTrue(prompt.is_file())
        self.assertTrue(defaults.is_file())

        deploy = (
            ROOT / "installer/src/service/operations/deploy.rs"
        ).read_text(encoding="utf-8")
        self.assertIn(
            'const DEFAULT_DESKTOP_SHELL: &str = "/usr/bin/fish";', deploy
        )
        self.assertIn("DEFAULT_DESKTOP_SHELL.to_string()", deploy)
        self.assertNotIn("ConfigureUserBashrc", deploy)
        self.assertNotIn('join(".bashrc")', deploy)

    def test_fish_z_state_is_always_owned_by_the_logged_in_user(self) -> None:
        early_defaults = (
            ROOT / "kiwi/root/etc/fish/conf.d/00-lyra-home.fish"
        ).read_text()
        image_config = (ROOT / "kiwi/config.sh").read_text()

        self.assertIn('set -gx Z_DATA_DIR "$XDG_DATA_HOME/z"', early_defaults)
        self.assertIn('set -gx Z_DATA "$Z_DATA_DIR/data"', early_defaults)
        self.assertNotIn("_ZO_DATA_DIR", early_defaults)
        self.assertIn("SETUVAR Z_DATA:/root/", image_config)
        self.assertIn("SETUVAR Z_DATA_DIR:/root/", image_config)

    def test_beta_two_uses_only_the_rust_installer(self) -> None:
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        packages = {node.attrib["name"] for node in root.findall("packages/package")}
        self.assertIn("lyra-installer", packages)
        self.assertNotIn("calamares", packages)
        self.assertFalse((ROOT / "kiwi/root/etc/calamares").exists())
        self.assertFalse(
            (ROOT / "kiwi/root/usr/share/applications/calamares.desktop").exists()
        )

        autostart = (
            ROOT / "kiwi/root/etc/xdg/autostart/lyra-installer-autostart.desktop"
        ).read_text(encoding="utf-8")
        self.assertIn("TryExec=/usr/bin/lyra-installer", autostart)
        self.assertIn("Exec=/usr/bin/lyra-install-lock /usr/bin/lyra-installer", autostart)
        self.assertIn("StartupWMClass=lyra-installer", autostart)

        self.assertNotIn("pkexec", autostart)

        packaged_wrapper = ROOT / "installer/packaging/lyra-install-lock"
        image_wrapper = ROOT / "kiwi/root/usr/bin/lyra-install-lock"
        self.assertEqual(image_wrapper.read_bytes(), packaged_wrapper.read_bytes())
        wrapper = image_wrapper.read_text(encoding="utf-8")
        self.assertIn("XDG_RUNTIME_DIR", wrapper)
        self.assertNotIn("/run/lock/lyra-install.lock", wrapper)
        self.assertNotEqual(image_wrapper.stat().st_mode & 0o111, 0)

        packaged_launcher = ROOT / "installer/packaging/org.lyraos.LyraInstaller.desktop"
        image_launcher = (
            ROOT
            / "kiwi/root/usr/share/applications/org.lyraos.LyraInstaller.desktop"
        )
        self.assertEqual(image_launcher.read_bytes(), packaged_launcher.read_bytes())

        packaged_icon = ROOT / "installer/src-tauri/icons/256x256.png"
        image_icon = (
            ROOT
            / "kiwi/root/usr/share/icons/hicolor/256x256/apps"
            / "org.lyraos.LyraInstaller.png"
        )
        self.assertEqual(image_icon.read_bytes(), packaged_icon.read_bytes())

        live_smoke = ROOT / "kiwi/root/usr/bin/lyra-live-smoke"
        self.assertTrue(live_smoke.is_file())
        self.assertNotEqual(live_smoke.stat().st_mode & 0o111, 0)
        deploy = (ROOT / "installer/src/service/operations/deploy.rs").read_text(
            encoding="utf-8"
        )
        self.assertIn('"usr/bin/lyra-live-smoke"', deploy)

        update_smoke = ROOT / "kiwi/root/usr/bin/lyra-update-smoke"
        self.assertTrue(update_smoke.is_file())
        self.assertNotEqual(update_smoke.stat().st_mode & 0o111, 0)

    def test_parental_controls_app_and_read_rule_ship_in_the_image(self) -> None:
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        packages = {node.attrib["name"] for node in root.findall("packages/package")}
        self.assertTrue({"lyra-parental-controls", "malcontent-control",
                         "typelib-1_0-MalcontentUi-1"} <= packages)
        self.assertFalse((ROOT / "kiwi/root/etc/polkit-1/rules.d/52-lyra-parental-read.rules").exists())

        package = ROOT / "packaging/lyra-parental-controls"
        spec = (package / "lyra-parental-controls.spec").read_text(encoding="utf-8")
        for requirement in ("malcontent-control", "typelib-1_0-MalcontentUi-1"):
            self.assertIn(f"Requires:       {requirement}\n", spec)
        self.assertIn("%{_datadir}/polkit-1/rules.d/52-lyra-parental-read.rules", spec)
        rule = (package / "52-lyra-parental-read.rules").read_text(encoding="utf-8")
        rule = rule[rule.index("polkit.addRule"):]
        # Read-only grant to an active local administrator, as upstream.
        self.assertIn('subject.isInGroup("wheel")', rule)
        self.assertIn("subject.active && subject.local", rule)
        self.assertIn("AppFilter.ReadAny", rule)
        self.assertNotIn("Change", rule)
        self.assertNotIn("@PRIVILEGED_GROUP@", rule)

    def test_parental_controls_package_blocks_tty_and_ssh_only(self) -> None:
        package = ROOT / "packaging/lyra-parental-controls"
        spec = (package / "lyra-parental-controls.spec").read_text(encoding="utf-8")
        login = (package / "login").read_text(encoding="utf-8")
        rule = "account   required   pam_access.so accessfile=/usr/share/lyra-parental-controls/access.conf"
        # One extra line over the vendor login; %check diffs the rest.
        self.assertEqual(login.splitlines().count(rule), 1)
        self.assertEqual(login.count("pam_access"), 1)
        self.assertIn("diff -u %{_prefix}/lib/pam.d/login -", spec)
        self.assertEqual((package / "access.conf").read_text(encoding="utf-8").splitlines()[-1],
                         "-:(lyra-supervised):ALL")
        self.assertEqual((package / "50-lyra-supervised.conf").read_text(encoding="utf-8").splitlines()[-1],
                         "DenyGroups lyra-supervised")
        self.assertIn("try-reload-or-restart sshd.service", spec)
        # The rule never goes to the common stack, which GDM also uses.
        self.assertNotIn("pam-config", spec)

        # Alt+F2 locked only in the supervised accounts' dconf profile.
        generator = (package / "60-lyra-supervised.envgen").read_text(encoding="utf-8")
        self.assertIn("grep -qx lyra-supervised && echo DCONF_PROFILE=lyra-supervised", generator)
        self.assertEqual((package / "dconf-profile").read_text(encoding="utf-8").splitlines(),
                         ["user-db:user", "system-db:lyra-supervised", "system-db:local"])
        self.assertIn("disable-command-line=true",
                      (package / "00-lyra-supervised").read_text(encoding="utf-8"))
        self.assertEqual((package / "00-lyra-supervised.locks").read_text(encoding="utf-8").strip(),
                         "/org/gnome/desktop/lockdown/disable-command-line")
        self.assertIn("%ghost %{_sysconfdir}/dconf/db/lyra-supervised", spec)

    def test_installed_desktop_sudo_is_limited_to_wheel(self) -> None:
        deploy = (ROOT / "installer/src/service/operations/deploy.rs").read_text(
            encoding="utf-8"
        )
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        packages = {node.attrib["name"] for node in root.findall("packages/package")}
        spec = (ROOT / "packaging/lyra-release/lyra-release.spec").read_text(
            encoding="utf-8"
        )

        # A global "Defaults !targetpw" plus the stock "ALL ALL=(ALL) ALL"
        # lets every account sudo with its own password.
        self.assertNotIn('"Defaults !targetpw', deploy)
        self.assertIn('"usr/etc/sudoers.d/50-wheel-auth-self"', deploy)
        self.assertIn("sudo-policy-wheel-auth-self", packages)
        self.assertIn("Requires:       sudo-policy-wheel-auth-self", spec)
        self.assertIn("installer_sudoers=/etc/sudoers.d/10-installer", spec)

    def test_chord_is_not_installed_or_pinned_on_the_desktop(self) -> None:
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        desktop_packages = {
            node.attrib["name"] for node in root.findall("packages/package")
        }
        self.assertNotIn("chord", desktop_packages)

        defaults = (
            ROOT
            / "kiwi/root/usr/share/glib-2.0/schemas/99-lyra-desktop-defaults.gschema.override"
        ).read_text(encoding="utf-8")
        self.assertNotIn("'org.lyraos.Chord.desktop'", defaults)

    def test_bluetooth_and_screen_recording_are_installed_and_enabled(self) -> None:
        # Real gap found on an installed image: onlyRequired dropped both
        # (neither is a hard Requires of gnome_basic/gnome), so Bluetooth
        # never turned on and GNOME Shell's Ctrl+Shift+Alt+R screen
        # recorder silently failed while plain screenshots (a different,
        # non-GStreamer code path) kept working.
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        desktop_packages = {
            node.attrib["name"] for node in root.findall("packages/package")
        }
        for name in ("bluez", "bluez-firmware", "gnome-bluetooth", "gstreamer-plugins-good"):
            self.assertIn(name, desktop_packages, name)

        config_sh = (ROOT / "kiwi/config.sh").read_text(encoding="utf-8")
        # Must be inside the display-manager block.
        desktop_branch = config_sh[
            config_sh.index("# Display manager") : config_sh.index("# zram-generator")
        ]
        self.assertIn("suseInsertService bluetooth", desktop_branch)

    def test_desktop_installs_upower_for_battery_status(self) -> None:
        # onlyRequired kept libupower but omitted the daemon on Alpha 3. The
        # kernel exposed BAT1 normally, yet GNOME had no service from which to
        # obtain battery state and therefore displayed no battery icon.
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        desktop_packages = {
            node.attrib["name"] for node in root.findall("packages/package")
        }
        self.assertIn("upower", desktop_packages)

    def test_flatpak_environment_generator_keeps_xdg_data_dirs_without_trailing_slashes(self) -> None:
        # Without XDG_DATA_DIRS, flatpak inherited GLib's "/usr/local/share/:/usr/share/"
        # and dbus-broker logged duplicate services from /usr/share//dbus-1 (#169).
        generator = ROOT / "kiwi/root/etc/systemd/system-environment-generators/60-flatpak-system-only"
        self.assertTrue(generator.stat().st_mode & stat.S_IXUSR)
        with tempfile.TemporaryDirectory() as temporary:
            stub = Path(temporary) / "flatpak"
            stub.write_text('#!/bin/sh\necho "$GIO_USE_VFS $XDG_DATA_DIRS $*"\n', encoding="utf-8")
            stub.chmod(0o755)
            result = subprocess.run(
                ["sh", str(generator)],
                env={"PATH": f"{temporary}:/usr/bin:/bin"},
                capture_output=True,
                text=True,
                check=True,
            )
        self.assertEqual(
            result.stdout.strip(),
            "local /usr/local/share:/usr/share --print-updated-env --print-system-only",
        )
        # Flatpak is optional: without it the generator adds nothing and
        # does not fail at boot.
        with tempfile.TemporaryDirectory() as temporary:
            result = subprocess.run(["/bin/sh", str(generator)], env={"PATH": temporary},
                                    capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout, "")

    def test_flatpak_is_optional_and_flathub_ready(self) -> None:
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        packages = {node.attrib["name"] for node in root.findall("packages/package")}
        # Enabled in Vega with a warning for supervised accounts (26/10/2026).
        self.assertNotIn("flatpak", packages)
        self.assertTrue((ROOT / "kiwi/root/etc/flatpak/remotes.d/flathub.flatpakrepo").is_file())

    def test_desktop_ships_power_profiles_provider(self) -> None:
        # Without a net.hadess.PowerProfiles provider GNOME hides its power
        # mode selector and nothing tunes the CPU on battery (#167).
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        desktop_packages = {
            node.attrib["name"] for node in root.findall("packages/package")
        }
        self.assertIn("tuned-ppd", desktop_packages)
        self.assertNotIn("power-profiles-daemon", desktop_packages)

        config_sh = (ROOT / "kiwi/config.sh").read_text(encoding="utf-8")
        desktop_branch = config_sh[
            config_sh.index("# Display manager") : config_sh.index("# zram-generator")
        ]
        self.assertIn("suseInsertService tuned\n", desktop_branch)
        self.assertIn("suseInsertService tuned-ppd\n", desktop_branch)

    def test_desktop_ships_integrated_gpu_vulkan_drivers(self) -> None:
        # Without them GTK 4 renders on the NVIDIA GPU of hybrid notebooks
        # and keeps it powered on (vegad#78).
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        desktop_packages = {
            node.attrib["name"] for node in root.findall("packages/package")
        }
        self.assertIn("libvulkan_intel", desktop_packages)
        self.assertIn("libvulkan_radeon", desktop_packages)

    def test_desktop_ships_network_diagnostics(self) -> None:
        # Nothing in the onlyRequired graph pulls iputils, so the image had
        # no ping or tracepath (#218).
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        desktop_packages = {
            node.attrib["name"] for node in root.findall("packages/package")
        }
        self.assertIn("iputils", desktop_packages)

    def test_desktop_ships_hardware_health_diagnostics(self) -> None:
        # NVMe SMART log and hwmon sensors were missing during the SSD
        # investigation of 07/12/2026 (16.1-1).
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        desktop_packages = {
            node.attrib["name"] for node in root.findall("packages/package")
        }
        self.assertIn("nvme-cli", desktop_packages)
        self.assertIn("sensors", desktop_packages)

    def test_desktop_installs_explicit_alsa_userspace_stack(self) -> None:
        # PipeWire remains the desktop audio server, while these packages
        # provide ALSA hardware profiles, diagnostics and compatibility for
        # applications that do not use PipeWire directly.
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        desktop_packages = {
            node.attrib["name"] for node in root.findall("packages/package")
        }
        alsa_packages = {
            "alsa",
            "alsa-oss",
            "alsa-plugins",
            "alsa-plugins-speexrate",
            "alsa-plugins-upmix",
            "alsa-ucm-conf",
            "alsa-utils",
            "libatopology2",
        }
        self.assertTrue(alsa_packages.issubset(desktop_packages))

    def test_mozilla_apps_follow_installed_system_locale(self) -> None:
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        desktop_packages = {
            node.attrib["name"] for node in root.findall("packages/package")
        }
        self.assertIn("MozillaFirefox", desktop_packages)
        self.assertIn("MozillaFirefox-translations-common", desktop_packages)
        self.assertNotIn("MozillaFirefox-translations-other", desktop_packages)
        self.assertIn("MozillaThunderbird", desktop_packages)
        self.assertIn("MozillaThunderbird-translations-common", desktop_packages)
        self.assertNotIn("MozillaThunderbird-translations-other", desktop_packages)

        image_config = (ROOT / "kiwi/config.xml").read_text(encoding="utf-8")
        for locale in ("en_US", "pt_BR", "es_ES"):
            self.assertIn(locale, image_config)

        locales = root.findtext("preferences/locale")
        self.assertEqual(locales, "en_US,pt_BR,es_ES")

        installer_core = (ROOT / "installer/src/lib.rs").read_text(encoding="utf-8")
        self.assertIn('"pt_BR.UTF-8" | "en_US.UTF-8" | "es_ES.UTF-8"', installer_core)
        deploy = (
            ROOT / "installer/src/service/operations/deploy.rs"
        ).read_text(encoding="utf-8")
        self.assertIn('etc.join("locale.conf")', deploy)

        policies = json.loads(
            (
                ROOT
                / "kiwi/root/usr/lib64/firefox/distribution/policies.json"
            ).read_text(encoding="utf-8")
        )
        homepage = policies["policies"]["Homepage"]
        self.assertEqual(homepage["URL"], "https://lyraos.com.br/")
        self.assertEqual(homepage["StartPage"], "homepage")
        self.assertTrue(homepage["ShowHomeButton"])
        self.assertFalse(homepage["Locked"])
        preferences = policies["policies"].get("Preferences", {})
        self.assertNotIn("intl.locale.requested", preferences)
        # The signed Lyra Downloads extension comes from lyra-firefox-ext;
        # the ID must match the native host's allowed_extensions.
        extension = policies["policies"]["ExtensionSettings"][
            "lyra-downloads@lyraos.com.br"
        ]
        self.assertEqual(extension["installation_mode"], "normal_installed")
        self.assertEqual(
            extension["install_url"],
            "file:///usr/share/lyra-firefox-ext/lyra-downloads@lyraos.com.br.xpi",
        )
        image_packages = {
            node.attrib["name"]
            for node in ET.parse(ROOT / "kiwi/config.xml").getroot().findall("packages/package")
        }
        self.assertIn("lyra-firefox-ext", image_packages)
        self.assertNotIn("theme@lyraos.com.br", policies["policies"]["ExtensionSettings"])
        self.assertIn("lyra-firefox-theme", image_packages)
        self.assertNotIn("extensions.activeThemeID", preferences)


    def test_default_appearance_uses_stock_gnome_colors(self) -> None:
        # The Alpha 8 exception (#28) that applied the Lyra palette on first
        # login was reverted on 2026-10-13: windows, terminal and Shell dialogs
        # keep GNOME's own colors. The palette stays available as an opt-in
        # through `lyra-native-colors --install` from lyra-os-theme; the image
        # must not ship anything that enables it for the user.
        self.assertFalse(
            (ROOT / "kiwi/root/etc/xdg/autostart/lyra-native-colors-default.desktop").exists()
        )
        self.assertFalse((ROOT / "kiwi/root/usr/libexec/lyra/native-colors-default").exists())
        for path in ROOT.glob("kiwi/root/**/*"):
            if path.is_file() and path.suffix in {".desktop", ".sh", ".service", ".override", ""}:
                try:
                    text = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
                self.assertNotIn("lyra-native-colors --install", text, path)
        deploy = (
            ROOT / "installer/src/service/operations/deploy.rs"
        ).read_text(encoding="utf-8")
        self.assertNotIn("lyra-native-colors", deploy)
        # The Firefox theme default from the same exception is unchanged.

        prefs = (
            ROOT / "kiwi/root/usr/lib64/firefox/browser/defaults/preferences/lyra-theme.js"
        ).read_text(encoding="utf-8")
        self.assertIn('pref("extensions.activeThemeID", "theme@lyraos.com.br");', prefs)
        self.assertNotIn("lockPref", prefs)
        policies = json.loads(
            (ROOT / "kiwi/root/usr/lib64/firefox/distribution/policies.json").read_text(encoding="utf-8")
        )
        self.assertNotIn("theme@lyraos.com.br", policies["policies"]["ExtensionSettings"])

        # The palette's Shell dialog stylesheet is loaded by User Themes.
        config = (ROOT / "kiwi/config.xml").read_text(encoding="utf-8")
        self.assertIn('<package name="gnome-shell-extension-user-theme"/>', config)
        override = (
            ROOT / "kiwi/root/usr/share/glib-2.0/schemas/99-lyra-sheliak.gschema.override"
        ).read_text(encoding="utf-8")
        self.assertIn("'user-theme@gnome-shell-extensions.gcampax.github.com'", override)

    def test_office_apps_and_locales_match_image_policy(self) -> None:
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        packages = {node.attrib["name"] for node in root.findall("packages/package")}
        libreoffice = {
            "libreoffice",
            "libreoffice-base",
            "libreoffice-calc",
            "libreoffice-draw",
            "libreoffice-impress",
            "libreoffice-math",
            "libreoffice-writer",
            "libreoffice-gnome",
            "libreoffice-gtk3",
            "libreoffice-l10n-en",
            "libreoffice-l10n-pt_BR",
            "libreoffice-l10n-es",
        }
        self.assertTrue(libreoffice.issubset(packages))

        defaults = (
            ROOT
            / "kiwi/root/usr/share/glib-2.0/schemas/99-lyra-desktop-defaults.gschema.override"
        ).read_text(encoding="utf-8")
        self.assertIn("libreoffice-writer.desktop", defaults)

    def test_desktop_defaults_add_windows_style_shortcuts_without_losing_gnome_ones(self) -> None:
        # A gschema override replaces the whole accelerator list, so each key
        # must keep GNOME 48's own accelerators next to the Windows one.
        defaults = (
            ROOT
            / "kiwi/root/usr/share/glib-2.0/schemas/99-lyra-desktop-defaults.gschema.override"
        ).read_text(encoding="utf-8")
        expected = (
            "home=['<Super>e']",
            "control-center=['<Super>i']",
            "show-desktop=['<Super>d']",
            "panel-run-dialog=['<Alt>F2', '<Super>r']",
            "switch-to-workspace-left=['<Super>Page_Up', '<Super><Alt>Left', "
            "'<Control><Alt>Left', '<Super><Control>Left']",
            "switch-to-workspace-right=['<Super>Page_Down', '<Super><Alt>Right', "
            "'<Control><Alt>Right', '<Super><Control>Right']",
            "show-screenshot-ui=['Print', '<Super><Shift>s']",
            # Win+X opens the applications menu; Super+A keeps working.
            "toggle-application-view=['<Super>a', '<Super>x']",
            # Browser, calculator and Windows 11's microphone mute.
            "www=['<Super>b']",
            "calculator=['<Super>c']",
            "mic-mute=['<Super><Alt>k']",
            # Narrator and Magnifier, keeping GNOME's Alt+Super ones.
            "screenreader=['<Alt><Super>s', '<Super><Control>Return']",
            "magnifier-zoom-in=['<Alt><Super>equal', '<Super>equal', '<Super>plus', '<Super>KP_Add']",
            "magnifier-zoom-out=['<Alt><Super>minus', '<Super>minus', '<Super>KP_Subtract']",
            # Super+Home minimizes the other windows (Sheliak 2.0.8).
            "switch-to-workspace-1=@as []",
        )
        for line in expected:
            self.assertIn(line, defaults)
        # Super+V moves to the clipboard history; notifications keep Super+M.
        self.assertIn("toggle-message-tray=['<Super>m']", defaults)
        self.assertNotIn("minimize=", defaults)

    def test_ctrl_shift_esc_opens_vega_monitor_through_system_dconf_db(self) -> None:
        # Custom keybindings are a relocatable schema that gschema overrides
        # cannot set (GLib 2.84 ignores [schema:/path/] groups), so the
        # default lives in the dconf "local" database. Its profile matches
        # the one the installer writes, and config.sh compiles it.
        self.assertEqual(
            (ROOT / "kiwi/root/etc/dconf/profile/user").read_text(encoding="utf-8"),
            "user-db:user\nsystem-db:local\n",
        )
        keyfile = (
            ROOT / "kiwi/root/etc/dconf/db/local.d/10-lyra-shortcuts"
        ).read_text(encoding="utf-8")
        path = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/lyra-task-manager/"
        self.assertIn(f"[{path.strip('/')}]", keyfile)
        self.assertIn("command='vega-gtk --page monitor'", keyfile)
        self.assertIn("binding='<Control><Shift>Escape'", keyfile)
        # Ctrl+Alt+T opens GNOME Console, as in Ubuntu.
        terminal = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/lyra-terminal/"
        base = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings"
        self.assertIn(f"custom-keybindings=['{path}', '{terminal}', '{base}/lyra-emoji/', "
                      f"'{base}/lyra-about/', '{base}/lyra-accessibility/']", keyfile)
        self.assertIn(f"[{terminal.strip('/')}]", keyfile)
        self.assertIn("command='kgx'", keyfile)
        self.assertIn("binding='<Control><Alt>t'", keyfile)
        # Windows-style: Super+. emoji, Super+Pause about, Super+U accessibility.
        # Sheliak translates these names in Super+F1 while they are kept.
        for name, command, binding in (
            ("Emoji", "gnome-characters", "<Super>period"),
            ("About this computer", "gnome-control-center system about", "<Super>Pause"),
            ("Accessibility", "gnome-control-center universal-access", "<Super>u"),
        ):
            self.assertIn(f"name='{name}'\ncommand='{command}'\nbinding='{binding}'", keyfile)
        self.assertFalse((ROOT / "kiwi/root/etc/dconf/db/local.d/locks").exists())

        config_sh = (ROOT / "kiwi/config.sh").read_text(encoding="utf-8")
        self.assertLess(
            config_sh.index("glib-compile-schemas /usr/share/glib-2.0/schemas"),
            config_sh.index("\ndconf update\n"),
        )
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        packages = {node.attrib["name"] for node in root.findall("packages/package")}
        self.assertIn("dconf", packages)
        self.assertIn("gnome-console", packages)  # kgx, the Ctrl+Alt+T terminal
        self.assertIn("gnome-characters", packages)  # Super+. emoji
        # Super+Shift+T text extractor (Sheliak 2.0.9) in the image languages.
        for package in ("tesseract-ocr", "tesseract-ocr-traineddata-eng",
                        "tesseract-ocr-traineddata-por", "tesseract-ocr-traineddata-spa"):
            self.assertIn(package, packages)

    def test_desktop_app_curation_uses_vlc_without_gnome_software_or_monitor(self) -> None:
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        desktop_packages = {
            node.attrib["name"] for node in root.findall("packages/package")
        }

        self.assertIn("vlc", desktop_packages)
        self.assertIn("vlc-lang", desktop_packages)
        for name in (
            "vlc-codecs",
            "ffmpeg-7",
            "gstreamer-plugins-bad",
            "gstreamer-plugins-ugly",
            "gstreamer-plugins-libav",
            "gstreamer-plugins-good-extra",
            "ivtv-firmware",
            "bladeRF-fpga-firmware",
            "bladeRF-fx3-firmware",
        ):
            self.assertIn(name, desktop_packages, name)
        for incompatible_packman_addon in (
            "gstreamer-plugins-bad-codecs",
            "gstreamer-plugins-ugly-codecs",
        ):
            self.assertNotIn(incompatible_packman_addon, desktop_packages)
        for name in (
            "gnome-software",
            "gnome-software-lang",
            "gnome-software-plugin-packagekit",
            "gnome-system-monitor",
            "gnome-system-monitor-lang",
        ):
            self.assertNotIn(name, desktop_packages, name)

        language_remediation = (
            ROOT / "scripts/fix-gnome-lang-packages.sh"
        ).read_text(encoding="utf-8")
        self.assertNotIn("gnome-software", language_remediation)

    def test_installed_grub_theme_contract_is_validated_by_build_and_installer(self) -> None:
        deploy = (ROOT / "installer/src/service/operations/deploy.rs").read_text(
            encoding="utf-8"
        )
        self.assertIn('"/usr/share/grub/themes/Lyra-OS/theme.txt"', deploy)
        root = ET.parse(ROOT / "kiwi/config.xml").getroot()
        build_type = root.find("preferences/type")
        self.assertIsNotNone(build_type)
        self.assertEqual(build_type.attrib.get("editbootconfig"), "edit_boot_config.sh")
        hook_path = ROOT / "kiwi/edit_boot_config.sh"
        self.assertNotEqual(hook_path.stat().st_mode & 0o111, 0)
        hook = hook_path.read_text(encoding="utf-8")
        self.assertIn("GRUB_THEME_ASSET=usr/share/grub/themes/Lyra-OS/theme.txt", hook)
        self.assertIn('GRUB_THEME="/usr/share/grub/themes/Lyra-OS/theme.txt"', hook)
        # The hook must be conditional on the theme asset existing, not
        # assume it is always present.
        self.assertIn('if [ -s "$GRUB_THEME_ASSET" ]; then', hook)
        helper = (ROOT / "kiwi/test/build-and-run-vm.sh").read_text(encoding="utf-8")
        self.assertIn("IMAGE_INSTALLED_GRUB_THEME", helper)
        self.assertIn("IMAGE_INSTALLED_GRUB_DEFAULT", helper)
        self.assertIn('"$KIWI_DESC/edit_boot_config.sh"', helper)

    def test_vm_helper_can_build_without_destroying_existing_vm(self) -> None:
        helper = (ROOT / "kiwi/test/build-and-run-vm.sh").read_text(encoding="utf-8")
        self.assertIn("--build-only", helper)
        self.assertIn('--signing-key "$PACKAGE_SIGNING_KEYRING"', helper)
        self.assertIn(
            "build-only complete; existing VM disk and UEFI state were not changed",
            helper,
        )
        iso_ready = helper.index('echo "--- ISO ready:')
        build_only_exit = helper.index("build-only complete; existing VM disk")
        qemu_requirements = helper.index("for command in qemu-img qemu-system-x86_64")
        destructive_vm_reset = helper.rindex("\nstop_previous_vm\n")
        self.assertLess(build_only_exit, qemu_requirements)
        self.assertLess(iso_ready, destructive_vm_reset)

    def test_vm_helper_guards_host_loader_cache_during_kiwi_build(self) -> None:
        helper = (ROOT / "kiwi/test/build-and-run-vm.sh").read_text(encoding="utf-8")
        self.assertIn("host_loader_is_healthy", helper)
        self.assertIn("repair_host_loader_cache", helper)
        self.assertIn("start_loader_guard", helper)
        self.assertIn("stop_loader_guard", helper)
        self.assertIn("sudo -n ldconfig", helper)
        self.assertIn(
            "host loader recovery also failed after the KIWI error", helper
        )
        self.assertIn(
            "refusing post-build validation with an unhealthy host loader", helper
        )
        self.assertIn("for recovery_attempt in 1 2 3", helper)
        self.assertIn("loader guard recovery attempt", helper)
        self.assertIn("abort_loader_guarded_build", helper)
        self.assertIn(
            "build interrupted after the loader guard requested termination", helper
        )
        self.assertIn("printf '%(%H:%M:%S)T %s\\n' -1", helper)
        self.assertNotIn("\"$(date '+%H:%M:%S')\"", helper)
        self.assertLess(
            helper.index("start_loader_guard"), helper.index("run_privileged kiwi-ng")
        )
        self.assertGreater(
            helper.rindex("stop_loader_guard"), helper.index("run_privileged kiwi-ng")
        )

    def test_vm_helper_can_boot_installed_disk_without_iso_or_reset(self) -> None:
        helper = (ROOT / "kiwi/test/build-and-run-vm.sh").read_text(encoding="utf-8")
        self.assertIn("--boot-installed", helper)
        installed_branch = helper.index('if [ "$BOOT_INSTALLED" -eq 1 ]; then')
        installed_exit = helper.index('exit "$INSTALLED_QEMU_STATUS"')
        destructive_reset = helper.index('echo "--- deleting previous VM disk')
        self.assertLess(installed_branch, installed_exit)
        self.assertLess(installed_exit, destructive_reset)
        branch = helper[installed_branch:installed_exit]
        self.assertIn("-boot order=c,menu=on", branch)
        self.assertNotIn("-cdrom", branch)
        self.assertNotIn('rm -f "$DISK_IMG"', branch)
        self.assertIn("preserving VM disk and UEFI state", branch)
        self.assertIn('VM_MONITOR_SOCKET="$VM_DIR/qemu-monitor.sock"', helper)
        self.assertEqual(
            helper.count('-monitor "unix:$VM_MONITOR_SOCKET,server=on,wait=off"'),
            2,
        )
        self.assertIn('VM_ID_FILE="$VM_DIR/installation.uuid"', helper)
        self.assertEqual(helper.count('-uuid "$VM_UUID"'), 4)
        self.assertIn("load_vm_uuid", branch)
        self.assertNotIn('rm -f "$VM_ID_FILE"', branch)
        self.assertIn('VM_GUEST_EVIDENCE_FILE="$VM_DIR/upgrade-guest-evidence.jsonl"', helper)
        self.assertEqual(helper.count("name=org.lyraos.UpgradeEvidence"), 2)
        self.assertNotIn('rm -f "$VM_GUEST_EVIDENCE_FILE"', branch)

    def test_upgrade_rehearsal_trace_is_atomic_and_bound_to_vm_artifacts(self) -> None:
        tool = ROOT / "kiwi/test/rehearsal-trace.py"
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            disk, nvram, trace = root / "disk", root / "nvram", root / "trace.json"
            disk.write_bytes(b"disk")
            nvram.write_bytes(b"nvram")
            identity = "12345678-1234-4234-8234-123456789abc"
            base = [sys.executable, str(tool), "--trace", str(trace), "--uuid", identity, "--disk", str(disk), "--nvram", str(nvram)]
            subprocess.run([*base, "--mode", "live"], check=True)
            subprocess.run([*base, "--mode", "installed"], check=True)
            document = json.loads(trace.read_text(encoding="utf-8"))
            self.assertEqual(document["status"], "in-progress")
            self.assertEqual(document["qemu_launch_count"], 2)
            self.assertEqual([item["mode"] for item in document["launches"]], ["live", "installed"])
            # Keep the previous inode allocated; unlink may reuse it immediately.
            disk.rename(root / "previous-disk")
            disk.write_bytes(b"replacement")
            self.assertNotEqual(subprocess.run([*base, "--mode", "installed"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode, 0)

    def test_vm_helper_offers_bios_and_no_nvram_firmware_modes(self) -> None:
        helper = (ROOT / "kiwi/test/build-and-run-vm.sh").read_text(encoding="utf-8")
        self.assertIn("--bios) FIRMWARE_MODE=bios;", helper)
        self.assertIn("--no-nvram) FIRMWARE_MODE=uefi-no-nvram;", helper)
        self.assertIn("--secure-boot, --bios and --no-nvram are mutually exclusive", helper)
        # BIOS attaches no OVMF flash and skips the firmware file checks.
        self.assertIn('[ "$FIRMWARE_MODE" != bios ] && [ ! -r "$OVMF_CODE" ]', helper)
        self.assertIn('[ -n "$OVMF_VARS" ] && [ ! -f "$OVMF_VARS" ]', helper)
        # UEFI without NVRAM keeps the variable store read-only.
        self.assertIn('-drive if=pflash,format=raw,readonly=on,file="$OVMF_VARS"', helper)
        # Every QEMU launch splices the selected firmware and records the NVRAM
        # file only when one exists.
        self.assertEqual(helper.count('"${FIRMWARE_QEMU_ARGS[@]}"'), 2)
        self.assertEqual(helper.count('"${TRACE_NVRAM_ARGS[@]}"'), 2)
        self.assertIn('--mode live --disk "$DISK_IMG" "${TRACE_NVRAM_ARGS[@]}"', helper)
        self.assertIn('TRACE_NVRAM_ARGS=(--nvram "$OVMF_VARS")', helper)

    def test_upgrade_rehearsal_trace_accepts_bios_runs_without_nvram(self) -> None:
        tool = ROOT / "kiwi/test/rehearsal-trace.py"
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            disk, trace = root / "disk", root / "trace.json"
            disk.write_bytes(b"disk")
            identity = "12345678-1234-4234-8234-123456789abc"
            base = [sys.executable, str(tool), "--trace", str(trace), "--uuid", identity, "--disk", str(disk)]
            subprocess.run([*base, "--mode", "live"], check=True)
            subprocess.run([*base, "--mode", "installed"], check=True)
            document = json.loads(trace.read_text(encoding="utf-8"))
            self.assertIsNone(document["nvram_identity"])
            self.assertEqual(document["qemu_launch_count"], 2)

    def test_vm_helper_summarizes_rehearsal_without_launching_qemu(self) -> None:
        helper = (ROOT / "kiwi/test/build-and-run-vm.sh").read_text(encoding="utf-8")
        self.assertIn("--summarize-upgrade", helper)
        self.assertIn("LYRA_REHEARSAL_OBSERVER", helper)
        self.assertIn("upgrade-rehearsal-observations.json", helper)
        self.assertIn("--baseline-build-id lyra-release-16.1", helper)
        self.assertIn("--target-build-id lyra-release-16.2-beta.1", helper)

    def test_vm_helper_rejects_a_stale_published_installer(self) -> None:
        helper = (ROOT / "kiwi/test/build-and-run-vm.sh").read_text(encoding="utf-8")
        self.assertIn("grep -a -F 'bin/fish' \"$IMAGE_INSTALLER_SERVICE\"", helper)
        self.assertIn("grep -a -F '.bashrc' \"$IMAGE_INSTALLER_SERVICE\"", helper)
        self.assertNotIn('strings "$IMAGE_INSTALLER_SERVICE"', helper)
        self.assertIn("stale or incompatible installer RPM", helper)
        self.assertIn("build-source.txt", helper)

    def test_development_bootstrap_installs_obs_local_build_runner(self) -> None:
        bootstrap = (ROOT / "scripts/bootstrap-development.sh").read_text(
            encoding="utf-8"
        )
        self.assertIn("build rpm-build rpmdevtools rpmlint spec-cleaner osc", bootstrap)
        self.assertIn("git git-lfs gh osc build", bootstrap)

    def test_vm_helper_fully_extracts_squashfs_before_promoting_iso(self) -> None:
        helper = (ROOT / "kiwi/test/build-and-run-vm.sh").read_text(encoding="utf-8")
        extract_image = helper.index('-extract /LiveOS/squashfs.img "$ISO_SQUASHFS"')
        verify_rootfs = helper.index(
            "unsquashfs -processors 1 -no-xattrs -no-exit-code -f"
        )
        promote_iso = helper.index('echo "--- promoting new ISO')

        self.assertLess(extract_image, verify_rootfs)
        self.assertLess(verify_rootfs, promote_iso)
        self.assertIn("generated ISO contains an unreadable/corrupt live SquashFS", helper)
        self.assertIn("existing ISO contains an unreadable/corrupt live SquashFS", helper)
        self.assertIn("refusing to boot with --skip-build", helper)
        self.assertEqual(helper.count('validate_live_rootfs_homes "$SQUASHFS_VERIFY_DIR"'), 2)
        self.assertIn("refusing an ISO that may contain host build data", helper)
        self.assertEqual(helper.count('audit_live_rootfs \\'), 2)
        self.assertIn("generated-iso-security-audit.json", helper)
        self.assertIn("reused-iso-security-audit.json", helper)
        self.assertIn("failed the build-host data security audit", helper)

    def test_vm_helper_stages_description_without_python_bytecode(self) -> None:
        helper = (ROOT / "kiwi/test/build-and-run-vm.sh").read_text(encoding="utf-8")
        self.assertIn('BUILD_DESCRIPTION="$BUILD_DESCRIPTION_DIR"', helper)
        self.assertIn("-type d -name __pycache__ -prune -exec rm -rf -- {} +", helper)
        self.assertIn("-type f -name '*.pyc' -delete", helper)
        self.assertLess(
            helper.index("-type f -name '*.pyc' -delete"),
            helper.index('echo "--- building ISO with kiwi-ng'),
        )

    def test_image_uses_standard_gnome_gtk_for_new_users(self) -> None:
        override = (
            ROOT
            / "kiwi/root/usr/share/glib-2.0/schemas/zz-lyra-desktop-wallpaper.gschema.override"
        ).read_text(encoding="utf-8")
        self.assertNotIn("gtk-theme=", override)
        self.assertNotIn("color-scheme=", override)
        self.assertIn("2702-dawn.png", override)
        self.assertFalse((ROOT / "kiwi/root/etc/skel/.config/gtk-4.0/gtk.css").exists())
        helper = (ROOT / "kiwi/test/build-and-run-vm.sh").read_text(encoding="utf-8")
        self.assertIn("overrides the standard GNOME GTK theme", helper)
        self.assertNotIn("lyra-dawn.png", helper)

    def test_vm_helper_keeps_build_output_outside_the_source_checkout(self) -> None:
        helper = (ROOT / "kiwi/test/build-and-run-vm.sh").read_text(encoding="utf-8")
        alpha6 = (ROOT / "scripts/build-desktop-alpha6.sh").read_text(encoding="utf-8")
        alpha7 = (ROOT / "scripts/build-desktop-alpha7.sh").read_text(encoding="utf-8")
        upload = (ROOT / "scripts/upload-desktop-alpha6-sourceforge.sh").read_text(
            encoding="utf-8"
        )
        safe_default = "/var/tmp/lyraos-desktop-test-$(id -u)"
        self.assertIn("Work directory must be outside the repository", helper)
        self.assertNotIn('$KIWI_DESC/.kiwi/test-$CURRENT_UID', helper)
        self.assertIn(safe_default, alpha6)
        self.assertIn("build-desktop-alpha6.sh", alpha7)
        self.assertIn(safe_default, upload)

    def test_export_is_derived_from_canonical_kiwi_without_duplicate_package_list(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "export"
            real_git = image_build.git
            with mock.patch.object(
                image_build,
                "git",
                side_effect=lambda *args: "" if args[0] == "status" else real_git(*args),
            ):
                image_build.export(self.manifest, destination, "HEAD", allow_dirty=False)
            image_build.verify_export(self.manifest, destination)
            canonical = ET.parse(ROOT / "kiwi/config.xml").getroot()
            exported = ET.parse(destination / self.manifest.description).getroot()
            canonical_packages = [node.attrib["name"] for node in canonical.findall("packages/package")]
            exported_packages = [node.attrib["name"] for node in exported.findall("packages/package")]
            self.assertEqual(exported_packages, canonical_packages)
            self.assertFalse((destination / "_multibuild").exists())
            self.assertEqual(
                image_build.sha256(
                    destination / "keys/obs-package-signing-keyring.asc"
                ),
                image_build.sha256(image_build.PACKAGE_SIGNING_KEYRING),
            )
            self.assertEqual(
                image_build.sha256(destination / "config.xml"),
                image_build.sha256(ROOT / "kiwi/config.xml"),
            )
            source = json.loads((destination / "build-source.json").read_text(encoding="utf-8"))
            self.assertRegex(source["commit"], r"^[0-9a-f]{40}$")
            self.assertFalse(source["dirty"])
            self.assertTrue((destination / "root.tar.gz").is_file())

    def test_root_archive_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            first = Path(temporary) / "first"
            second = Path(temporary) / "second"
            real_git = image_build.git
            with mock.patch.object(
                image_build,
                "git",
                side_effect=lambda *args: "" if args[0] == "status" else real_git(*args),
            ):
                image_build.export(self.manifest, first, "HEAD", allow_dirty=False)
                image_build.export(self.manifest, second, "HEAD", allow_dirty=False)
            self.assertEqual(
                image_build.sha256(first / "root.tar.gz"),
                image_build.sha256(second / "root.tar.gz"),
            )

    def test_export_refuses_nonempty_destination(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary)
            (destination / "existing").write_text("keep", encoding="utf-8")
            with self.assertRaisesRegex(image_build.PolicyError, "not empty"):
                image_build.export(self.manifest, destination, "HEAD", allow_dirty=True)

    def test_dirty_inspection_export_cannot_pass_verification(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "export"
            real_git = image_build.git
            with mock.patch.object(
                image_build,
                "git",
                side_effect=lambda *args: " M kiwi/config.xml" if args[0] == "status" else real_git(*args),
            ):
                image_build.export(self.manifest, destination, "HEAD", allow_dirty=True)
            with self.assertRaisesRegex(image_build.PolicyError, "source identity"):
                image_build.verify_export(self.manifest, destination)


class ArtifactTests(unittest.TestCase):
    def alpha8_release_file(self, directory: Path) -> Path:
        path = directory / "release-alpha8.toml"
        path.write_text(
            """[release]
version = "1.0"\nbase_distribution = "opensuse-leap"\nbase_version = "16.1"
stage = "alpha"
iteration = 8
codename = "Odisseia"
codename_id = "odisseia"
image_name = "lyra-os"
architecture = "x86_64"
""",
            encoding="utf-8",
        )
        return path

    def create_artifacts(
        self, directory: Path, release_file: Path = image_build.RELEASE
    ) -> None:
        (directory / "lyra.iso").write_bytes(b"iso")
        (directory / "lyra.iso.manifest.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "version": image_build.version_id(release_file),
                    "source": {"commit": "a" * 40, "dirty": False},
                    "iso": {
                        "filename": "lyra.iso",
                        "sha256": image_build.sha256(directory / "lyra.iso"),
                    },
                }
            )
            + "\n",
            encoding="utf-8",
        )
        (directory / "lyra.packages").write_text(
            "fina|(none)|0.4.0|12.1|x86_64|obs://build.opensuse.org/"
            "home:rodrigosbrito:fina/repo/revision-fina|MIT\n",
            encoding="utf-8",
        )
        (directory / "lyra.verified").write_text("verified\n", encoding="utf-8")
        (directory / "lyra.report").write_text("<report/>\n", encoding="utf-8")
        (directory / "lyra.iso.sha256").write_text(
            "checksum  lyra.iso\n", encoding="utf-8"
        )
        (directory / "lyra.iso.sha256.asc").write_text(
            "signature\n", encoding="utf-8"
        )
        (directory / "lyra.cdx.json").write_text("{}\n", encoding="utf-8")
        (directory / "lyra.spdx.json").write_text("{}\n", encoding="utf-8")

    def create_test_results(
        self,
        manifest: image_build.Manifest,
        directory: Path,
        release_file: Path = image_build.RELEASE,
    ) -> list[str]:
        results = []
        for name in image_build.required_test_result_names(manifest, release_file):
            path = directory / f"{name}.json"
            if name == "obs-repositories":
                document = {
                    "schema": 1,
                    "status": "passed",
                    "projects": [{"packages": ["fina"], "targets": ["Leap"]}],
                }
            elif name == "hardware-matrix":
                document = {
                    "schema": 1,
                    "status": "passed",
                    "mode": "hardware-matrix",
                    "iso": {
                        "filename": "lyra.iso",
                        "sha256": image_build.sha256(directory / "lyra.iso"),
                    },
                    "coverage": {
                        "desktops": 1,
                        "notebooks": 2,
                        "cpu_vendors": ["amd", "intel"],
                        "gpu_vendors": ["amd", "intel"],
                    },
                    "scenarios": [{"machine": str(index)} for index in range(3)],
                }
            else:
                modes = {
                    "live-session": "live-session",
                    "installer": "installer",
                    "first-boot": "first-boot",
                    "uefi-secure-boot": "uefi-secure-boot",
                    "rollback": "rollback",
                    "i18n": "i18n",
                }
                document = {
                    "schema": 1,
                    "status": "passed",
                    "mode": modes[name],
                    "checks": [{"id": "fixture", "status": "passed"}],
                }
                if name == "rollback":
                    document["phase"] = "rollback-verified"
                elif name == "i18n":
                    document.update(locales=["en-US", "pt-BR", "es-ES"], fallback="en-US")
            path.write_text(json.dumps(document) + "\n", encoding="utf-8")
            results.append(f"{name}={path}")
        return results

    def test_manifest_hashes_all_evidence_and_records_exact_package_sources(self) -> None:
        manifest = image_build.Manifest.load()
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            self.create_artifacts(directory)
            output = directory / "manifest.json"
            tests = self.create_test_results(manifest, directory)
            real_git = image_build.git
            with mock.patch.object(
                image_build,
                "git",
                side_effect=lambda *args: "" if args[0] == "status" else real_git(*args),
            ):
                image_build.artifact_manifest(manifest, directory, output, tests)
            document = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(
                set(document["artifacts"]),
                set(image_build.required_artifact_roles(manifest, image_build.RELEASE)),
            )
            # Alpha bundles carry no detached signature (ADR 0005); every later
            # stage, including the current RC 1, must record it.
            signed = image_build.release_values(image_build.RELEASE)["stage"] != "alpha"
            self.assertEqual("checksum_signature" in document["artifacts"], signed)
            self.assertEqual(document["packages"][0]["license"], "MIT")
            self.assertIn("revision-fina", document["packages"][0]["source"])
            self.assertEqual(
                set(document["test_results"]),
                set(image_build.required_test_result_names(manifest, image_build.RELEASE)),
            )
            self.assertFalse(document["source"]["dirty"])
            self.assertEqual(document["source"]["commit"], "a" * 40)

    def test_manifest_rejects_iso_build_manifest_with_wrong_checksum(self) -> None:
        manifest = image_build.Manifest.load()
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            self.create_artifacts(directory)
            build_manifest_path = directory / "lyra.iso.manifest.json"
            build_manifest = json.loads(build_manifest_path.read_text(encoding="utf-8"))
            build_manifest["iso"]["sha256"] = "0" * 64
            build_manifest_path.write_text(
                json.dumps(build_manifest) + "\n", encoding="utf-8"
            )
            with self.assertRaisesRegex(
                image_build.PolicyError, "does not match the candidate ISO"
            ):
                image_build.artifact_manifest(
                    manifest,
                    directory,
                    directory / "manifest.json",
                    self.create_test_results(manifest, directory),
                )

    def test_alpha_manifest_accepts_checksum_without_detached_signature(self) -> None:
        manifest = image_build.Manifest.load()
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            release_file = self.alpha8_release_file(directory)
            self.create_artifacts(directory, release_file=release_file)
            (directory / "lyra.iso.sha256.asc").unlink()
            output = directory / "manifest.json"
            tests = self.create_test_results(manifest, directory, release_file=release_file)
            real_git = image_build.git
            with mock.patch.object(
                image_build,
                "git",
                side_effect=lambda *args: "" if args[0] == "status" else real_git(*args),
            ):
                image_build.artifact_manifest(
                    manifest, directory, output, tests, release_file=release_file
                )
            document = json.loads(output.read_text(encoding="utf-8"))
            self.assertNotIn("checksum_signature", document["artifacts"])

    def test_alpha8_requires_i18n_and_retires_the_hardware_matrix(self) -> None:
        manifest = image_build.Manifest.load()
        with tempfile.TemporaryDirectory() as temporary:
            release_file = self.alpha8_release_file(Path(temporary))
            required = set(image_build.required_test_result_names(manifest, release_file))
        self.assertEqual(
            required,
            (set(manifest.required_test_results) - {"hardware-matrix"}) | {"i18n"},
        )
        for retired in ("hardware-matrix", "upgrade-rehearsal", "eca-digital", "feature-freeze"):
            self.assertNotIn(retired, required)

    def test_i18n_gate_requires_the_fixed_three_locale_scope(self) -> None:
        i18n = {
            "schema": 1,
            "status": "passed",
            "mode": "i18n",
            "checks": [{"id": "coverage", "status": "passed"}],
            "locales": ["en-US", "pt-BR", "es-ES"],
            "fallback": "en-US",
        }
        with tempfile.TemporaryDirectory() as temporary:
            iso = Path(temporary) / "candidate.iso"
            iso.write_bytes(b"iso")
            image_build.validate_test_result("i18n", i18n, iso_path=iso)
            i18n["fallback"] = "pt-BR"
            with self.assertRaisesRegex(image_build.PolicyError, "en-US, pt-BR and es-ES"):
                image_build.validate_test_result("i18n", i18n, iso_path=iso)

    def test_retired_alpha8_results_are_not_accepted_as_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            iso = Path(temporary) / "candidate.iso"
            iso.write_bytes(b"iso")
            for name in ("upgrade-rehearsal", "eca-digital", "feature-freeze"):
                document = {
                    "schema": 1,
                    "status": "passed",
                    "mode": name,
                    "checks": [{"id": "fixture", "status": "passed"}],
                }
                with self.assertRaisesRegex(image_build.PolicyError, "mode"):
                    image_build.validate_test_result(name, document, iso_path=iso)

    def test_beta_manifest_rejects_missing_detached_signature(self) -> None:
        manifest = image_build.Manifest.load()
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            self.create_artifacts(directory)
            (directory / "lyra.iso.sha256.asc").unlink()
            output = directory / "manifest.json"
            tests = self.create_test_results(manifest, directory)
            real_release_values = image_build.release_values

            def beta_release(path: Path = image_build.RELEASE) -> dict[str, object]:
                values = real_release_values(path)
                return {**values, "stage": "beta", "iteration": 1}

            with mock.patch.object(image_build, "release_values", side_effect=beta_release):
                with self.assertRaisesRegex(
                    image_build.PolicyError, "checksum signature.*found 0"
                ):
                    image_build.artifact_manifest(manifest, directory, output, tests)

    def test_manifest_rejects_missing_or_failed_release_evidence(self) -> None:
        manifest = image_build.Manifest.load()
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            self.create_artifacts(directory)
            failed = directory / "obs.json"
            failed.write_text('{"schema":1,"status":"failed"}\n', encoding="utf-8")
            with self.assertRaisesRegex(image_build.PolicyError, "did not pass"):
                image_build.artifact_manifest(
                    manifest,
                    directory,
                    directory / "manifest.json",
                    [f"obs-repositories={failed}"],
                )

    def test_hardware_matrix_with_a_single_machine_still_passes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            iso = Path(temporary) / "lyra.iso"
            iso.write_bytes(b"iso payload")
            result = image_build.validate_test_result(
                "hardware-matrix",
                {
                    "schema": 1,
                    "status": "passed",
                    "mode": "hardware-matrix",
                    "iso": {
                        "filename": iso.name,
                        "sha256": image_build.sha256(iso),
                    },
                    "coverage": {
                        "desktops": 1,
                        "notebooks": 0,
                        "cpu_vendors": ["amd"],
                        "gpu_vendors": ["amd"],
                        "gap": ["notebooks<2", "cpu:intel", "gpu:intel"],
                    },
                    "scenarios": [{"machine": "only-physical-machine"}],
                },
                iso_path=iso,
            )
            self.assertEqual(result["coverage"]["gap"], ["notebooks<2", "cpu:intel", "gpu:intel"])

    def test_manifest_rejects_empty_passed_or_mislabeled_evidence(self) -> None:
        manifest = image_build.Manifest.load()
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            self.create_artifacts(directory)
            empty = directory / "empty.json"
            empty.write_text('{"schema":1,"status":"passed"}\n', encoding="utf-8")
            with self.assertRaisesRegex(image_build.PolicyError, "mode"):
                image_build.validate_test_result(
                    "first-boot",
                    json.loads(empty.read_text(encoding="utf-8")),
                    iso_path=directory / "lyra.iso",
                )


if __name__ == "__main__":
    unittest.main()
