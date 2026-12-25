# Segment Pusulası
https://agrihubai.github.io/halden-anlayan/pusula/

- `scripts/pusula.py`: hal ve Mercamadrid verisinden Türkiye ve Madrid segmentleri → `pusula/veri.json`
- `scripts/fao.py`: FAOSTAT'tan ürün × ülke alan ve verimi → `pusula/dunya.json`
- `.github/workflows/pusula.yml`: her pazartesi otomatik çalışır; Actions sekmesinden elle de başlatılır.

Yapay zekâ ve ücretli servis kullanılmaz. FAO dosyası henüz inmediyse sayfada "Dünya" düğmesi görünmez.
