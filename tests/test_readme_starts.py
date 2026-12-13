import json
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def missing_start_skills(readme, root, manifest):
    section = readme.split('## Start with a task\n', 1)[1].split('\n## ', 1)[0]
    names = re.findall(r'\]\(skills/([^/]+)/\)', section)
    included = {skill['name'] for skill in manifest['skills']}
    return [name for name in names if name not in included or not (root / 'skills' / name / 'SKILL.md').is_file()]


class ReadmeStartsTest(unittest.TestCase):
    def test_start_skill_links_resolve(self):
        readme = (ROOT / 'README.md').read_text(encoding='utf-8')
        manifest = json.loads((ROOT / 'kstack.json').read_text(encoding='utf-8'))
        section = readme.split('## Start with a task\n', 1)[1].split('\n## ', 1)[0]
        names = set(re.findall(r'\]\(skills/([^/]+)/\)', section))
        self.assertTrue({'ci-failure-attribution', 'audit-agent-worktrees',
                                 'delivery-verification', 'working-agreement', 'pr-proof-images'}.issubset(names))
        self.assertEqual(missing_start_skills(readme, ROOT, manifest), [])

    def test_missing_skill_is_reported(self):
        readme = '## Start with a task\n[Missing](skills/missing/)\n## Next\n'
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(missing_start_skills(readme, Path(root), {'skills': []}), ['missing'])
