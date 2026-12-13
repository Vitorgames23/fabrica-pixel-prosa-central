import hashlib
from pathlib import Path
import tempfile
import unittest
import zipfile
from preparar import abrir,arquivo_seguro,verificado

class TestCandidato(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
    def test_checksum_ok(self):
        p=self.root/'blob';p.write_bytes(b'abc')
        verificado(p,hashlib.sha256(b'abc').hexdigest())
    def test_checksum_trocado(self):
        p=self.root/'blob';p.write_bytes(b'abc')
        with self.assertRaises(ValueError):verificado(p,'0'*64)
    def test_checksum_google(self):
        p=self.root/'blob';p.write_bytes(b'abc')
        verificado(p,hashlib.sha1(b'abc').hexdigest())
    def test_caminhos(self):
        self.assertEqual(arquivo_seguro('x/y').name,'y')
        for item in ('/tmp/f','../escapa','p/../../escapa','p\\q'):
            with self.subTest(item=item),self.assertRaises(ValueError):arquivo_seguro(item)
    def test_zip_normal(self):
        z=self.root/'p.zip';dst=self.root/'c'
        with zipfile.ZipFile(z,'w') as f:f.writestr('a/b','teste')
        abrir(z,dst,'zip-full',[])
        self.assertEqual((dst/'a'/'b').read_text(),'teste')
    def test_zip_nao_escapa(self):
        z=self.root/'p.zip';dst=self.root/'c'
        with zipfile.ZipFile(z,'w') as f:f.writestr('../escape','teste')
        with self.assertRaises(ValueError):abrir(z,dst,'zip-full',[])
        self.assertFalse((self.root/'escape').exists())
    def test_nao_substitui_existente(self):
        z=self.root/'blob';z.write_bytes(b'novo')
        dst=self.root/'c';(dst/'bin').mkdir(parents=True)
        f=dst/'bin'/'a';f.write_bytes(b'original')
        with self.assertRaises(FileExistsError):abrir(z,dst,'direct',['a'])
        self.assertEqual(f.read_bytes(),b'original')
if __name__=='__main__':unittest.main()
