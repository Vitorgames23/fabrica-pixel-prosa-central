from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
import json
import unittest
from esteira import digest
from ponte_nativa import observe, assess

class Ponte(unittest.TestCase):
    def setUp(self):
        p=TemporaryDirectory();self.addCleanup(p.cleanup)
        self.root=Path(p.name)
        self.mp4=self.root/"preview.mp4";self.mp4.write_bytes(b"fixture")
        self.report=self.root/"report.json"
        m=patch("ponte_nativa.mo",return_value={"format":{"duration":"12.0"},"streams":[{"codec_type":"video"},{"codec_type":"audio"}]})
        m.start();self.addCleanup(m.stop)
    def write(self,**v):self.report.write_text(json.dumps(v))
    def cloud(self,**overrides):
        data=dict(decode="passed",duration=12,upload_allowed=False,publication="not_attempted",sha256=digest(self.mp4),status="TECHNICAL_TEST_PASSED")
        self.write(**(data|overrides))
    def central(self,**overrides):
        self.mp4.rename(self.root/"short_pt-BR.mp4");self.report=self.root/"qa.json"
        data=dict(arquivo="short_pt-BR.mp4",bytes=7,duracao_s=12,aprovado=True,checks=[dict(item="qc_visual",ok=True,detalhe="normal; folha")])
        self.write(**(data|overrides))
    def test_cloud_preview_is_not_ready(self):
        self.cloud()
        n=observe(self.root,"cloud")
        self.assertEqual(n["state"],"previa_tecnica_cloud")
        self.assertFalse(assess(n)["ready_for_private_review"])
        with self.assertRaisesRegex(ValueError,"agenda"):assess(n,self.root,{"available":True})
    def test_cloud_hash_mismatch(self):
        self.cloud(sha256="b"*64)
        with self.assertRaisesRegex(ValueError,"diverge"):observe(self.root,"cloud")
    def test_private_reports_no_final_approval(self):
        self.write(decode="passed",duration=12,publish_allowed=False,channel="manga",status="REVIEW_REQUIRED",synthetic=True)
        n=observe(self.root,"privada"); self.assertEqual(n["state"],"previa_privada_sintetica")
        self.assertFalse(assess(n)["ready_for_private_review"])
    def test_no_upload_reports(self):
        self.cloud(upload_allowed=True)
        with self.assertRaisesRegex(ValueError,"revisão"):observe(self.root,"cloud")
    def test_only_central_candidate_no_activation(self):
        self.central()
        n=observe(self.root,"central")
        self.assertTrue(n["native_candidate_only"])
        self.assertFalse(assess(n)["ready_for_private_review"])
    def test_visual_timeout_is_failure(self):
        self.central(checks=[dict(item="qc_visual",ok=True,detalhe="estourou 300 s (não reprova)")])
        with self.assertRaisesRegex(ValueError,"visual"):observe(self.root,"central")
    def test_size_mismatch(self):
        self.central(bytes=500)
        with self.assertRaisesRegex(ValueError,"tamanho"):observe(self.root,"central")
    def test_native_symlink(self):
        self.cloud()
        self.mp4.rename(self.root/"other.mp4")
        self.mp4.symlink_to(self.root/"other.mp4")
        with self.assertRaisesRegex(ValueError,"simbólico"):observe(self.root,"cloud")
    def test_wrong_current_selo(self):
        self.central()
        n=observe(self.root,"central")
        (self.root/"job.json").write_text(json.dumps(dict(channel="manga",kind="manga",visibility="private",topic_id="tema",job_id="job",stages={})))
        history=dict(available=True,topic_keys=[],job_ids=[],gameplay_ids=[],video_hashes=[])
        with self.assertRaisesRegex(ValueError,"não vincula"):assess(n,self.root,history)
if __name__ == "__main__": unittest.main()
