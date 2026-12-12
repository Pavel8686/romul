"""Единая точка разрешения путей Romul. Не зависит от CWD."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def data_path(*parts):
    p = DATA.joinpath(*parts)
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def root_path(*parts):
    return ROOT.joinpath(*parts)
