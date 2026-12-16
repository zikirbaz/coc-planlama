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
RAW = os.path.join(ROOT, "raw")  # hata ayiklama icin ham tablolar (hata olursa ham-veri dalina yuklenir)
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


def load_updater():
    """coc.py'nin guncelleyicisini, oyunun yeni dosya bicimlerine karsi kucuk yamalarla yukler."""
    import importlib.util
    path = importlib.util.find_spec("coc.static.update_static").origin
    src = open(path, encoding="utf-8").read()
    patches = [
        ('building_data["1"]["MergeRequirement"] = building_data.get("MergeRequirement")',
         'building_data.setdefault("1", {})["MergeRequirement"] = building_data.get("MergeRequirement")'),
    ]
    for old, new in patches:
        src = src.replace(old, new)
    spec = importlib.util.spec_from_loader("update_static_yamali", loader=None)
    m = importlib.util.module_from_spec(spec)
    exec(compile(src, path, "exec"), m.__dict__)
    return m.StaticUpdater


async def download(up):
    """coc.py'nin download_files'inin aynisi; sadece .csv tablolari isler
    (oyun artik logic/ altinda .scindex gibi baska dosyalar da tutuyor)."""
    base = f"https://game-assets.clashofclans.com/{up.FINGERPRINT}"
    fpf = await up.download(url=f"{base}/fingerprint.json", as_json=True)
    for fd in fpf.get("files"):
        path = fd["file"]
        if not (path.startswith("logic/") or path.startswith("localization/")) or not path.endswith(".csv"):
            continue
        data = await up.download(url=f"{base}/{path}")
        save = path.split("/")[-1]
        if path.startswith("localization/") and "texts" not in save:
            up.supported_languages.append(save.replace(".csv", ""))
            save = f"texts_{save}"
        with open(save, "wb") as f:
            f.write(data)
        os.makedirs(RAW, exist_ok=True)
        with open(os.path.join(RAW, save), "wb") as f:
            f.write(data)
        up.process_csv(data=data, file_path=save, save_name=save.split(".")[0])
        up.TARGETS.append(save)
    up.create_master_json()


def main():
    StaticUpdater = load_updater()

    fp = os.environ.get("FINGERPRINT", "").strip()
    if not fp:
        fp = latest_fingerprint()
    print("Surum kimligi:", fp)

    work = tempfile.mkdtemp()
    os.chdir(work)
    up = StaticUpdater()
    up.FINGERPRINT = fp
    asyncio.run(download(up))

    out = os.path.join(ROOT, "data", "new.json")
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "extract.py"), work, out], check=True)
    with open(os.path.join(ROOT, "data", "fingerprint.txt"), "w") as f:
        f.write(fp + "\n")


if __name__ == "__main__":
    main()
