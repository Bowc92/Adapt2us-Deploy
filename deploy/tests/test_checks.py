import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from deploy.checks import command,execute,safe_dir

class CheckTests(unittest.TestCase):
    def test_allowlist(self):
        with self.assertRaises(ValueError): command(["sh","-c","anything"])
        self.assertTrue(command(["python","-m","unittest","discover","-s","tests","-v"])[0])
    def test_directory_escape(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): safe_dir(Path(d).resolve(),"..")
    @unittest.skipUnless(shutil.which("git"),"git required")
    def test_real_reviewed_checkout(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"repo";root.mkdir();(root/"tests").mkdir()
            (root/"tests/test_example.py").write_text("import unittest\nclass Test(unittest.TestCase):\n def test_ok(self): self.assertEqual(2+2,4)\n")
            def git(*args): return subprocess.check_output(["git",*args],cwd=root,text=True,stderr=subprocess.STDOUT).strip()
            git("init")
            # The isolated verifier does not inherit the host's line-ending policy.
            git("config","--local","core.autocrlf","false")
            git("add",".");git("-c","user.name=Test","-c","user.email=test@example.invalid","commit","-m","fixture")
            sha=git("rev-parse","HEAD")
            manifest={"repositories":[{"name":"fixture","checks":[{"cwd":".","argv":["python","-m","unittest","discover","-s","tests","-v"]}]}]}
            with self.assertRaises(PermissionError): execute(manifest,"fixture",root,sha,Path(d)/"no")
            with self.assertRaises(ValueError): execute(manifest,"fixture",root,"0"*40,Path(d)/"bad",reviewed=True)
            report=execute(manifest,"fixture",root,sha,Path(d)/"reports",reviewed=True)
            self.assertEqual(report["status"],"passed")
            self.assertTrue(report["checks"][0]["sha256"])
            self.assertFalse(report["production_deployed"])
            self.assertEqual(json.loads((Path(d)/"reports/CHECK_REPORT.json").read_text()),report)
            (root/"tests/test_example.py").write_text("# changed after review\n")
            with self.assertRaisesRegex(ValueError,"Checkout must be clean"):
                execute(manifest,"fixture",root,sha,Path(d)/"dirty",reviewed=True)
            self.assertFalse((Path(d)/"dirty").exists())
