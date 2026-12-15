import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import compare_files_report_md5_corrigido as md5
import compare_files_report_sha256_corrigido as sha256

class ComparisonTests(unittest.TestCase):
    def test_both_algorithms(self):
        for algorithm, module in (("md5", md5), ("sha256", sha256)):
            with self.subTest(algorithm=algorithm), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                a, b = root/"original", root/"recovery"
                a.mkdir(); b.mkdir()
                (a/"nome, com virgula.pdf").write_bytes(b"first")
                (a/"outro.pdf").write_bytes(b"second")
                (b/"renamed.pdf").write_bytes(b"first")
                (b/"duplicate.pdf").write_bytes(b"first")
                (b/"different.pdf").write_bytes(b"third")
                x = module.generate_hashes(a, root/"a.txt", algorithm)
                y = module.generate_hashes(b, root/"b.txt", algorithm)
                self.assertEqual(module.load_hashes(root/"a.txt", algorithm), x)
                self.assertEqual(module.load_hashes(root/"b.txt", algorithm), y)
                self.assertEqual(module.compare(x,y), dict(originais=2,extraidos=3,recuperados=1,ausentes=1,duplicados=1,nao_correspondentes=1,taxa=50.0))
                (root/"bad.txt").write_text("[invalid, abc]\n", encoding="utf-8")
                with self.assertRaises(ValueError):
                    module.load_hashes(root/"bad.txt", algorithm)
                other = "sha256" if algorithm == "md5" else "md5"
                with self.assertRaises(ValueError):
                    module.load_hashes(root/"a.txt", other)

    def test_standalone_cli(self):
        for algorithm, module in (("md5", md5), ("sha256", sha256)):
            with self.subTest(algorithm=algorithm), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                standalone = root/"standalone.py"
                standalone.write_bytes(Path(module.__file__).read_bytes())
                a, b = root/"original", root/"recovery"
                a.mkdir(); b.mkdir()
                (a/"nome, original.pdf").write_bytes(b"sample")
                (b/"renamed.pdf").write_bytes(b"sample")
                args = [sys.executable, "-I", str(standalone)]
                subprocess.run(args+["-G","-o",str(a),"--original-manifest","a.txt"],cwd=root,check=True,capture_output=True)
                result = subprocess.run(args+["-r",str(b),"--original-manifest","a.txt","--recovery-manifest","b.txt","--html","report.html"],cwd=root,check=True,capture_output=True,text=True)
                self.assertIn("recuperados: 1", result.stdout)
                self.assertIn("taxa: 100.00", result.stdout)
                self.assertIn(algorithm.upper(), (root/"report.html").read_text(encoding="utf-8"))
                self.assertEqual(len(module.load_hashes(root/"a.txt",algorithm)[0][1]),32 if algorithm=="md5" else 64)
