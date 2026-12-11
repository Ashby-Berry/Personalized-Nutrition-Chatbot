import tempfile, unittest
from pathlib import Path
from knowledge_crawler import crawl,refresh
class TestCrawler(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name)
    def test_changes(self):
        f=self.root/'a.md'; f.write_text('first'); self.assertEqual(refresh(self.root)['added'],['a.md']); self.assertEqual(refresh(self.root)['added'],[]); f.write_text('second'); self.assertEqual(refresh(self.root)['modified'],['a.md']); f.unlink(); self.assertEqual(refresh(self.root)['removed'],['a.md'])
    def test_nested(self):
        p=self.root/'sub'; p.mkdir(); (p/'a.txt').write_text('hello https://example.org'); refresh(self.root); self.assertTrue((p/'Knowledge_Index.md').exists()); self.assertEqual(crawl(self.root)[0]['urls'],['https://example.org'])
    def test_master_preserved(self):
        p=self.root/'Master_Knowledge.md'; p.write_text('curated'); refresh(self.root); self.assertEqual(p.read_text(),'curated')
    def test_html(self):
        (self.root/'a.html').write_text('<script>hidden</script><p>visible</p>'); self.assertEqual(crawl(self.root)[0]['excerpt'],'visible')
    def test_symlink(self):
        (self.root/'link').symlink_to('/etc/passwd'); self.assertEqual(crawl(self.root),[])
    def test_binary(self):
        (self.root/'a.pdf').write_bytes(b'%PDF'); self.assertEqual(crawl(self.root)[0]['excerpt'],'')
