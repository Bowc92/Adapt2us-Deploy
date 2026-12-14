import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from inventory import github_info,cloudflare_info

class InventoryTest(unittest.TestCase):
    def test_github_metadata_allowlist(self):
        r=github_info("owner/repo","fake",lambda u,t:{"full_name":"owner/repo","default_branch":"main","private":True,"secret":"no"})
        self.assertNotIn("secret",r)
    def test_github_rejects_invalid_path(self):
        with self.assertRaises(ValueError):
            github_info("owner/../repo","fake",lambda u,t:self.fail("network"))
    def test_pages_source_without_raw_config(self):
        r=cloudflare_info("a"*32,"project","pages","fake",lambda u,t:{"success":True,"result":{"name":"project","domains":["test.example.org"],"source":{"type":"github","config":{"owner":"owner","repo_name":"repo","secret":"no"}}}})
        self.assertEqual(r["source_repo"],"repo")
        self.assertFalse(r["mapping_verified"])
        self.assertNotIn("source",r)
    def test_workers_no_automatic_mapping(self):
        r=cloudflare_info("a"*32,"project","workers","fake",lambda u,t:{"success":True,"result":{"deployments":[{"id":"version","secret":"no"}]}})
        self.assertEqual(r["deployment_ids"],["version"])
        self.assertFalse(r["mapping_verified"])
    def test_project_path_rejected(self):
        with self.assertRaises(ValueError):
            cloudflare_info("a"*32,"../project","workers","fake",lambda u,t:self.fail("network"))
    def test_provider_error(self):
        with self.assertRaises(RuntimeError):
            cloudflare_info("a"*32,"project","workers","fake",lambda u,t:{"success":False})
