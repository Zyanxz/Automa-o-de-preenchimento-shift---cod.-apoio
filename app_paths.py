import sys
from pathlib import Path


def pasta_aplicativo():
    return Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent
