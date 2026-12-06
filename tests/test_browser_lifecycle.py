import shutil
import subprocess
import unittest
from pathlib import Path


class BrowserLifecycleTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js is required for browser lifecycle tests")
    def test_browser_lifecycle(self):
        root = Path(__file__).resolve().parents[1]
        subprocess.run(["node", "--test", "tests/browser_lifecycle.test.js"],
                       cwd=root, check=True, timeout=30)


if __name__ == "__main__":
    unittest.main()
