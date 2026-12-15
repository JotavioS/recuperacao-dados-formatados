import tempfile
import unittest
from pathlib import Path
from compare_core import generate_hashes, load_hashes, compare

class ComparisonTests(unittest.TestCase):
    def test_both_algorithms(self):
        for algorithm in ("md5","sha256"):
            with self.subTest(algorithm=algorithm), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp); a=root/"original"; b=root/"recovery"
                a.mkdir(); b.mkdir()
                (a/"nome, com virgula.pdf").write_bytes(b"first")
                (a/"outro.pdf").write_bytes(b"second")
                (b/"renamed.pdf").write_bytes(b"first")
                (b/"duplicate.pdf").write_bytes(b"first")
                (b/"different.pdf").write_bytes(b"third")
                x=generate_hashes(a,root/"a.txt",algorithm)
                y=generate_hashes(b,root/"b.txt",algorithm)
                self.assertEqual(load_hashes(root/"a.txt",algorithm),x)
                self.assertEqual(load_hashes(root/"b.txt",algorithm),y)
                self.assertEqual(compare(x,y),dict(originais=2,extraidos=3,recuperados=1,ausentes=1,duplicados=1,nao_correspondentes=1,taxa=50.0))
                (root/"bad.txt").write_text("[invalid, abc]\n",encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_hashes(root/"bad.txt",algorithm)
                other="sha256" if algorithm=="md5" else "md5"
                with self.assertRaises(ValueError):
                    load_hashes(root/"a.txt",other)
