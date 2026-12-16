"""data/new.json'u data/data.json ile karsilastirip kontrol eder.

Bir kontrol basarisiz olursa hata koduyla cikar: is akisi durur, site guncellenmez
ve GitHub depo sahibine e-posta gonderir. Basariliysa new.json, data.json'un yerine gecer.
Degisikliklerin ozeti GitHub'daki calistirma sayfasina yazilir.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
new_p = os.path.join(ROOT, "data", "new.json")
old_p = os.path.join(ROOT, "data", "data.json")
new = json.load(open(new_p, encoding="utf-8"))
old = json.load(open(old_p, encoding="utf-8"))
errors, notes = [], []


def names(d, key):
    return {x["en"]: x for x in d[key]}


# 1) Hicbir sey kaybolmamali, KB geri gitmemeli
if new["th"] < old["th"]:
    errors.append(f"En yuksek KB geriye gitti: {old['th']} -> {new['th']}")
for key, label in [("items", "birlik/buyu/kahraman"), ("bld", "bina"), ("pets", "evcil hayvan"), ("eq", "ekipman")]:
    o, n = names(old, key), names(new, key)
    if len(n) < 0.9 * len(o):
        errors.append(f"{label} sayisi cok dustu: {len(o)} -> {len(n)}")
    added, removed = sorted(set(n) - set(o)), sorted(set(o) - set(n))
    if added:
        notes.append(f"Yeni {label}: " + ", ".join(added))
    if removed:
        notes.append(f"Kaybolan {label}: " + ", ".join(removed))

# 2) Her kayit tutarli olmali
for key in ("items", "bld", "pets"):
    for x in new[key]:
        if any(v is None for v in x["cost"] + x["time"] + x["rth"]):
            errors.append(f"{x['en']}: eksik deger")
            continue
        L = len(x["cost"])
        if not L or len(x["time"]) != L or len(x["rth"]) != L:
            errors.append(f"{x['en']}: seviye dizileri tutarsiz")
        if any(v < 0 for v in x["cost"] + x["time"]):
            errors.append(f"{x['en']}: negatif maliyet/sure")
        if any(b < a for a, b in zip(x["rth"], x["rth"][1:])):
            errors.append(f"{x['en']}: KB sarti geriye gidiyor")
if new["th"] not in [int(k) for k in new["allow"]]:
    errors.append("En yuksek KB icin bina sayilari yok")

# 3) Bilinen birkac deger makul olmali (denge degisikliklerine izin verecek kadar genis)
I = names(new, "items")
for hero in ("Barbarian King", "Archer Queen", "Minion Prince"):
    if hero not in I:
        errors.append(f"{hero} veride yok")
    else:
        t = [v for v in I[hero]["time"] if v]
        if not t or max(t) > 30 * 86400:
            errors.append(f"{hero}: sureler makul degil")
if "Laboratory" not in names(new, "bld") or "Town Hall" not in names(new, "bld"):
    errors.append("Laboratuvar ya da Belediye Binasi eksik")

# 4) Degisen deger sayisi
changed = 0
for key in ("items", "bld", "pets"):
    o = names(old, key)
    for k, x in names(new, key).items():
        if k in o and (x["cost"] != o[k]["cost"] or x["time"] != o[k]["time"]):
            changed += 1
notes.append(f"Maliyet ya da suresi degisen kayit: {changed}")
notes.insert(0, f"En yuksek KB: {old['th']} -> {new['th']}")

summary = "## Veri kontrolu\n\n" + ("**BASARISIZ**\n\n" + "\n".join(f"- {e}" for e in errors) + "\n\n" if errors else "**Gecti**\n\n") + "\n".join(f"- {n}" for n in notes) + "\n"
print(summary)
if os.environ.get("GITHUB_STEP_SUMMARY"):
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
        f.write(summary)
if errors:
    sys.exit(1)
os.replace(new_p, old_p)
