"""Tests for the ufw-docker block of sys_ufw_docker.

The netns test loads the rendered block into a throwaway network namespace
with iptables-restore --noflush, the way ufw loads after.rules, for IPv4 and
IPv6. It is skipped where unprivileged namespaces are not available.
"""

import shutil
import subprocess
import unittest
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

ROLE = Path(__file__).resolve().parents[2] / "roles/sys_ufw_docker"


def render(prefix):
    env = Environment(loader=FileSystemLoader(ROLE / "templates"), undefined=StrictUndefined, trim_blocks=True)
    variables = yaml.safe_load((ROLE / "defaults/main.yaml").read_text())
    variables["sys_ufw_docker_trusted_interfaces"] = ["vpn0"]
    return env.get_template("ufw-docker.rules.j2").render(chain_prefix=prefix, **variables)


class BlockTest(unittest.TestCase):
    def test_ipv4_block(self):
        block = render("ufw")
        lines = [line for line in block.splitlines() if line.startswith("-A DOCKER-USER")]
        self.assertEqual(
            lines,
            [
                "-A DOCKER-USER -j ufw-user-forward",
                "-A DOCKER-USER -m conntrack --ctstate RELATED,ESTABLISHED -j RETURN",
                "-A DOCKER-USER -m conntrack --ctstate INVALID -j DROP",
                "-A DOCKER-USER -i docker0 -j RETURN",
                "-A DOCKER-USER -i br-+ -j RETURN",
                "-A DOCKER-USER -i vpn0 -j RETURN",
                "-A DOCKER-USER -o docker0 -m conntrack --ctstate NEW -j ufw-docker-logging-deny",
                "-A DOCKER-USER -o br-+ -m conntrack --ctstate NEW -j ufw-docker-logging-deny",
                "-A DOCKER-USER -j RETURN",
            ],
        )
        self.assertNotIn("10.0.0.0/8", block)
        self.assertTrue(block.rstrip().endswith("COMMIT"))

    def test_ipv6_block_uses_ufw6_chains(self):
        block = render("ufw6")
        self.assertIn(":ufw6-user-forward - [0:0]", block)
        self.assertIn("-A DOCKER-USER -j ufw6-user-forward", block)
        self.assertNotIn(" ufw-", block)


def netns_available():
    if not shutil.which("unshare") or not shutil.which("iptables-restore"):
        return False
    return subprocess.run(["unshare", "-rn", "iptables", "-S"], capture_output=True).returncode == 0


@unittest.skipUnless(netns_available(), "needs unshare -rn and iptables")
class NetnsTest(unittest.TestCase):
    def test_block_loads_like_ufw_and_reload_replaces_it(self):
        for exe, prefix in (("iptables", "ufw"), ("ip6tables", "ufw6")):
            block = render(prefix)
            script = f"""
                set -e
                # what ufw and Docker have created before the block loads
                {exe} -N {prefix}-user-forward
                {exe} -N DOCKER-USER
                {exe} -A DOCKER-USER -j ACCEPT
                {exe}-restore -n <<'RULES'
{block}
RULES
                # a reload loads the same file again: no duplicates
                {exe}-restore -n <<'RULES'
{block}
RULES
                test "$({exe} -S DOCKER-USER | grep -c '^-A')" = 9
                ! {exe} -S DOCKER-USER | grep -q -- '-j ACCEPT'
                {exe} -S {prefix}-docker-logging-deny | grep -q -- '-j DROP'
            """
            result = subprocess.run(["unshare", "-rn", "bash", "-c", script], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, f"{exe}: {result.stdout}{result.stderr}")


if __name__ == "__main__":
    unittest.main()
