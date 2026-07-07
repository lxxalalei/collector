import asyncio
import sys
import unittest
from argparse import Namespace
from pathlib import Path


SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))


class AgentPlatformTest(unittest.TestCase):
    def test_execute_task_returns_agent_websearch_required_for_agent_platform(self):
        from search_core import execute_task

        registry = {
            "generic": {
                "status": "agent",
                "agent_capability": "websearch",
                "entry": None,
                "runtime": {},
            }
        }
        task = {
            "platform": "generic",
            "searches": [{"query": "月相变化", "max_results": 5, "params": {}}],
        }

        resources, errors = asyncio.run(execute_task(task, registry))

        self.assertEqual(resources, [])
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["platform"], "generic")
        self.assertEqual(errors[0]["error_code"], "AGENT_WEBSEARCH_REQUIRED")
        self.assertFalse(errors[0]["retryable"])

    def test_doctor_reports_agent_platform_without_failure(self):
        from search_cli import command_doctor

        args = Namespace(
            registry=str(Path(__file__).resolve().parents[1] / "config" / "search-registry.json"),
            env_file=".env",
            runtime_dir=None,
            platforms=["generic"],
        )

        result = command_doctor(args)
        checks = result["data"]["checks"]

        self.assertTrue(result["success"])
        self.assertEqual(len(checks), 1)
        self.assertEqual(checks[0]["platform"], "generic")
        self.assertEqual(checks[0]["status"], "agent")
        self.assertIn("websearch", checks[0]["message"])


if __name__ == "__main__":
    unittest.main()
