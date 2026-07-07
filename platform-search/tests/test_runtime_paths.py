import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))


class RuntimePathsTest(unittest.TestCase):
    def test_explicit_runtime_dir_controls_all_runtime_paths(self):
        from shared.runtime_paths import resolve_runtime_paths

        with tempfile.TemporaryDirectory() as temp_dir:
            paths = resolve_runtime_paths(temp_dir)

        self.assertEqual(paths.runtime_dir, Path(temp_dir).resolve())
        self.assertEqual(paths.node_dir, Path(temp_dir).resolve() / "node")
        self.assertEqual(paths.node_modules_dir, Path(temp_dir).resolve() / "node" / "node_modules")
        self.assertEqual(paths.playwright_browsers_dir, Path(temp_dir).resolve() / "playwright-browsers")
        self.assertEqual(paths.python_venv_dir, Path(temp_dir).resolve() / "python" / ".venv")

    def test_environment_runtime_dir_is_used_when_no_explicit_path_is_given(self):
        from shared.runtime_paths import resolve_runtime_paths

        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.dict(os.environ, {"COLLECTOR_SKILLS_RUNTIME_DIR": temp_dir}, clear=False):
                paths = resolve_runtime_paths()

        self.assertEqual(paths.runtime_dir, Path(temp_dir).resolve())

    def test_configure_runtime_environment_prepends_node_path_and_preserves_existing_values(self):
        from shared.runtime_paths import configure_runtime_environment, resolve_runtime_paths

        with tempfile.TemporaryDirectory() as temp_dir:
            existing_node_path = str(Path(temp_dir) / "existing-node-modules")
            existing_browser_path = str(Path(temp_dir) / "existing-browsers")
            env = {
                "NODE_PATH": existing_node_path,
                "PLAYWRIGHT_BROWSERS_PATH": existing_browser_path,
            }

            configured = configure_runtime_environment(temp_dir, env)
            paths = resolve_runtime_paths(temp_dir)

        self.assertEqual(configured["COLLECTOR_SKILLS_RUNTIME_DIR"], str(paths.runtime_dir))
        self.assertEqual(
            configured["NODE_PATH"],
            os.pathsep.join([str(paths.node_modules_dir), existing_node_path]),
        )
        self.assertEqual(configured["PLAYWRIGHT_BROWSERS_PATH"], existing_browser_path)


if __name__ == "__main__":
    unittest.main()
