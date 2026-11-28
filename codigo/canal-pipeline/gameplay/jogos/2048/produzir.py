#!/home/box/canalenv/bin/python3
"""Produção do gameplay deste jogo = motor comum (gameplay/produzir_base.py) + textos de config.json."""
import os, runpy, sys
from pathlib import Path
aqui = Path(__file__).resolve().parent
os.environ["GAMEPLAY_CFG"] = str(aqui / "config.json")
base = aqui.parents[1] / "produzir_base.py"
sys.argv[0] = str(base)
runpy.run_path(str(base), run_name="__main__")
