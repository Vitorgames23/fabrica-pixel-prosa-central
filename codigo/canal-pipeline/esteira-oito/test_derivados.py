from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import unittest
import derivados as D

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"requer ferramentas de mídia")
class Derivados(unittest.TestCase):
    def test_renderiza_e_preserva(self):
        with TemporaryDirectory() as td:
            p=Path(td); src=p/"orig.mp4"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=blue:s=320x180:r=25:d=2",
                            "-f","lavfi","-i","sine=frequency=400:duration=2","-c:v","libx264",
                            "-c:a","aac",str(src)],check=True)
            before=src.read_bytes()
            result=D.render(src,p,".1","1.2",".4")
            self.assertFalse(result["upload_performed"])
            self.assertTrue(result["review_required"])
            self.assertEqual(src.read_bytes(),before)
            jpg=D.mo(p/"miniatura.jpg")["streams"][0]
            self.assertEqual((jpg["width"],jpg["height"]),(1280,720))
            with self.assertRaisesRegex(ValueError,"não substitui"): D.render(src,p,".1","1.2",".4")
    def test_intervalo_nao_finito(self):
        for x in ("Infinity","NaN","-1"):
            with self.assertRaises(ValueError): D.numero(x)

if __name__=="__main__": unittest.main()
