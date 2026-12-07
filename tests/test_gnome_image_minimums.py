import importlib.util
from pathlib import Path
import unittest
import tempfile
import json
import xml.etree.ElementTree as ET
from unittest.mock import call, patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('minimums', ROOT / 'kiwi/root/usr/libexec/lyra/check-gnome-image.py')
minimums = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(minimums)


class MinimumsTests(unittest.TestCase):
    def image_packages(self):
        root = ET.parse(ROOT / 'kiwi/config.xml').getroot()
        return {node.attrib['name'] for group in root.findall('packages')
                if group.attrib.get('type') == 'image' and 'profiles' not in group.attrib
                for node in group.findall('package')}

    def test_required_minimums_are_explicit_in_the_gnome_image(self):
        # onlyRequired must not rely on optional frontends or incidental RPM deps.
        self.assertEqual(set(minimums.MINIMUMS) - self.image_packages(), set())

    def test_gnome_image_passes_without_the_optional_terminal_frontend(self):
        included = self.image_packages() | {'gnome-shell'}  # GNOME pattern dependency
        def installed(package):
            if package not in included:
                raise minimums.subprocess.CalledProcessError(1, ['rpm', '-q', package])
            return '48.8' if package == 'gnome-shell' else minimums.MINIMUMS[package]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for uuid in minimums.SUITE_UUIDS:
                extension = root / uuid
                extension.mkdir()
                (extension / 'metadata.json').write_text(json.dumps({
                    'uuid': uuid, 'lyra-suite-api': 1, 'shell-version': ['48']}))
            with patch.object(minimums, 'installed_version', side_effect=installed) as query, \
                    patch.object(minimums, 'Path', return_value=root):
                minimums.main()
            self.assertNotIn(call('vega-cli'), query.call_args_list)

    def test_real_rpm_comparison_rejects_stale_and_prerelease_versions(self):
        self.assertTrue(minimums.version_at_least('5.1.34', '5.1.34'))
        self.assertTrue(minimums.version_at_least('5.1.100', '5.1.34'))
        self.assertFalse(minimums.version_at_least('5.1.33', '5.1.34'))
        self.assertFalse(minimums.version_at_least('5.1.34~rc1', '5.1.34'))

    def test_rejects_firefox_handoff_packages_before_the_data_loss_fix(self):
        for package, stale in (
            ('lyra-downloads', '0.1.0'),
            ('lyra-downloads', '0.1.1'),
            ('lyra-downloads-firefox-integration', '0.1.1'),
            ('lyra-downloads-firefox-integration', '0.1.2~rc1'),
            ('lyra-firefox-ext', '0.1.0'),
        ):
            with self.subTest(package=package, version=stale):
                def installed(name):
                    return stale if name == package else minimums.MINIMUMS[name]
                with patch.object(minimums, 'installed_version', side_effect=installed):
                    with self.assertRaisesRegex(ValueError, package + ': need >='):
                        minimums.main()

    def test_rejects_libreoffice_branding_without_the_about_dialog_logos(self):
        # 1.0.0 left the libreoffice symlinks intro-highres.png, shell/logo.svg
        # and shell/logo_inverted.svg dangling (lyraos-desktop-theme#22).
        for stale in ('1.0.0', '1.0.1~rc1'):
            with self.subTest(version=stale):
                def installed(name):
                    return stale if name == 'libreoffice-branding-Lyra' else minimums.MINIMUMS[name]
                with patch.object(minimums, 'installed_version', side_effect=installed):
                    with self.assertRaisesRegex(ValueError, 'libreoffice-branding-Lyra: need >='):
                        minimums.main()

    def test_missing_firefox_native_host_fails_before_image_finalization(self):
        def installed(package):
            if package == 'lyra-downloads-firefox-integration':
                raise minimums.subprocess.CalledProcessError(1, ['rpm', '-q', package])
            return minimums.MINIMUMS[package]
        with patch.object(minimums, 'installed_version', side_effect=installed):
            with self.assertRaises(minimums.subprocess.CalledProcessError):
                minimums.main()

    def test_no_macro_or_lua_interpolation_from_versions(self):
        with patch.object(minimums.subprocess, 'check_output') as command:
            for version in ['%{lua:print(1)}', '\"); print(1)', '1\n2', '']:
                with self.assertRaises(ValueError):
                    minimums.version_at_least(version, '1')
            command.assert_not_called()

    def test_rejects_base_extension_without_shell_48_support(self):
        base = {'uuid': 'desktop-icons@lyraos.com.br', 'lyra-suite-api': 1, 'shell-version': ['45', '46', '47']}
        with self.assertRaises(ValueError):
            minimums.check_extension('48.5', base, base['uuid'])
        minimums.check_extension('48.5', dict(base, **{'shell-version': ['48']}), base['uuid'])
        with self.assertRaises(ValueError):
            minimums.check_extension('50.0', base, base['uuid'])

    def test_missing_package_and_stale_version_fail_closed(self):
        with patch.object(minimums, 'installed_version', return_value='5.1.33'):
            with self.assertRaisesRegex(ValueError, 'vega-gtk'):
                minimums.main()
        with patch.object(minimums, 'installed_version', side_effect=minimums.subprocess.CalledProcessError(1, 'rpm')):
            with self.assertRaises(minimums.subprocess.CalledProcessError):
                minimums.main()

    def test_dashboard_refresh_rejects_stale_and_prerelease_vega(self):
        # 5.2.0 replaces the GTK frontend with the Tauri port (vega#159);
        # 5.3.0 adds parental controls (vega#160); 5.3.2 explains a missing
        # Bluetooth adapter and stops flagging unavailable services
        # (vega#161, vega#163); 5.3.3 stops WebKitWebProcess from aborting
        # with heap corruption on exit (vega#166); 5.8.0 is the RC 3 Vega with
        # the diagnostics, security, cleanup and weekly check (vega#173).
        for version in ('5.1.37', '5.1.39', '5.1.40~rc1', '5.1.41', '5.1.47', '5.2.0~rc1', '5.2.0', '5.3.0', '5.3.1', '5.3.2', '5.3.3', '5.5.0', '5.7.0', '5.8.0~rc1'):
            with self.subTest(version=version):
                def installed(package):
                    return version if package == 'vega-gtk' else minimums.MINIMUMS[package]
                with patch.object(minimums, 'installed_version', side_effect=installed):
                    with self.assertRaisesRegex(ValueError, 'vega-gtk: need >= 5.8.0'):
                        minimums.main()

    def test_preparation_rejects_daemon_before_recovery_release(self):
        # 5.1.32 recovered the first-boot preparation; 5.1.38 stops it from
        # pulling network-online into every boot (#168); 5.1.39 reports the
        # real active firewall zone (vegad#83); 5.1.40 installs the integrated
        # GPU Vulkan driver with NVIDIA so the dGPU can suspend (vegad#78);
        # 5.1.41 reads the firewall zone in the broker (vegad#90); 5.1.42 adds
        # supervised accounts (vegad#92); 5.1.44 stops Bluetooth.Status from
        # hanging without an adapter (vegad#93, vegad#94); 5.1.45 makes
        # Update all finish cross-repository updates (vegad#95); 5.1.46 keeps
        # accented NetworkManager names intact (vegad#96); 5.1.47 asks for the
        # password once per Flatpak queue (vegad#97); 5.1.48 stops
        # vegad-trusted-keys from failing on every vegad update (vegad#99);
        # 5.6.2 is the RC 3 daemon: diagnostics, weekly check and the silent
        # reads over SSH (vegad#111, #112, #113).
        for version in ('5.1.26', '5.1.31', '5.1.32', '5.1.37', '5.1.38', '5.1.39', '5.1.40', '5.1.41', '5.1.42', '5.1.43', '5.1.44', '5.1.45', '5.1.46', '5.1.47', '5.1.48', '5.5.0', '5.6.0', '5.6.1', '5.6.2~rc1'):
            with self.subTest(version=version):
                def installed(package):
                    return version if package == 'vegad' else minimums.MINIMUMS[package]
                with patch.object(minimums, 'installed_version', side_effect=installed):
                    with self.assertRaisesRegex(ValueError, 'vegad: need >= 5.6.2'):
                        minimums.main()

    def test_shell_shutdown_fix_rejects_older_sheliak(self):
        # 2.0.3 fixed the shutdown path; 2.0.5 stops Dock._redisplay from
        # destroying live PopupMenus (gnome-shell invalid_closure_notify abort);
        # 2.0.6 makes menus, search and pins respect parental controls;
        # 2.0.7 ships the Win+V clipboard history (clipboard@lyraos.com.br);
        # 2.0.8 ships the Super+F1 shortcut list (shortcuts@lyraos.com.br);
        # 2.0.9 ships Super+Shift+T, copy the text of a screen area;
        # 2.1.0 ships Lyra Encaixe (snap@lyraos.com.br) on Super+arrows.
        for version in ('2.0.1', '2.0.2', '2.0.3', '2.0.4', '2.0.5', '2.0.6', '2.0.7', '2.0.8', '2.0.9',
                        '2.1.0~rc1'):
            with self.subTest(version=version):
                def installed(package):
                    return version if package == 'sheliak' else minimums.MINIMUMS[package]
                with patch.object(minimums, 'installed_version', side_effect=installed):
                    with self.assertRaisesRegex(ValueError, 'sheliak: need >= 2.1.0'):
                        minimums.main()

    def test_packagekit_coexistence_rejects_old_updater(self):
        for version in ('0.2.3', '0.2.4', '0.2.5', '0.2.8', '0.2.9~rc1'):
            with self.subTest(version=version):
                def installed(package):
                    return version if package == 'lyra-upgrade' else minimums.MINIMUMS[package]
                with patch.object(minimums, 'installed_version', side_effect=installed):
                    with self.assertRaisesRegex(ValueError, 'lyra-upgrade: need >= 0.2.9'):
                        minimums.main()

    def test_grub_persistence_rejects_old_theme(self):
        for version in ('1.9.3', '1.9.4~rc1', '1.9.4', '1.10.0', '1.10.1~rc1'):
            with self.subTest(version=version):
                def installed(package):
                    return version if package == 'lyra-os-theme' else minimums.MINIMUMS[package]
                with patch.object(minimums, 'installed_version', side_effect=installed):
                    with self.assertRaisesRegex(ValueError, 'lyra-os-theme: need >= 1.10.1'):
                        minimums.main()

    def test_virtualization_and_firefox_theme_minimums_are_enforced(self):
        for package in ('lyra-vms', 'lyra-firefox-theme'):
            with self.subTest(package=package):
                def installed(name):
                    return '0.0.9' if name == package else minimums.MINIMUMS[name]
                with patch.object(minimums, 'installed_version', side_effect=installed):
                    with self.assertRaisesRegex(ValueError, package + ': need >= 0.1.0'):
                        minimums.main()
