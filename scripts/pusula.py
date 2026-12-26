"""Segment Pusulası: hal ve Mercamadrid verisinden segment göstergelerini hesaplar → pusula/veri.json
Yapay zekâ kullanılmaz; bütün sayılar data/ klasöründeki verilerden sabit kurallarla çıkar."""
import json,glob,sys,time,statistics as st,urllib.request
from pathlib import Path
from collections import defaultdict
from datetime import date,timedelta
import pandas as pd
ROOT=Path(__file__).resolve().parent.parent
H=str(ROOT/'data')+'/'
OUT=ROOT/'pusula'/'veri.json'
RAW='https://raw.githubusercontent.com/agrihubai/'
def uzak(yol):
    for n in range(4):
        try: return json.loads(urllib.request.urlopen(RAW+yol,timeout=60).read())
        except Exception as e: print('uyarı:',yol,e); time.sleep(10*(n+1))
    return None            # ulaşılamadı: önceki bağlantılar korunur
D=date.fromisoformat
med=lambda x: st.median(x) if x else None
r=lambda x,n=3: None if x is None else round(x,n)
out=[]
def add(**k): out.append(k)
# ---- Türkiye
sys.path.insert(0,str(ROOT/'scripts'))
import pusula_segment
HKS=pusula_segment.oku()
for f in sorted(glob.glob(H+'urun/*.json')):
    u=json.load(open(f)); S=HKS.get(u['k'])
    if not S: continue
    W={k:v['w'] for k,v in S.items()}
    last=max(max(w) for w in W.values()); last-=timedelta(7)   # son tam hafta
    win=lambda e:[e-timedelta(7*i) for i in range(52)]
    now,old=win(last),win(last-timedelta(364*3))
    tot=lambda ws:sum(w[d][0] for w in W.values() for d in ws if d in w)
    tn,to=tot(now),tot(old)
    for k,w in W.items():
        vn=sum(w[d][0] for d in now if d in w); vo=sum(w[d][0] for d in old if d in w)
        nw=sum(d in w for d in now); no=sum(d in w for d in old)
        def prem(ws):
            q=[]
            for d in ws:
                if d not in w: continue
                o=[x[d] for kk,x in W.items() if kk!=k and d in x]
                v=sum(a for a,_ in o)
                if v>0: q.append(w[d][1]/(sum(a*b for a,b in o)/v))
            return med(q) if len(q)>=8 else None
        e=a=0
        for i in range(104):
            d=last-timedelta(7*i); p=d-timedelta(28)
            if d in w and p in w: e+=abs(w[d][1]-w[p][1]); a+=w[d][1]
        turn=sum(w[d][0]*w[d][1] for d in now if d in w)
        mo=[sum(w[d][0] for d in now if d in w and d.month==m) for m in range(1,13)]
        yil=[]
        for y in range(3,-1,-1):
            yil.append(round(sum(w[d][0] for d in win(last-timedelta(364*y)) if d in w)/1000))
        add(c='TR',id=u['k']+':'+k,u=u['tr'],uk=u['k'],t=u['tur'],s=S[k]['ad'] if len(S)>1 else 'Tüm tipler',b=S[k]['b'] if len(S)>1 else 0,vol=round(vn/1000),old=round(vo/1000),pv=round(tn/1000),
            g=r((vn/vo)**(1/3)-1) if vo>0 and no>=8 else None, sh=r(vn/tn) if tn else None, sho=r(vo/to) if to else None,
            p=r(prem(now),2),po=r(prem(old),2),err=r(e/a,2) if a and nw>=12 else None,turn=round(turn/1e6),pr=r(turn/vn,1) if vn else None,mo=[round(x/1000) for x in mo],y=yil,n=len(S),tr=None)
SON={'TR':last.isoformat()}
# ---- Madrid
N={}
for l in '''F1 01 Avokado avokado;F1 02 Kayısı kayisi;F1 04 Trabzon hurması cennet-elmasi;F1 05 Kestane kestane;F1 06 Kiraz kiraz;F1 07 Erik erik;F1 09 Çerimoya -;F1 12 Çilek cilek;F1 13 Nar nar;F1 14 İncir incir;F1 15 Limon limon;F1 16 Mandalina mandalina;F1 17 Elma elma;F1 18 Şeftali seftali;F1 19 Kavun kavun;F1 20 Ayva ayva;F1 21 Portakal portakal;F1 22 Nektarin nektarin;F1 23 Yenidünya malta-erigi;F1 25 Paraguayo şeftali (yassı) seftali;F1 26 Armut armut;F1 29 Ananas ananas;F1 30 Muz muz;F1 31 Greyfurt greyfurt;F1 32 Karpuz karpuz;F1 33 Üzüm uzum;F1 42 Mango mango;F1 43 Kivi kivi;F1 44 Ahududu -;F1 48 Pitahaya pitahaya;F1 57 Misket limonu -;F1 60 Papaya -;F1 75 Yaban mersini -;F2 01 Pazı pazi;F2 02 Sarımsak sarimsak;F2 03 Enginar enginar;F2 05 Kereviz kereviz;F2 06 Patlıcan patlican;F2 07 Tatlı patates -;F2 08 Kabak kabak;F2 09 Bal kabağı bal-kabagi;F2 12 Soğan sogan;F2 13 Lahana lahana;F2 14 Karnabahar karnabahar;F2 15 Mantar mantar;F2 18 Escarola -;F2 19 Kuşkonmaz -;F2 20 Ispanak ispanak;F2 21 Bezelye bezelye;F2 22 Bakla bakla;F2 23 Fasulye fasulye;F2 24 Marul marul;F2 25 Kırmızı lahana lahana;F2 26 Şalgam salgam;F2 28 Hıyar (salatalık) hiyar;F2 29 Maydanoz maydanoz;F2 30 Biber biber;F2 31 Pırasa pirasa;F2 33 Turp turp;F2 34 Pancar pancar;F2 35 Kültür mantarı (diğer) mantar;F2 36 Domates domates;F2 37 Havuç havuc;F2 47 Brokoli brokoli;F2 48 Yuka -;F2 52 Mısır dari;F2 56 Rezene -;F2 57 Zencefil zencefil;F2 73 Pak choi -;F3 01 Patates patates'''.split(';'):
    a=l.split(); N[a[0]+' '+a[1]]=(' '.join(a[2:-1]),a[-1])
m=pd.concat([pd.read_csv(f,dtype={'kod':str}) for f in glob.glob(H+'ham/mercamadrid/*.gz')]); m['d']=pd.to_datetime(m.d); m['g']=m.kod.str[:5]
m=m[m.g.isin(N)&~m.cesit.str.contains('RESTO')&(m.kg>0)&(m.fiyat>0)]
LM=m.d.max(); per=lambda y:(m.d>LM-pd.DateOffset(years=y+1))&(m.d<=LM-pd.DateOffset(years=y)); P=[m[per(y)] for y in range(4)]
SON['ES']=LM.date().isoformat()
for (g,kod),x in P[0].groupby(['g','kod']):
    nm=x.cesit.iloc[-1]; prod=P[0][P[0].g==g]; prodo=P[3][P[3].g==g]
    o=P[3][P[3].kod==kod]; vn,vo=x.kg.sum(),o.kg.sum()
    def mon(df): 
        q=df.assign(t=df.kg*df.fiyat).groupby('d')[['kg','t']].sum(); return q
    def prem(A,B):
        a=mon(A); b=mon(B[B.kod!=kod]); j=a.join(b,rsuffix='2',how='inner'); q=(j.t/j.kg)/(j.t2/j.kg2)
        return float(q.median()) if len(q)>=3 else None
    q=mon(x); z=mon(m[m.kod==kod]); pp=(z.t/z.kg); pp=pp[pp.index>LM-pd.DateOffset(years=2)]; e=(pp-pp.shift(1)).abs().sum()/pp.iloc[1:].sum() if len(pp)>8 else None
    og=x.groupby('mense').kg.sum().sort_values(ascending=False)
    add(c='ES',id=kod,u=N[g][0],uk=N[g][1],t='Meyve' if g[:2]=='F1' else 'Sebze',s=nm.capitalize(),vol=round(vn/1000),old=round(vo/1000),pv=round(prod.kg.sum()/1000),
        g=r((vn/vo)**(1/3)-1) if vo>0 else None,sh=r(vn/prod.kg.sum()),sho=r(vo/prodo.kg.sum()) if len(prodo) else None,p=r(prem(x,prod),2),po=r(prem(o,prodo),2) if len(o) else None,
        err=r(e,2),turn=r(q.t.sum()/1e6,1),pr=r(q.t.sum()/vn,2),mo=[round(float(x[x.d.dt.month==k].kg.sum())/1000) for k in range(1,13)],y=[round(P[i][P[i].kod==kod].kg.sum()/1000) for i in (3,2,1,0)],n=int(prod.kod.nunique()),
        tr=[[k.title(),round(float(v)/vn*100)] for k,v in og.head(4).items()])
# ---- Endülüs (Junta, haftalık üretici/depo fiyatı; hacim yok)
SA=None
for f in sorted(glob.glob(H+'urun/*.json')):
    u=json.load(open(f)); A=(u['almeria'] or {}).get('seriler') or {}
    if A:
        z=max(D(v[-1][0]) for v in A.values()); SA=max(SA or z,z)
SON['AN']=SA.isoformat()
for f in sorted(glob.glob(H+'urun/*.json')):
    u=json.load(open(f)); A=(u['almeria'] or {}).get('seriler') or {}; best={}
    for k,v in A.items():
        tip,cat,pos=k.split(' · '); w={D(a):b for a,b in v if b and b>0}; n=sum(d>SA-timedelta(364) for d in w)
        if n>=12 and (n,cat=='I')>best.get(tip,((0,False),))[0]: best[tip]=((n,cat=='I'),k,pos,w,cat)
    for tip,(_,k,pos,w,cat) in best.items():
        yil=lambda b:[d for d in w if SA-timedelta(364*(b+1))<d<=SA-timedelta(364*b)]
        def prem(ds):
            q=[]
            for d in ds:
                o=[x[3][d] for t,x in best.items() if t!=tip and x[2]==pos and d in x[3]]
                if o: q.append(w[d]/(sum(o)/len(o)))
            return med(q) if len(q)>=8 else None
        now=yil(0); q=[w[d]/w[d-timedelta(364*3)] for d in now if d-timedelta(364*3) in w]
        e=a=0
        for d in w:
            if d>SA-timedelta(728) and d-timedelta(28) in w: e+=abs(w[d]-w[d-timedelta(28)]); a+=w[d]
        mo=[[w[d] for d in now if d.month==m] for m in range(1,13)]
        add(c='AN',id=u['k']+':'+k,u=u['tr'],uk=u['k'],t=u['tur'],s=tip.capitalize(),det=cat+' · '+{'almacen':'depo teslimi','alhondiga':'alhóndiga (mezat)','arbol':'ağaçta','campo':'tarlada'}.get(pos,pos),vol=None,old=None,pv=None,
            g=r(med(q)**(1/3)-1) if len(q)>=8 else None,sh=None,sho=None,p=r(prem(now),2),po=r(prem(yil(3)),2),err=r(e/a,2) if a else None,turn=None,pr=r(sum(w[d] for d in now)/len(now),2),
            mo=[round(sum(x)/len(x),2) if x else 0 for x in mo],y=[],n=len(best),tr=None)
MIN={'TR':1000,'ES':200}
keep=[x for x in out if (x['c']=='AN' and x['g'] is not None) or x['c']!='AN' and x['vol']>=MIN[x['c']] and x['g'] is not None and x['old']>=MIN[x['c']]*.1]
print('segment:',len(keep))
if min(sum(x['c']==c for x in keep) for c in MIN)<50: sys.exit('HATA: beklenenden az segment; eski veri korunuyor')
# ---- son 52 haftanın (Madrid: 24 ayın) fiyatı, kart grafiği için
MF=m.assign(t=m.kg*m.fiyat).groupby(['kod','d'])[['t','kg']].sum(); MF=MF.t/MF.kg
AW={}
for f in glob.glob(H+'urun/*.json'):
    u=json.load(open(f))
    for k,v in ((u['almeria'] or {}).get('seriler') or {}).items(): AW[u['k']+':'+k]={D(a):b for a,b in v if b}
for x in keep:
    if x['c']=='ES': g=MF[x['id']]; ds=pd.date_range(end=LM,periods=24,freq='MS'); q=[(d.date(),None if pd.isna(z:=g.get(d)) else round(float(z),2)) for d in ds]
    else:
        e=D(SON[x['c']]); ds=[e-timedelta(7*i) for i in range(51,-1,-1)]
        if x['c']=='TR': a,b=x['id'].split(':',1); w={d:v[1] for d,v in HKS[a][b]['w'].items()}
        else: w=AW[x['id']]
        q=[(d,None if w.get(d) is None else round(w[d],2 if x['c']=='AN' else 1)) for d in ds]
    x['h']=[v for _,v in q]; z=[(d,v) for d,v in q if v is not None]; x['hs']=[z[-1][0].isoformat(),z[-1][1]] if z else None
# ---- bağlantılar
T=uzak('agrigap/main/core/targets.json'); T=[] if T is None else T if isinstance(T,list) else next(v for v in T.values() if isinstance(v,list))
AG={'Avokado':['avokado'],'Biber':['biber'],'Brokoli & karnabahar':['brokoli','karnabahar'],'Domates':['domates'],'Elma':['elma'],'Enginar':['enginar'],'Hıyar':['hiyar'],'Ispanak':['ispanak'],'Kavun':['kavun'],'Marul':['marul'],'Muz':['muz'],'Nar':['nar'],'Patates':['patates'],'Portakal':['portakal'],'Sarımsak':['sarimsak'],'Trabzon hurması':['cennet-elmasi'],'Çilek':['cilek'],'Üzüm':['uzum'],'İncir':['incir']}
pb=defaultdict(list)
for t in T:
    for k in AG.get(t['crop'],[]):
        if t.get('report'): pb[k].append([t['focus'],t['report']])
A=uzak('transfer-atlas/main/data/atlas_v3.json'); A=[] if A is None else A if isinstance(A,list) else next(v for v in A.values() if isinstance(v,list))
AT={'Tomato':['domates'],'Pepper':['biber'],'Cucumber':['hiyar'],'Melon':['kavun'],'Watermelon':['karpuz'],'Eggplant':['patlican'],'Lettuce':['marul'],'Brassica (Broccoli/Cabbage/Cauliflower)':['brokoli','lahana','karnabahar'],'Carrot':['havuc'],'Onion':['sogan']}
gn=defaultdict(list)
for a in A:
    for k in AT.get(a['crop'],[]): gn[k].append([a['trait'],a['gene_label']])
onceki=json.loads(OUT.read_text('utf-8')) if OUT.exists() else {}
pb,gn=pb or onceki.get('pb',{}),gn or onceki.get('gn',{})
OUT.write_text(json.dumps({'son':SON,'seg':keep,'pb':pb,'gn':gn},ensure_ascii=False,separators=(',',':')).replace('i\u0307','i'),encoding='utf-8')
print('yazıldı:',OUT,OUT.stat().st_size)
