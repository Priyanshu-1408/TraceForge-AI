"""Repository checks that require no credentials or running services."""

import json
import subprocess
import sys
import tomllib
import unittest
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ("backend/.env.example", "frontend/.env.example", "demo-app/.env.example")


class RepositorySetupTests(unittest.TestCase):
    def test_git_ignores_private_files_and_keeps_project_inputs(self) -> None:
        private = {
            ".env",
            "backend/.env.production.local",
            "frontend/.env.local",
            "demo-app/.env",
            ".npmrc",
            ".secrets/app.json",
            "backend/credentials.json",
            "backend/github-app.pem",
            "keys/private.key",
            "id_ed25519",
            "db/snapshot.dump",
            "db/backup.sql.gz",
            "db/production.sql",
            "db/production.backup",
            "backend/.venv/pyvenv.cfg",
            "node_modules/tool/package.json",
            ".local/bin/python",
        }
        public = {*EXAMPLES, "backend/uv.lock", "package-lock.json", "backend/migrations/001.sql"}
        # NUL separators prevent Windows newline translation from changing paths.
        result = subprocess.run(
            [
                "git",
                "-c",
                "core.excludesFile=.git/info/exclude",
                "check-ignore",
                "--no-index",
                "--stdin",
                "-z",
            ],
            cwd=ROOT,
            input=b"\0".join(path.encode() for path in private | public) + b"\0",
            capture_output=True,
            check=True,
        )
        self.assertEqual(set(result.stdout.decode().rstrip("\0").split("\0")), private)

    def test_examples_keep_credentials_blank(self) -> None:
        for relative_path in EXAMPLES:
            for line in (ROOT / relative_path).read_text(encoding="utf-8").splitlines():
                if not line or line.startswith("#"):
                    continue
                name, value = line.split("=", 1)
                if relative_path.startswith("frontend/"):
                    self.assertTrue(name.startswith("NEXT_PUBLIC_"), name)
                if name.endswith(("_KEY", "_SECRET", "_PRIVATE_KEY_PATH", "DATABASE_URL")):
                    self.assertFalse(value.strip(), name)

    def test_python_runtime_matches_backend_pins(self) -> None:
        self.assertEqual(sys.version_info[:2], (3, 12))
        manifest = tomllib.loads((ROOT / "backend/pyproject.toml").read_text(encoding="utf-8"))
        for pin in manifest["project"]["dependencies"] + manifest["dependency-groups"]["dev"]:
            package, expected = pin.split("==")
            self.assertEqual(version(package), expected, package)

    def test_npm_lock_matches_workspace_and_direct_pins(self) -> None:
        manifest = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        lock = json.loads((ROOT / "package-lock.json").read_text(encoding="utf-8"))
        self.assertEqual(lock["packages"][""]["workspaces"], manifest["workspaces"])
        for package, pin in manifest["devDependencies"].items():
            self.assertEqual(lock["packages"][f"node_modules/{package}"]["version"], pin)
