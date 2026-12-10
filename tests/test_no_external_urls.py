"""Pastikan tidak ada URL eksternal / CDN pada template dan aset statis."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT_URL = re.compile(r"https?://", re.IGNORECASE)


def test_no_external_urls():
    offenders = []
    for folder in ("templates", "static"):
        base = os.path.join(ROOT, folder)
        for dirpath, _, filenames in os.walk(base):
            for name in filenames:
                path = os.path.join(dirpath, name)
                with open(path, encoding="utf-8") as f:
                    text = f.read()
                if EXT_URL.search(text):
                    offenders.append(os.path.relpath(path, ROOT))
    assert offenders == [], f"Ditemukan URL eksternal di: {offenders}"
