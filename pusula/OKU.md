# Segment Pusulası
https://agrihubai.github.io/halden-anlayan/pusula/

- `scripts/pusula.py`: hal ve Mercamadrid verisinden Türkiye ve Madrid segmentleri → `pusula/veri.json`
- `scripts/fao.py`: FAOSTAT'tan ürün × ülke alan ve verimi → `pusula/dunya.json`
- `.github/workflows/pusula.yml`: her pazartesi otomatik çalışır; Actions sekmesinden elle de başlatılır.

Yapay zekâ ve ücretli servis kullanılmaz. FAO dosyası henüz inmediyse sayfada "Dünya" düğmesi görünmez.

- `scripts/tahmin.py` ve `.github/workflows/pusula-tahmin.yml`: her salı TimesFM 2.5'i basit yöntemlerle yarıştırır → `pusula/tahmin.json`. Tahmin yalnız TimesFM'in kazandığı segmentlerde gösterilir.
- `scripts/hacim.py`: önümüzdeki 3 ve 12 ayın hal hacmi ve değeri → `pusula/pazar.json`. TimesFM kazanamazsa iyi olan basit yöntem yazılır.
