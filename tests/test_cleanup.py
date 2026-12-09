import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
MOCK = r'''
import json
import os
from pathlib import Path
import sys

command = Path(sys.argv[0]).name
args = sys.argv[1:]
with open(os.environ["COMMAND_LOG"], "a") as log:
    log.write(json.dumps([command, *args]) + "\n")
if command == "dpkg-query":
    print(os.environ.get("INSTALLED_PACKAGES", ""), end="")
elif command == "df":
    counter = Path(os.environ["COMMAND_LOG"]).with_suffix(".df")
    print("Avail\n2000000000" if counter.exists() else "Avail\n1000000000")
    counter.touch()
elif command == "sudo":
    if args[0] not in ("apt-get", "rm", "docker"):
        sys.exit("unexpected privileged command")
    if args[0] == os.environ.get("FAIL_COMMAND"):
        sys.exit(1)
if command == os.environ.get("FAIL_COMMAND"):
    sys.exit(1)
'''


class CleanupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.log = self.directory / "commands.jsonl"
        self.summary = self.directory / "summary.md"
        self.env = {
            **os.environ,
            "PATH": f"{self.directory}:{os.environ['PATH']}",
            "COMMAND_LOG": str(self.log),
            "GITHUB_STEP_SUMMARY": str(self.summary),
            "RUNNER_OS": "Linux",
            "FAIL_COMMAND": "",
            "INSTALLED_PACKAGES": "",
        }
        for command in ("sudo", "dpkg-query", "df", "docker", "apt", "apt-get", "aptitude", "rm"):
            executable = self.directory / command
            executable.write_text(f"#!{sys.executable}\n{MOCK}")
            executable.chmod(0o755)

    def run_cleanup(self, packages="", fail_command=""):
        self.env["INSTALLED_PACKAGES"] = packages
        self.env["FAIL_COMMAND"] = fail_command
        return subprocess.run(
            ["bash", str(ROOT / "scripts/cleanup.sh")],
            env=self.env, capture_output=True, text=True,
        )

    def commands(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def test_purges_only_installed_packages_across_runner_versions(self):
        for version, packages in {
            "22.04": ["google-cloud-sdk", "gfortran-12", "mysql-server-8.0", "php8.1-cli"],
            "24.04": ["google-cloud-cli", "gfortran-14", "mysql-server-8.0", "php8.3-cli"],
            "26.04": ["google-cloud-cli", "gfortran-15", "mysql-server-8.4", "php8.5-cli"],
        }.items():
            with self.subTest(version=version):
                self.log.write_text("")
                installed = [*packages, "dotnet-sdk-10.0", "aspnetcore-runtime-10.0", "php-common:amd64", "libssl-dev:amd64"]
                fixture = "".join(f"{name}\tinstalled\n" for name in installed)
                fixture += "git\tinstalled\nbash\tinstalled\nfirefox\tconfig-files\n"
                result = self.run_cleanup(fixture)
                self.assertEqual(result.returncode, 0, result.stderr)
                purges = [cmd for cmd in self.commands() if cmd[:3] == ["sudo", "apt-get", "purge"]]
                self.assertEqual(purges, [["sudo", "apt-get", "purge", "-y", "--", *installed[:-1]]])
                self.assertFalse(any("aptitude" in cmd for cmd in self.commands()))

    def test_empty_package_list_does_not_run_purge(self):
        result = self.run_cleanup()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(any("purge" in cmd for cmd in self.commands()))
        self.assertIn(["sudo", "apt-get", "autoremove", "-y"], self.commands())
        self.assertIn(["sudo", "apt-get", "clean"], self.commands())
        self.assertIn(["sudo", "docker", "image", "prune", "--all", "--force"], self.commands())

    def test_removes_current_and_legacy_tool_directories(self):
        result = self.run_cleanup()
        self.assertEqual(result.returncode, 0, result.stderr)
        removals = [cmd for cmd in self.commands() if cmd[:2] == ["sudo", "rm"]]
        self.assertEqual(len(removals), 1)
        for directory in ("/opt/hostedtoolcache", "/usr/local/lib/android", "/usr/share/dotnet", "/opt/ghc", "/usr/local/.ghcup", "/usr/share/swift"):
            self.assertIn(directory, removals[0])
        self.assertNotIn("/", removals[0])

    def test_docker_failure_warns_and_continues(self):
        result = self.run_cleanup(fail_command="docker")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("::warning::", result.stdout)
        self.assertIn(["sudo", "apt-get", "clean"], self.commands())

    def test_cleanup_failures_are_not_hidden(self):
        for command in ("dpkg-query", "apt-get", "rm", "df"):
            with self.subTest(command=command):
                result = self.run_cleanup("google-cloud-cli\tinstalled\n", fail_command=command)
                self.assertNotEqual(result.returncode, 0)

    def test_rejects_non_linux_before_cleanup(self):
        self.env["RUNNER_OS"] = "macOS"
        result = self.run_cleanup()
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.log.exists())

    def test_reports_disk_space(self):
        result = self.run_cleanup()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Free disk space", self.summary.read_text())
        self.assertIn("| 1000000000 | 2000000000 | 1000000000 |", self.summary.read_text())

    def test_summary_is_optional(self):
        self.env.pop("GITHUB_STEP_SUMMARY")
        result = self.run_cleanup()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Freed 1000000000 bytes", result.stdout)


if __name__ == "__main__":
    unittest.main()
