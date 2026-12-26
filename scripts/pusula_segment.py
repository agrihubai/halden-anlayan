"""Segment Pusulası için HKS adlarını segmentlere ayırır. Genel sözlüğün (sozluk/urunler.json) üstüne düzeltmeler uygular;
Hal-den Anlayan panosunu değiştirmez. Düzeltmek için DUZELT listesine satır ekle: (ad kalıbı, ürün, segment, etiket). Ürün None = veri dışı."""
import re,sys
from collections import defaultdict
from pathlib import Path
import csv,gzip
from datetime import date,timedelta
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_data as B
DUZELT=[(re.compile(a),*b) for a,*b in [
 (r'^SALATALIK (SILOR|CENGELKOY)','hiyar','silor','Silor (badem, Çengelköy)'),      # aynı tip (ıslahçı düzeltmesi)
 (r'^UZUM BEYAZ (KIRMIZI|MOR|KARDINAL)','uzum','renkli','Kırmızı ve mor'),            # kaynakta 'beyaz' altında yazılıyor
 (r'^UZUM CEKIRDEKSIZ','uzum','cekirdeksiz','Çekirdeksiz'),
 (r'^KARPUZ CEKIRDEKSIZ','karpuz','cekirdeksiz','Çekirdeksiz'),
 (r'^BEYAZ LAHANA','lahana','beyaz','Beyaz'),(r'^KIRMIZI LAHANA','lahana','kirmizi','Kırmızı'),(r'^KARALAHANA','lahana','kara','Karalahana'),(r'^BRUKSEL','lahana','bruksel','Brüksel lahanası'),
 (r'^HAVUC SIYAH','havuc','siyah','Siyah'),(r'^HAVUC$','havuc','standart','Standart (turuncu)'),
 (r'^DOMATES CHERRY','domates','ceri','Çeri'),(r'^DOMATES KOKTEYL','domates','kokteyl','Kokteyl'),(r'^DOMATES AYAS','domates','ayas','Ayaş'),(r'^TURP CIN','turp','cin','Çin'),
 (r'^DOMATES PETEMEK','domates','petemek','Petemek (erik)'),(r'^DOMATES YESIL','domates','yesil','Yeşil (turşuluk)'),
 (r'^MUZ MUZ YERLI','muz','yerli','Yerli (Anamur)'),
 (r'^KEREVIZ SAP','kereviz','sap','Sap kerevizi'),(r'^KEREVIZ$','kereviz','kok','Kök kerevizi'),
 (r'^LIMON OTU',None,None,None),(r'^MANGOSTAN',None,None,None),
 (r'^LIMON LEMAS','limon','lamas','Lamas'),(r'^ARMUT SANTAMARI','armut','santamaria','Santa Maria'),(r'^KAYISI MUT','kayisi','mut','Mut'),
 (r'^KABAK MINI','kabak','mini','Mini'),(r'^KABAK SARI','kabak','sari','Sarı'),(r'^KABAK AMPUL','kabak','ampul','Ampul (yuvarlak)'),(r'^KABAK KARA','kabak','kara','Kara'),
 (r'^BIBER SIVRI MACAR','biber','macar','Macar'),(r'^BIBER SIVRI SUS','biber','sus','Süs'),
 (r'^SOGAN KURU (MOR|KIRMIZI)','sogan','kirmizi','Kırmızı ve mor'),(r'^SOGAN KURU BEYAZ','sogan','gumus','Beyaz (gümüş)'),(r'^SOGAN KURU FRENK','sogan','frenk','Frenk'),(r'^YESIL SOGAN','sogan','yesil','Yeşil'),
 (r'^FASULYE TAZE SARIKIZ','fasulye','sarikiz','Sarıkız'),
 (r'^MANDALINA RIZE','mandalina','rize','Rize'),(r'^MANDALINA KING','mandalina','king','King'),(r'^MANDALINA NOVA','mandalina','nova','Nova'),(r'^MANDALINA IZMIR','mandalina','izmir','İzmir'),(r'^MANDALINA MINOLA','mandalina','minola','Minneola'),(r'^MANDALINA KLEMANTIN','mandalina','klemantin','Klemantin'),
 (r'^PATATES$','patates','standart','Olgun'),
]]
CIPLAK={'DOMATES','SALATALIK','PATLICAN','KABAK','ARMUT','ELMA','ERIK','KAVUN','KARPUZ','LIMON','MANDALINA','PORTAKAL','KIRAZ','KAYISI','INCIR','FASULYE TAZE','MUZ','NEKTARIN'}  # kaynak tip yazmamış
def oku():
    """→ {ürün: {segment: {'ad':etiket,'b':tip belirtilmemiş mi,'w':{pazartesi:(kg,TL/kg)}}}}"""
    S=defaultdict(lambda:defaultdict(lambda:defaultdict(lambda:[0.,0.]))); E={}; onbellek={}
    def sinif(u,c):
        n=B.fold(u if c==u or B.fold(c)=='DIGER' else f'{u} {c}')
        for rx,uk,sk,et in DUZELT:
            if rx.search(n): return uk and (uk,sk,et,0)
        p,s=B.classify_hks(n)
        if not p: return None
        if n in CIPLAK: return p['k'],'belirsiz','Tipi belirtilmemiş',1
        s=s or {'k':'standart','tr':'Standart'}; return p['k'],s['k'],s['tr'],0
    for f in sorted((B.RAW/'hks').glob('*.csv.gz')):
        with gzip.open(f,'rt',encoding='utf-8') as h:
            for r in csv.DictReader(h):
                if B.fold(r['birim'])!='KG': continue
                k=(r['urun'].strip(),r['cins'].strip())
                if k not in onbellek: onbellek[k]=sinif(*k)
                z=onbellek[k]
                if not z: continue
                try: v,p=float(r['hacim']),float(r['fiyat'])
                except ValueError: continue
                if v<=0 or p<=0: continue
                d=date.fromisoformat(r['d']); x=S[z[0]][z[1]][d-timedelta(d.weekday())]; x[0]+=v; x[1]+=v*p; E[z[0],z[1]]=z[2:]
    return {u:{s:{'ad':E[u,s][0],'b':E[u,s][1],'w':{d:(v,t/v) for d,(v,t) in sorted(w.items())}} for s,w in x.items()} for u,x in S.items()}
