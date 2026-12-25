"""FAOSTAT "Crops and livestock products" (QCL) → pusula/dunya.json : ürün × ülke, alan / üretim / verim.
Toplu dosya büyük (yüzlerce MB) olduğu için diske iner, satır satır okunur. FAO veriyi değiştirmediyse indirilmez.
Kullanım: python scripts/fao.py            (gerçek veri)
          python scripts/fao.py dosya.zip  (elle indirilmiş dosya)"""
import csv,io,json,shutil,sys,tempfile,urllib.request,zipfile
from collections import defaultdict
from pathlib import Path
P=Path(__file__).resolve().parent.parent/'pusula'; OUT=P/'dunya.json'
KAT='https://bulks-faostat.fao.org/production/datasets_E.json'
UA={'User-Agent':'Mozilla/5.0 (compatible; agrihubai-segment-pusulasi/1.0; +https://github.com/agrihubai/halden-anlayan)'}
# FAO ürün kodu: (Türkçe ad, tür, FAO adında geçmesi gereken kelime, AgriGap/Atlas anahtarı)
U={388:('Domates','Sebze','tomato','domates'),397:('Hıyar (salatalık)','Sebze','cucumber','hiyar'),401:('Biber','Sebze','pepper','biber'),399:('Patlıcan','Sebze','eggplant','patlican'),372:('Marul','Sebze','lettuce','marul'),
394:('Kabak ve bal kabağı','Sebze','pumpkin','kabak'),403:('Soğan (kuru)','Sebze','onion','sogan'),426:('Havuç ve şalgam','Sebze','carrot','havuc'),358:('Lahana','Sebze','cabbage','lahana'),393:('Karnabahar ve brokoli','Sebze','cauliflower','brokoli'),
373:('Ispanak','Sebze','spinach','ispanak'),406:('Sarımsak','Sebze','garlic','sarimsak'),366:('Enginar','Sebze','artichoke','enginar'),367:('Kuşkonmaz','Sebze','asparagus','-'),414:('Taze fasulye','Sebze','bean','fasulye'),417:('Bezelye (taze)','Sebze','pea','bezelye'),
116:('Patates','Sebze','potato','patates'),122:('Tatlı patates','Sebze','sweet potato','-'),567:('Karpuz','Meyve','watermelon','karpuz'),568:('Kavun','Meyve','melon','kavun'),544:('Çilek','Meyve','strawberr','cilek'),547:('Ahududu','Meyve','raspberr','-'),552:('Yaban mersini','Meyve','blueberr','-'),
515:('Elma','Meyve','apple','elma'),521:('Armut','Meyve','pear','armut'),526:('Kayısı','Meyve','apricot','kayisi'),531:('Kiraz','Meyve','cherr','kiraz'),534:('Şeftali ve nektarin','Meyve','peach','seftali'),536:('Erik','Meyve','plum','erik'),560:('Üzüm','Meyve','grape','uzum'),569:('İncir','Meyve','fig','incir'),
572:('Avokado','Meyve','avocado','avokado'),571:('Mango','Meyve','mango','mango'),592:('Kivi','Meyve','kiwi','kivi'),587:('Trabzon hurması','Meyve','persimmon','cennet-elmasi'),486:('Muz','Meyve','banana','muz'),490:('Portakal','Meyve','orange','portakal'),495:('Mandalina','Meyve','tangerine','mandalina'),497:('Limon ve misket limonu','Meyve','lemon','limon'),507:('Greyfurt','Meyve','grapefruit','greyfurt'),574:('Ananas','Meyve','pineapple','ananas'),600:('Papaya','Meyve','papaya','-'),
15:('Buğday','Tarla','wheat','-'),44:('Arpa','Tarla','barley','-'),56:('Mısır','Tarla','maize','-'),27:('Çeltik','Tarla','rice','-'),236:('Soya','Tarla','soya','-'),267:('Ayçiçeği','Tarla','sunflower','-'),270:('Kolza (kanola)','Tarla','rape','-'),157:('Şeker pancarı','Tarla','sugar beet','-'),191:('Nohut','Tarla','chick','-'),201:('Mercimek','Tarla','lentil','-')}
ac=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=300)
eski=json.loads(OUT.read_text('utf-8')) if OUT.exists() else {}
if len(sys.argv)>1: yol,surum=sys.argv[1],'elle'
else:
    k=json.loads(ac(KAT).read().decode('utf-8-sig')); L=k
    while isinstance(L,dict): L=next(v for v in L.values() if isinstance(v,(dict,list)))
    q=next(x for x in L if x.get('DatasetCode')=='QCL'); surum=q.get('DateUpdate','')
    if surum and surum==eski.get('surum'): print('FAO verisi değişmemiş:',surum); sys.exit(0)
    yol=tempfile.mkdtemp()+'/qcl.zip'
    with ac(q['FileLocation'].replace(' ','%20')) as r,open(yol,'wb') as f: shutil.copyfileobj(r,f,1<<20)
    print('indirildi:',Path(yol).stat().st_size)
UL=json.loads((P/'ulkeler.json').read_text('utf-8'))
V=defaultdict(dict); ymax=0; ters=set()
with zipfile.ZipFile(yol) as z:
    ad=next(n for n in z.namelist() if n.endswith('(Normalized).csv'))
    with z.open(ad) as h: kod='utf-8-sig' if h.read(1<<20).decode('utf-8','ignore').count('\ufffd')==0 else 'latin-1'
    with z.open(ad) as h:
        for r in csv.DictReader(io.TextIOWrapper(h,kod,errors='replace',newline='')):
            try: ic=int(r['Item Code'])
            except ValueError: continue
            if ic not in U: continue
            e={'area harvested':'a','production':'t'}.get(r['Element'].strip().lower())
            m=r['Area Code (M49)'].strip("' ").zfill(3)
            if not e or m not in UL or not r['Value']: continue      # bölge toplamları ve Çin toplamı (159) UL'de yok
            if U[ic][2] not in r['Item'].lower(): ters.add((ic,r['Item'])); continue
            y=int(r['Year']); ymax=max(ymax,y); V[ic,m].setdefault(y,{})[e]=float(r['Value'])
if ters: print('UYARI, kod/ad uyuşmadı ve atlandı:',sorted(ters))
ort=lambda D,ys,e:(lambda x:sum(x)/len(x) if len(x)>=2 else None)([D[y][e] for y in ys if y in D and e in D[y] and 'a' in D[y] and 't' in D[y]])
yeni,once=range(ymax-2,ymax+1),range(ymax-7,ymax-4)
R=defaultdict(list)
for (ic,m),D in V.items():
    a,t,a0,t0=(ort(D,ys,e) for ys in (yeni,once) for e in 'at')
    if a and t: R[ic].append((m,D,a,t,a0,t0))
seg=[]; r3=lambda x,n=3:None if x is None else round(x,n)
for ic,rows in R.items():
    A,T=sum(x[2] for x in rows),sum(x[3] for x in rows); o=[x for x in rows if x[4] and x[5]]; A0,T0=sum(x[4] for x in o),sum(x[5] for x in o)
    for m,D,a,t,a0,t0 in sorted(rows,key=lambda x:-x[2])[:40]:
        if a<20 or not a0: continue
        seg.append(dict(c='W',u=U[ic][0],uk=U[ic][3],t=U[ic][1],s=UL[m],vol=round(t),area=round(a),old=round(a0),g=r3((a/a0)**.2-1),sh=r3(a/A,4),sho=r3(a0/A0,4) if A0 else None,
            p=r3(t/a/(T/A),2),po=r3(t0/a0/(T0/A0),2) if t0 and A0 else None,err=None,turn=round(a),pr=r3(t/a,1),n=len(rows),tr=None,
            mo=[round(D.get(y,{}).get('a',0)) for y in range(ymax-11,ymax+1)],y=[]))
if len(seg)<500 and len(sys.argv)<2: sys.exit(f'HATA: yalnız {len(seg)} satır çıktı; eski dosya korunuyor')
OUT.write_text(json.dumps({'surum':surum,'yil':ymax,'seg':seg},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print('yazıldı:',len(seg),'ürün×ülke,',len(R),'ürün, son yıl',ymax)
