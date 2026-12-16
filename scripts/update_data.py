"""Oyunun guncel veri dosyalarini indirip data/new.json olarak kaydeder.

Adimlar:
1. Surum kimligi (fingerprint): FINGERPRINT ortam degiskeni verildiyse o kullanilir,
   yoksa en guncel APK indirilip icindeki assets/fingerprint.json okunur.
2. coc.py'nin StaticUpdater'i ile Supercell'in dosya sunucusundan tablolar indirilir
   ve static_data.json + translations.json uretilir.
3. scripts/extract.py ile planlayicinin kullandigi data/new.json cikarilir.
"""
import asyncio
import io
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APK_URL = "https://d.apkpure.net/b/APK/com.supercell.clashofclans?version=latest"


def find_fingerprint(blob: bytes, depth: int = 0) -> str:
    """APK ya da XAPK (icinde APK olan zip) icinden assets/fingerprint.json'u bulur."""
    zf = zipfile.ZipFile(io.BytesIO(blob))
    names = zf.namelist()
    if "assets/fingerprint.json" in names:
        return json.loads(zf.read("assets/fingerprint.json"))["sha"]
    if depth < 2:
        for n in names:
            if n.endswith(".apk"):
                try:
                    return find_fingerprint(zf.read(n), depth + 1)
                except (KeyError, zipfile.BadZipFile, ValueError):
                    continue
    raise ValueError("fingerprint.json bulunamadi")


def latest_fingerprint() -> str:
    req = urllib.request.Request(APK_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=300) as r:
        blob = r.read()
    print(f"APK indirildi: {len(blob) / 1e6:.0f} MB")
    return find_fingerprint(blob)


def main():
    from coc.static.update_static import StaticUpdater

    fp = os.environ.get("FINGERPRINT", "").strip()
    if not fp:
        fp = latest_fingerprint()
    print("Surum kimligi:", fp)

    work = tempfile.mkdtemp()
    os.chdir(work)
    up = StaticUpdater()
    up.FINGERPRINT = fp
    asyncio.run(up.download_files())

    out = os.path.join(ROOT, "data", "new.json")
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "extract.py"), work, out], check=True)
    with open(os.path.join(ROOT, "data", "fingerprint.txt"), "w") as f:
        f.write(fp + "\n")


if __name__ == "__main__":
    main()
