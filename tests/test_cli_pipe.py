"""The command line stops quietly when its reader closes the pipe early (for example "| head")."""

from __future__ import annotations

import subprocess
import unittest

from index_helpers import IndexTestCase, cli_command, cli_env


class ClosedPipeTest(IndexTestCase):
    def test_closed_stdout_gives_no_traceback(self):
        for name in range(800):
            self.write(self.guides / f"note-{name:03}.md", f"# Note {name}\n\nSome text about pipes.")
        for command in (["list", "--json"], ["list"]):
            process = subprocess.Popen([*cli_command(), *command], stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, env=cli_env())
            process.stdout.read(64)
            process.stdout.close()
            stderr = process.stderr.read()
            process.stderr.close()
            process.wait(timeout=30)
            self.assertEqual(stderr, b"", command)


if __name__ == "__main__":
    unittest.main()
