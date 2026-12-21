"""Exercise the user service without touching a real user manager or a tester."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / ".devcontainer/scripts"
UNIT = "work-jatt-nrt-tester.service"
ORIGIN = "https://github.com/mygainwell/icc-nrt-summaries-tester.git"


class TesterServiceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.env = dict(HOME=str(self.root), PATH=f"{self.bin}:/usr/bin:/bin",
                        XDG_CONFIG_HOME=str(self.root / ".config"))
        self.log = self.root / "log"
        self.link = self.root / ".config/systemd/user" / UNIT
        self.executable("action-server", 'printf "%s\\n" "$PWD" "$ICC_TESTER_ARTIFACTS_DIR" "$@" > "$HOME/log"')
        self.executable("sleep", 'exit 73')  # one discovery attempt per test
        self.executable("systemctl", """
echo "$*" >> "$HOME/log"
if [[ "$2" == is-active ]]; then exit "${MANAGER_STATUS:-0}"; fi
""")

    def executable(self, name, body):
        path = self.bin / name
        path.write_text("#!/bin/bash\nset -eu\n" + body + "\n")
        path.chmod(0o755)

    def checkout(self, room, origin=ORIGIN):
        path = self.root / room / "icc-nrt-summaries-tester"
        path.mkdir(parents=True)
        subprocess.run(["git", "init", "--quiet", str(path)], check=True, env=self.env)
        subprocess.run(["git", "-C", str(path), "remote", "add", "origin", origin],
                       check=True, env=self.env)
        (path / "icc_actions.py").touch()
        (path / "package.yaml").touch()
        return path

    def script(self, name, *args, **overrides):
        return subprocess.run(["/bin/bash", SCRIPTS / f"{name}-nrt-tester.sh", *args],
                              env={**self.env, **overrides}, text=True,
                              capture_output=True, timeout=5)

    def test_room_can_arrive_after_boot(self):
        self.executable("sleep", 'mv "$HOME/staging/checkout" "$HOME/late room"')
        self.checkout("staging/checkout")
        result = self.script("run", self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        directory = self.root / "late room/icc-nrt-summaries-tester"
        self.assertEqual(self.log.read_text().splitlines(), [
            str(directory), str(directory / "artifacts"),
            "start", "--address", "127.0.0.1", "--port", "8080", "--no-input",
            "--mcp-catalog-mode", "full",
        ])

    def test_waits_for_runtime_and_rejects_other_origins(self):
        self.checkout("wrong", "https://example.org/mygainwell/icc-nrt-summaries-tester.git")
        self.assertIn("Waiting for the mygainwell", self.script("run", self.root).stderr)
        self.checkout("right")
        (self.bin / "action-server").unlink()
        self.assertIn("Waiting for action-server", self.script("run", self.root).stderr)
        self.assertFalse(self.log.exists())

    def test_ambiguous_rooms_require_a_choice(self):
        self.checkout("one")
        second = self.checkout("two", "git@github.com:mygainwell/icc-nrt-summaries-tester")
        self.assertIn("Multiple tester checkouts", self.script("run", self.root).stderr)
        self.assertFalse(self.log.exists())
        result = self.script("run", self.root, WORK_JATT_TESTER_DIR=str(second))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.log.read_text().splitlines()[0], str(second))

    def test_setup_repairs_after_manager_appears_and_preserves_custom_units(self):
        self.assertEqual(self.script("setup", MANAGER_STATUS="1").returncode, 0)
        self.assertNotIn("enable", self.log.read_text())
        self.assertEqual(self.script("setup").returncode, 0)
        self.assertIn(f"--user enable --now {SCRIPTS / UNIT}", self.log.read_text())
        self.link.parent.mkdir(parents=True)
        self.link.write_text("custom")
        self.log.unlink()
        self.script("setup")
        self.script("setup", "--rollback")
        self.assertFalse(self.log.exists())
        self.assertEqual(self.link.read_text(), "custom")
        self.link.unlink()
        self.link.symlink_to(SCRIPTS / UNIT)
        self.assertEqual(self.script("setup", "--rollback").returncode, 0)
        self.assertIn(f"--user disable --now {UNIT}", self.log.read_text())


if __name__ == "__main__":
    unittest.main()
