"""Tests for the sys-kernel helper of sys_kernel (GRUB entry parsing, boot plan, arguments)."""

import importlib.machinery
import io
import importlib.util
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
loader = importlib.machinery.SourceFileLoader("sys_kernel", str(ROOT / "roles/sys_kernel/files/sys-kernel"))
spec = importlib.util.spec_from_loader("sys_kernel", loader)
sk = importlib.util.module_from_spec(spec)
loader.exec_module(sk)

UUID = "0b5c3a52-1c4e-4d7e-9a43-0c1f3f0d9e11"


def entry(title, entry_id, kernel, indent="\t"):
    # Shape of util/grub.d/10_linux.in linux_entry() output (grub2 2.12).
    return (
        f"{indent}menuentry '{title}' --class ubuntu --class gnu-linux --class gnu --class os "
        f"$menuentry_id_option '{entry_id}' {{\n"
        f"{indent}\trecordfail\n"
        f"{indent}\tload_video\n"
        f"{indent}\tif [ x$feature_platform_search_hint = xy ]; then\n"
        f"{indent}\t  search --no-floppy --fs-uuid --set=root {UUID}\n"
        f"{indent}\tfi\n"
        f"{indent}\tlinux\t{kernel} root=UUID={UUID} ro plymouth.enable=0\n"
        f"{indent}\tinitrd\t{kernel.replace('vmlinuz', 'initrd.img')}\n"
        f"{indent}}}\n"
    )


def grub_cfg(releases, prefix="/boot", submenu=True):
    out = [
        "function savedefault {\n\tif [ -z \"${boot_once}\" ]; then\n\t  saved_entry=\"${chosen}\"\n\tfi\n}\n",
        "### BEGIN /etc/grub.d/10_linux ###\n",
    ]
    indent = "\t" if submenu else ""
    if submenu:
        out.append(entry("Ubuntu", f"gnulinux-simple-{UUID}", f"{prefix}/vmlinuz-{releases[0]}", indent=""))
        out.append(f"submenu 'Advanced options for Ubuntu' $menuentry_id_option 'gnulinux-advanced-{UUID}' {{\n")
    for release in releases:
        out.append(entry(f"Ubuntu, with Linux {release}", f"gnulinux-{release}-advanced-{UUID}",
                         f"{prefix}/vmlinuz-{release}", indent))
        out.append(entry(f"Ubuntu, with Linux {release} (recovery mode)", f"gnulinux-{release}-recovery-{UUID}",
                         f"{prefix}/vmlinuz-{release}", indent))
    if submenu:
        out.append("}\n")
    out.append("### END /etc/grub.d/10_linux ###\n")
    out.append(f"menuentry 'UEFI Firmware Settings' $menuentry_id_option 'uefi-firmware' {{\n\tfwsetup\n}}\n")
    return "".join(out)


RELEASES = ["7.3.5-custom1", "7.0.0-44-generic", "7.0.0-43-generic", "6.18.64-custom1"]


def path(release, submenu=True):
    leaf = f"gnulinux-{release}-advanced-{UUID}"
    return f"gnulinux-advanced-{UUID}>{leaf}" if submenu else leaf


class ParseTest(unittest.TestCase):
    def test_submenu_with_boot_in_root(self):
        entries = sk.parse_grub_cfg(grub_cfg(RELEASES))
        self.assertEqual(entries, {r: path(r) for r in RELEASES})

    def test_separate_boot_partition(self):
        # raid0 netboot profile: /boot is its own filesystem, paths are /vmlinuz-*.
        entries = sk.parse_grub_cfg(grub_cfg(RELEASES, prefix=""))
        self.assertEqual(entries, {r: path(r) for r in RELEASES})

    def test_submenu_disabled(self):
        entries = sk.parse_grub_cfg(grub_cfg(RELEASES, submenu=False))
        self.assertEqual(entries, {r: path(r, submenu=False) for r in RELEASES})

    def test_newest_distro(self):
        self.assertEqual(sk.newest(["7.0.0-9-generic", "7.0.0-44-generic", "7.0.0-43-generic"]), "7.0.0-44-generic")
        self.assertEqual(sk.newest(["6.12.48+deb13-amd64", "6.12.57+deb13-amd64"]), "6.12.57+deb13-amd64")
        self.assertIsNone(sk.newest([]))


def state(**kw):
    st = {
        "running": "7.0.0-44-generic",
        "entries": {r: path(r) for r in RELEASES},
        "saved_entry": "",
        "next_entry": "",
        "custom": ["6.18.64-custom1", "7.3.5-custom1"],
        "distro": "7.0.0-44-generic",
    }
    st.update(kw)
    return st


class PlanTest(unittest.TestCase):
    def test_first_trial_pins_running_kernel_first(self):
        msg, cmds = sk.plan_boot(state(), "6.18.64-custom1", permanent=False)
        self.assertTrue(msg.startswith("trial:"))
        self.assertEqual(cmds, [["grub-set-default", path("7.0.0-44-generic")],
                                ["grub-reboot", path("6.18.64-custom1")]])

    def test_trial_keeps_valid_saved_entry(self):
        msg, cmds = sk.plan_boot(state(saved_entry=path("7.0.0-44-generic")), "6.18.64-custom1", permanent=False)
        self.assertEqual(cmds, [["grub-reboot", path("6.18.64-custom1")]])

    def test_stale_saved_entry_is_replaced_before_trial(self):
        msg, cmds = sk.plan_boot(state(saved_entry=path("6.8.0-1-generic")), "7.3.5-custom1", permanent=False)
        self.assertEqual(cmds[0], ["grub-set-default", path("7.0.0-44-generic")])

    def test_trial_already_armed(self):
        st = state(saved_entry=path("7.0.0-44-generic"), next_entry=path("6.18.64-custom1"))
        msg, cmds = sk.plan_boot(st, "6.18.64-custom1", permanent=False)
        self.assertTrue(msg.startswith("unchanged:"))
        self.assertEqual(cmds, [])

    def test_running_release_is_promoted(self):
        st = state(running="6.18.64-custom1", saved_entry=path("7.0.0-44-generic"))
        msg, cmds = sk.plan_boot(st, "6.18.64-custom1", permanent=False)
        self.assertEqual(cmds, [["grub-set-default", path("6.18.64-custom1")]])

    def test_permanent_switch_to_distro(self):
        st = state(running="6.18.64-custom1", saved_entry=path("6.18.64-custom1"))
        msg, cmds = sk.plan_boot(st, "7.0.0-44-generic", permanent=True)
        self.assertEqual(cmds, [["grub-set-default", path("7.0.0-44-generic")]])

    def test_unchanged_default(self):
        msg, cmds = sk.plan_boot(state(saved_entry=path("7.3.5-custom1")), "7.3.5-custom1", permanent=False)
        self.assertTrue(msg.startswith("unchanged:"))
        self.assertEqual(cmds, [])

    def test_default_clears_other_pending_trial(self):
        st = state(saved_entry=path("7.3.5-custom1"), next_entry=path("6.18.64-custom1"))
        msg, cmds = sk.plan_boot(st, "7.3.5-custom1", permanent=False)
        self.assertEqual(cmds, [["grub-editenv", str(sk.GRUBENV), "unset", "next_entry"]])

    def test_missing_entry_fails(self):
        with self.assertRaises(SystemExit):
            sk.plan_boot(state(), "7.4.1-custom1", permanent=False)


class ArgumentTest(unittest.TestCase):
    def setUp(self):
        self.seen = []
        self.orig_state = sk.state
        sk.state = lambda source_name: self.seen.append(source_name) or state(saved_entry=path("7.3.5-custom1"))

    def tearDown(self):
        sk.state = self.orig_state

    def test_default_source_name(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(sk.main(["sys-kernel", "state"]), 0)
        self.assertEqual(self.seen, ["linux-custom"])

    def test_source_name_option(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(sk.main(["sys-kernel", "--source-name", "linux-example", "boot", "7.3.5-custom1"]), 0)
        self.assertEqual(self.seen, ["linux-example"])
        self.assertTrue(out.getvalue().startswith("unchanged:"))

    def test_unknown_arguments(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(sk.main(["sys-kernel", "--source-name"]), 2)
            self.assertEqual(sk.main(["sys-kernel", "boot", "7.3.5-custom1", "--force"]), 2)


if __name__ == "__main__":
    unittest.main()
