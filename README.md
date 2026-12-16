# Köy planlayıcı

Türkçe yükseltme planlayıcısı: oyundaki köy verisini yapıştırırsın; inşaatçılar, laboratuvar ve hayvan barınağı için gün gün plan, ganimet ihtiyacı ve kahraman ekipmanı için cevher hesabı çıkar.

Bu materyal resmi değildir ve Supercell tarafından onaylanmamıştır. Daha fazla bilgi için Supercell'in Hayran İçeriği Politikasına bakın: https://supercell.com/en/fan-content-policy/

## Nasıl çalışır

- `site/page.html` ve `site/engine.js`: sayfa ve planlama motoru.
- `data/data.json`: oyun verisi. Elle değiştirilmez; aşağıdaki görev günceller.
- `scripts/update_data.py`: güncel oyun sürümünün kimliğini bulur, Supercell'in dosya sunucusundan tabloları indirir (coc.py ile) ve `data/new.json` üretir.
- `scripts/check.py`: yeni veriyi eskisiyle karşılaştırır. Bir şey bozuksa durur, site güncellenmez.
- `scripts/build.py`: veriyi sayfaya gömüp `_site/index.html` üretir.

## Otomatik güncelleme

`.github/workflows/site.yml` her pazartesi ve perşembe çalışır. Elle çalıştırmak için: **Actions → Veriyi güncelle ve siteyi yayınla → Run workflow**.

APK indirme adımı çalışmazsa aynı ekrandaki "fingerprint" kutusuna oyunun sürüm kimliğini girip çalıştırabilirsin.
