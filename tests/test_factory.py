import os
import shutil
import subprocess
import tempfile
import unittest

from backend.factory import create_run

PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))
FIXTURE_SRC = os.path.join(PROJECT_ROOT, 'fixtures', 'legacy-chat-service')


class FactoryIntegrationTest(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.mkdtemp(prefix='mf-fixture-')
        self.repo = os.path.join(self.tempdir, 'legacy-chat-service')
        shutil.copytree(FIXTURE_SRC, self.repo)
        subprocess.run(['git', '-C', self.repo, 'init', '-b', 'main'], check=True, capture_output=True)
        subprocess.run(['git', '-C', self.repo, 'config', 'user.email', 'test@example.com'], check=True, capture_output=True)
        subprocess.run(['git', '-C', self.repo, 'config', 'user.name', 'Test User'], check=True, capture_output=True)
        subprocess.run(['git', '-C', self.repo, 'add', '.'], check=True, capture_output=True)
        subprocess.run(['git', '-C', self.repo, 'commit', '-m', 'fixture'], check=True, capture_output=True)

    def tearDown(self):
        shutil.rmtree(self.tempdir)

    def test_create_run_rewrites_fixture(self):
        run = create_run({
            'repo': self.repo,
            'source_branch': 'main',
            'migration_branch': 'migration/gemma4-auto',
            'profile': 'openai_to_gemma',
        })
        self.assertEqual(run['status'], 'ready')
        self.assertGreaterEqual(run['rewrite_result']['total_changed_files'], 2)
        self.assertGreaterEqual(run['truthset']['case_count'], 1)
        rewritten_app = os.path.join(run['work_repo_path'], 'app.py')
        with open(rewritten_app, 'r', encoding='utf-8') as fh:
            content = fh.read()
        self.assertIn('gemma-4', content)
        self.assertIn('http://localhost:11434/v1', content)
        self.assertIn('GEMMA_MODEL', content)


if __name__ == '__main__':
    unittest.main()
