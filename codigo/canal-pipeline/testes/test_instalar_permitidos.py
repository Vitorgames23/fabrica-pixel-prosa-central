"""Validação da lista fixa de instalação (sem executar apt/pip)."""
import sys
from pathlib import Path

sys.path.insert(0, "/home/box/tools/canal-pipeline/multiagente")
import instalar_permitidos as inst  # noqa: E402


def test_validar_apt_ok():
    assert inst.validar("apt", ["tesseract-ocr"]) is None
    assert inst.validar("apt", ["tesseract-ocr", "tesseract-ocr-por", "tesseract-ocr-eng"]) is None


def test_validar_pip_ok():
    assert inst.validar("pip", ["requests", "Pillow", "pytest"]) is None
    assert inst.validar("pip", ["Pillow"]) is None


def test_validar_recusa():
    assert inst.validar("yum", ["tesseract-ocr"])
    assert inst.validar("apt", [])
    assert "lista permitida" in inst.validar("apt", ["curl"])
    assert "lista permitida" in inst.validar("pip", ["numpy"])
    assert "inválido" in inst.validar("pip", ["requests==2.34.2"])
    assert "inválido" in inst.validar("pip", ["-r"])
    assert "inválido" in inst.validar("apt", ["tesseract-ocr;true"])
    assert "repetido" in inst.validar("pip", ["requests", "requests"])


def test_listas_fixas_so_o_pedido():
    assert inst.APT_PERMITIDOS == {"tesseract-ocr", "tesseract-ocr-por", "tesseract-ocr-eng"}
    assert inst.PIP_PERMITIDOS == {"requests", "Pillow", "pytest"}
