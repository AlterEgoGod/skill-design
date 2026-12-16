from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


class InstallTests(unittest.TestCase):
    def test_local_settings_stay_out_of_installed_skill(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            source = project / 'source'
            (source / 'scripts').mkdir(parents=True)
            installer = source / 'scripts/install_skill.py'
            shutil.copyfile(ROOT / 'scripts/install_skill.py', installer)
            (source / 'SKILL.md').write_text('Example')
            (source / '.codex').mkdir()
            (source / '.env').write_text('LOCAL_ONLY=1')
            subprocess.run([sys.executable, str(installer), '--agent', 'codex',
                            '--project', str(project)], check=True, capture_output=True)
            installed = project / '.agents/skills/skill-design'
            self.assertTrue((installed / 'SKILL.md').exists())
            self.assertFalse((installed / '.codex').exists())
            self.assertFalse((installed / '.env').exists())

    def test_rejects_installation_inside_source(self):
        for agent in ('codex', 'claude'):
            for project in ([], ['--project', str(ROOT / 'tests')]):
                with self.subTest(agent=agent, project=project):
                    cmd = [sys.executable, str(ROOT / 'scripts/install_skill.py'),
                           '--agent', agent, '--dry-run', *project]
                    result = subprocess.run(cmd, cwd=ROOT, capture_output=True)
                    self.assertEqual(result.returncode, 2)

    def test_dry_run_and_preserved_instructions(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);f=p/'AGENTS.md';f.write_text('Existing instructions\n')
            cmd=[sys.executable,str(ROOT/'scripts/install_skill.py'),'--agent','codex','--project',temp,'--instructions']
            self.assertEqual(subprocess.run(cmd+['--dry-run'],capture_output=True).returncode,0)
            self.assertFalse((p/'.agents').exists())
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.assertTrue((p/'.agents/skills/skill-design/SKILL.md').exists())
            self.assertTrue(f.read_text().startswith('Existing instructions'))
            self.assertEqual(f.read_text().count('<!-- skill-design:start -->'),1)
            before=f.read_bytes()
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertEqual(f.read_bytes(),before)

    def test_claude_location(self):
        with tempfile.TemporaryDirectory() as temp:
            cmd=[sys.executable,str(ROOT/'scripts/install_skill.py'),'--agent','claude','--project',temp]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.assertTrue((Path(temp)/'.claude/skills/skill-design/SKILL.md').exists())


if __name__=='__main__':
    unittest.main()
