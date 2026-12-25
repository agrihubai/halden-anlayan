"""TimesFM 2.5 sınavı: her segmentte iki basit yöntemle yarışır, kazandığı segmentlerde tahmin aralığı yazar → pusula/tahmin.json

Yarış (son 2 yıl, geçmişe dönük; model her seferinde yalnız o güne kadarki fiyatı görür):
  aynı    : fiyat bugünkü gibi kalır
  mevsim  : bugünkü fiyat × geçen yıl aynı dönemdeki değişim
TimesFM'in kazanması için hatası, bu ikisinden iyi olanınkinden en az %10 düşük olmalı ve sınavın iki yarısında da daha iyi olmalı.
Ücretsizdir: model (Apache 2.0) Hugging Face'ten iner, GitHub'ın kendi makinesinde çalışır."""
import json,os,sys
from datetime import date,timedelta
from pathlib import Path
import numpy as np, pandas as pd, glob
ROOT=Path(__file__).resolve().parent.parent; H=ROOT/'data'; OUT=ROOT/'pusula'/'tahmin.json'
SEG=json.loads((ROOT/'pusula'/'veri.json').read_text('utf-8'))['seg']; D=date.fromisoformat
def haftalik(rows):
    s=pd.Series({pd.Timestamp(a):b for a,b in rows if b and b>0}).sort_index()
    return s.reindex(pd.date_range(s.index[0],s.index[-1],freq='7D'))
sys.path.insert(0,str(ROOT/'scripts'))
import pusula_segment
HKS=pusula_segment.oku(); docs={}; seri={}
mm=pd.concat([pd.read_csv(f,dtype={'kod':str}) for f in glob.glob(str(H/'ham/mercamadrid/*.gz'))]); mm=mm[(mm.kg>0)&(mm.fiyat>0)]
mm=mm.assign(t=mm.kg*mm.fiyat,d=pd.to_datetime(mm.d)).groupby(['kod','d'])[['t','kg']].sum(); mm=mm.t/mm.kg
for x in SEG:
    key=x['c']+'|'+x['id']
    if x['c']=='ES': s=mm[x['id']]; s=s.reindex(pd.date_range(s.index[0],s.index[-1],freq='MS'))
    else:
        u,k=x['id'].split(':',1); d=docs.setdefault(u,json.loads((H/'urun'/f'{u}.json').read_text('utf-8')))
        rows=[(a,b[1]) for a,b in HKS[u][k]['w'].items()] if x['c']=='TR' else d['almeria']['seriler'][k]
        s=haftalik(rows)
        if x['c']=='TR': s=s.iloc[:-1]            # son hafta tamamlanmamış olabilir
    seri[key]=s
if os.environ.get('SAHTE_MODEL'):
    class M:                                      # yalnız kod denemesi için: son değer + rastgele
        def forecast(self,horizon,inputs):
            r=np.random.default_rng(0); p=np.array([np.full(horizon,i[-1])*(1+r.normal(0,.05)) for i in inputs]); return p,np.stack([p]+[p*(1+.06*(j-5)) for j in range(1,10)],-1)
    model=M()
else:
    import torch,timesfm
    torch.set_num_threads(os.cpu_count() or 2)
    model=timesfm.TimesFM_2p5_200M_torch.from_pretrained('google/timesfm-2.5-200m-pytorch',torch_compile=False)
    model.compile(timesfm.ForecastConfig(max_context=416,max_horizon=128,normalize_inputs=False,per_core_batch_size=64,use_continuous_quantile_head=True,force_flip_invariance=True,infer_is_positive=True,fix_quantile_crossing=True))
isler=[]; tut={}
for key,s in seri.items():
    ay=key[:2]=='ES'; HZ=(1,2) if ay else (4,8); L=12 if ay else 52; v=s.to_numpy(float); n=len(v); t=n-1
    bas=max(n-(24 if ay else 104),(36 if ay else 104)); adim=1 if ay else 2
    org=[i for i in range(bas,n-HZ[0]) if np.isfinite(v[i]) and (i-bas)%adim==0 and np.isfinite(v[i+HZ[0]])]
    if len(org)<(15 if ay else 20): continue
    tut[key]=(v,HZ,L,org,s.index)
    for i in org+[t]+([t-HZ[0]] if np.isfinite(v[t-HZ[0]]) else []):
        g=pd.Series(v[:i+1]).interpolate(limit_direction='forward').to_numpy(); g=g[np.isfinite(g)][-416:]; o=g.mean()
        isler.append((key,i,g,o))
print('sınava giren segment:',len(tut),'/',len(seri),'· tahmin sayısı:',len(isler),flush=True)
F={}
for a in range(0,len(isler),512):
    b=isler[a:a+512]; _,q=model.forecast(horizon=8,inputs=[g/o for _,_,g,o in b])
    for (key,i,g,o),z in zip(b,q): F[key,i]=z*o
    print(a+len(b),flush=True)
sonuc={}
for key,(v,HZ,L,org,idx) in tut.items():
    h=HZ[0]; T=[];N=[];S=[];K=[];A=[]
    for i in org:
        ger=v[i+h]; g=pd.Series(v[:i+1]).interpolate().to_numpy(); q=F[key,i][h-1]
        T.append(abs(q[5]-ger)); N.append(abs(v[i]-ger)); a,b=(g[i-L],g[i-L+h]) if i>=L else (np.nan,np.nan)
        S.append(abs(v[i]*(b/a if np.isfinite(a*b) and a>0 else 1)-ger)); K.append(q[1]<=ger<=q[9]); A.append(ger)
    T,N,S,A=map(np.array,(T,N,S,A)); B=N if N.sum()<=S.sum() else S; m=len(T)//2
    kaz=bool(T.sum()<=.9*B.sum() and T[:m].sum()<B[:m].sum() and T[m:].sum()<B[m:].sum())
    e=lambda x:round(float(x.sum()/A.sum()),3); t=len(v)-1; r=lambda x:round(float(x),2)
    o={'n':len(org),'tfm':e(T),'ayni':e(N),'mevsim':e(S),'kazandi':kaz,'kapsama':round(float(np.mean(K)),2),'tarih':idx[t].date().isoformat(),'son':r(v[t])}
    if kaz:
        o['tahmin']=[[hh,*(r(F[key,t][hh-1][j]) for j in (1,5,9))] for hh in HZ]
        if (key,t-h) in F: q=F[key,t-h][h-1]; o['surpriz']=1 if v[t]>q[9] else -1 if v[t]<q[1] else 0
    sonuc[key]=o
oz={}
for c,ad in (('TR','Türkiye'),('AN','Endülüs'),('ES','Madrid')):
    x=[o for k,o in sonuc.items() if k[:2]==c]
    if x: oz[c]={'sinav':len(x),'kazandi':sum(o['kazandi'] for o in x),**{k:round(float(np.median([o[k] for o in x])),3) for k in ('tfm','ayni','mevsim','kapsama')}}; print(ad,oz[c])
OUT.write_text(json.dumps({'tarih':date.today().isoformat(),'ozet':oz,'seg':sonuc},ensure_ascii=False,separators=(',',':')),encoding='utf-8'); print('yazıldı')
