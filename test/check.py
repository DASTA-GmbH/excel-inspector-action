"""Run the actual action command in isolated workspaces (requires pip access)."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ACTION = Path(__file__).resolve().parents[1]
DATA = ACTION / 'test' / 'data'


class CheckExports(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='dasta checks ')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.exports = self.root / 'exports'
        self.exports.mkdir()
        self.workspace = self.root / 'runner'
        self.workspace.mkdir()

    def check(self, path, status, inspected, findings, errors):
        output = self.root / 'outputs'
        env = dict(os.environ, GITHUB_ACTION_PATH=str(ACTION), GITHUB_WORKSPACE=str(self.root),
                   GITHUB_OUTPUT=str(output), RUNNER_TEMP=str(self.workspace), INSPECT_PATH=path)
        result = subprocess.run(['bash', str(ACTION / 'run.sh')], cwd=self.root, env=env,
                                text=True, capture_output=True, timeout=120)
        self.assertEqual(result.returncode, {'clean': 0, 'findings': 1, 'incomplete': 2}[status],
                         result.stdout + result.stderr)
        self.assertEqual(dict(line.split('=', 1) for line in output.read_text().splitlines()),
                         dict(status=status, inspected=str(inspected), findings=str(findings), errors=str(errors)))
        self.assertEqual(list(self.workspace.iterdir()), [])
        self.assertNotIn('private-customer', result.stdout + result.stderr)
        return result.stdout

    def test_clean(self):
        shutil.copy(DATA/'values.xlsx', self.exports/'a file.XLSX')
        self.check('exports/a file.XLSX', 'clean', 1, 0, 0)

    def test_nested_findings(self):
        nested = self.exports/'sub'
        nested.mkdir()
        shutil.copy(DATA/'example.xlsx', nested/'private-customer.xlsx')
        shutil.copy(DATA/'values.xlsx', self.exports)
        log = self.check('exports', 'findings', 2, 4, 0)
        for word in ('C:C', 'row | 4', 'note | B2', 'veryHidden'):
            self.assertIn(word, log)

    def test_mixed_incomplete(self):
        shutil.copy(DATA/'example.xlsx', self.exports)
        (self.exports/'broken.xlsx').write_bytes(b'private-customer')
        self.check('exports', 'incomplete', 1, 4, 1)

    def test_empty(self):
        self.check('exports', 'incomplete', 0, 0, 1)

    def test_parent(self):
        self.check('exports/../exports', 'incomplete', 0, 0, 1)

    def test_absolute(self):
        self.check(str(DATA/'values.xlsx'), 'incomplete', 0, 0, 1)

    def test_link(self):
        (self.exports/'linked').symlink_to(DATA, target_is_directory=True)
        self.check('exports', 'incomplete', 0, 0, 1)

    def test_oversized_batch(self):
        for i in range(101):
            (self.exports/f'{i}.xlsx').touch()
        self.check('exports', 'incomplete', 0, 0, 1)

    def test_literal_path(self):
        name = '$(touch SHOULD_NOT_EXIST).xlsx'
        shutil.copy(DATA/'values.xlsx', self.exports/name)
        self.check('exports/'+name, 'clean', 1, 0, 0)
        self.assertFalse((self.root/'SHOULD_NOT_EXIST').exists())


if __name__ == '__main__':
    unittest.main()
