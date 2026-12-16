"""Oyunun guncel veri dosyalarini indirip data/new.json olarak kaydeder.

Adimlar:
1. Surum kimligi (fingerprint): FINGERPRINT ortam degiskeni verildiyse o kullanilir,
   yoksa en guncel APK indirilip icindeki assets/fingerprint.json okunur.
2. coc.py'nin StaticUpdater'i ile Supercell'in dosya sunucusundan tablolar indirilir
   ve static_data.json + translations.json uretilir.
3. scripts/extract.py ile planlayicinin kullandigi data/new.json cikarilir.
"""
import asyncio
import csv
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
        ("            if superchargeable:\n                #supercharges",
         "            if superchargeable and hold_data[\"levels\"]:\n                #supercharges"),
        ('                building["levels"][(unlock_data["level"] - 1)]["unlocks"] = unlock_data["buildings_unlocked"]',
         '                if unlock_data["level"] - 1 < len(building["levels"]): building["levels"][(unlock_data["level"] - 1)]["unlocks"] = unlock_data["buildings_unlocked"]'),
    ]
    for old, new in patches:
        src = src.replace(old, new)
    spec = importlib.util.spec_from_loader("update_static_yamali", loader=None)
    m = importlib.util.module_from_spec(spec)
    exec(compile(src, path, "exec"), m.__dict__)
    cls = m.StaticUpdater
    orig = cls.open_file

    def open_file(self, file_path):
        # Oyun bazi tablolari (orn. dekorasyonlar) artik CSV olarak vermiyor; planlayici bunlari kullanmiyor.
        if not os.path.exists(file_path):
            print("Atlandi (dosya yok):", file_path)
            return {}
        return orig(self, file_path)

    cls.open_file = open_file
    return cls


GIDS = {}  # kimlik tabani -> tablodaki sirayla oyunun gercek kimlikleri (GlobalID)


def remap_ids(path="static_data.json"):
    """coc.py kimlikleri sira numarasindan uretir (1000000 + sira). Oyun araya yeni satir
    ekleyince bunlar kayiyor; koy verisindeki kimliklerle eslesmesi icin GlobalID'ye cevirir."""
    data = json.load(open(path, encoding="utf-8"))
    changed = 0

    def fix(o):
        nonlocal changed
        if isinstance(o, dict):
            v = o.get("_id")
            if isinstance(v, int):
                base = v // 1000000 * 1000000
                g = GIDS.get(base)
                if g and v - base < len(g) and g[v - base] != v:
                    o["_id"] = g[v - base]
                    changed += 1
            for x in o.values():
                fix(x)
        elif isinstance(o, list):
            for x in o:
                fix(x)

    fix(data)
    json.dump(data, open(path, "w", encoding="utf-8"))
    print("Duzeltilen kimlik:", changed)


def normalize(up, data: bytes) -> bytes:
    """Tabloyu acar; oyunun yeni eklendigi GlobalID sutununu (2. sutun) cikarir.
    coc.py 2. sutunu seviye sutunu sanar; GlobalID orada durunca seviyeler bozuluyordu."""
    if data[:4] == b"Sig:":
        data = data[68:]
    if up.is_compressed(data):
        data, _ = up.decompress(data)
    rows = list(csv.reader(io.StringIO(data.decode("utf-8"))))
    if rows and len(rows[0]) > 1 and rows[0][1] == "GlobalID":
        gids, seen = [], set()
        for r in rows[2:]:
            if r and r[0] and r[0] not in seen and len(r) > 1 and r[1].isdigit():
                seen.add(r[0])
                gids.append(int(r[1]))
        if gids:
            GIDS.setdefault(gids[0] // 1000000 * 1000000, gids)
        rows = [r[:1] + r[2:] for r in rows]
    buf = io.StringIO()
    csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\n").writerows(rows)
    return buf.getvalue().encode("utf-8")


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
        up.process_csv(data=normalize(up, data), file_path=save, save_name=save.split(".")[0])
        up.TARGETS.append(save)
    up.create_master_json()
    remap_ids()


def main():
    StaticUpdater = load_updater()

    fp = os.environ.get("FINGERPRINT", "").strip()
    if not fp:
        fp = latest_fingerprint()
    print("Surum kimligi:", fp)

    work = tempfile.mkdtemp()
    os.chdir(work)
    up = StaticUpdater()
    up.is_compressed = lambda d: not (d[:1] == b'"')  # normalize() tabloları zaten acik veriyor
    up.FINGERPRINT = fp
    asyncio.run(download(up))

    out = os.path.join(ROOT, "data", "new.json")
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "extract.py"), work, out], check=True)
    with open(os.path.join(ROOT, "data", "fingerprint.txt"), "w") as f:
        f.write(fp + "\n")


if __name__ == "__main__":
    main()
