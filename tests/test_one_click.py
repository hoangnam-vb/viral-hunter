import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class OneClickLauncherTest(unittest.TestCase):
    def test_entrypoints_use_same_bootstrap(self):
        starter = (ROOT / 'START_VIRAL_HUNTER.bat').read_text()
        self.assertIn('bootstrap_windows.ps1', starter)
        self.assertEqual({p.name for p in ROOT.glob('*.bat')}, {'START_VIRAL_HUNTER.bat'})
        self.assertIn('--scan', starter)
        self.assertIn('Quét YouTube ngay', (ROOT / 'settings_page.py').read_text(encoding='utf-8'))

    def test_checksum_and_trusted_sources(self):
        script = (ROOT / 'bootstrap_windows.ps1').read_text()
        self.assertIn('www.python.org/ftp/python/3.13.17/', script)
        self.assertIn('dl.google.com/android/repository/platform-tools-latest-windows.zip', script)
        self.assertIn('Get-FileHash', script)
        self.assertIn('Get-AuthenticodeSignature', script)
        hashes = re.findall(r"\$expected = '([a-f0-9]+)'", script)
        self.assertEqual(len(hashes), 2)
        self.assertTrue(all(len(x) == 64 for x in hashes))

    def test_no_secret_or_privileged_install(self):
        script = (ROOT / 'bootstrap_windows.ps1').read_text()
        self.assertIn('InstallAllUsers=0', script)
        self.assertIn("if (-not (Test-Path $envFile))", script)
        self.assertIn('127.0.0.1', script)
        self.assertNotIn('InstallAllUsers=1', script)
        self.assertNotIn('Set-ExecutionPolicy', script)
        self.assertNotIn('youtube.com/watch', script)

    def test_idempotent_setup_checks(self):
        script = (ROOT / 'bootstrap_windows.ps1').read_text()
        for condition in ('Test-Path $venvPython', 'Test-Path $pythonExe',
                          'Test-Path $adb', '$installedHash -ne $hash'):
            self.assertIn(condition, script)

if __name__ == '__main__': unittest.main()
