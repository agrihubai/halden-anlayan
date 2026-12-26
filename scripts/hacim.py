"""Pazar hacmi ve değeri tahmini: önümüzdeki 3 ve 12 ayın toplamı → pusula/pazar.json (Türkiye halleri ve Mercamadrid)

TimesFM 2.5 geçmişe dönük sınavda basit yöntemlerle yarışır; model her seferinde yalnız o güne kadarki veriyi görür.
  son     : önümüzdeki dönem, son dönem kadar olur
  egilim  : geçen yılın aynı dönemi × son bir yılın büyümesi
TimesFM kazanırsa (hata en az %10 düşük, sınavın iki yarısında da daha iyi) onun tahmini, yoksa iyi olan basit yöntem yazılır.
Aralık, seçilen yöntemin geçmişteki sapmalarının %10–%90 dilimidir. Değer cari fiyatladır, enflasyon dahildir."""
import glob,json,os,sys
from datetime import date,timedelta
from pathlib import Path
import numpy as np, pandas as pd
ROOT=Path(__file__).resolve().parent.parent; sys.path.insert(0,str(ROOT/'scripts')); import pusula_segment
SEG=[x for x in json.loads((ROOT/'pusula'/'veri.json').read_text('utf-8'))['seg'] if x['c'] in('TR','ES')]
HKS=pusula_segment.oku(); son=max(max(s['w']) for u in HKS.values() for s in u.values())-timedelta(7)   # son tam hafta
ilk=min(min(s['w']) for u in HKS.values() for s in u.values()); hf=[ilk+timedelta(7*i) for i in range((son-ilk).days//7+1)]
m=pd.concat([pd.read_csv(f,dtype={'kod':str}) for f in glob.glob(str(ROOT/'data/ham/mercamadrid/*.gz'))]); m=m[(m.kg>0)&(m.fiyat>0)]
m=m.assign(t=m.kg*m.fiyat,d=pd.to_datetime(m.d)); ay=pd.date_range(m.d.min(),m.d.max(),freq='MS'); tam=m.groupby('d').kg.sum().reindex(ay)
bos=[a for a in ay if not tam[a]>0]; ay=ay[ay>max(bos)] if bos else ay                                 # kaynakta eksik aydan sonrası
mg=m.groupby(['kod','d'])[['kg','t']].sum(); Y={}
for x in SEG:
    k=x['c']+'|'+x['id']
    if x['c']=='TR': u,s=x['id'].split(':',1); w=HKS[u][s]['w']; v=np.array([w.get(d,(0,0))[0] for d in hf]); t=np.array([w.get(d,(0,0))[0]*w.get(d,(0,0))[1] for d in hf])
    else: g=mg.loc[x['id']].reindex(ay).fillna(0); v,t=g.kg.to_numpy(float),g.t.to_numpy(float)
    b=int(np.argmax(v>0)); Y[k,'h'],Y[k,'d']=v[b:],t[b:]                                               # 0 = o hafta hiç satılmamış
if os.environ.get('SAHTE_MODEL'):
    kur=lambda c,b:None
    class M:
        def forecast(self,horizon,inputs): p=np.array([[i[-(52 if len(i)>100 else 12):].mean()]*horizon for i in inputs]); return p,np.repeat(p[...,None],10,-1)
    model=M()
else:
    import torch,timesfm
    torch.set_num_threads(os.cpu_count() or 2); model=timesfm.TimesFM_2p5_200M_torch.from_pretrained('google/timesfm-2.5-200m-pytorch',torch_compile=False)
    kur=lambda c,b:model.compile(timesfm.ForecastConfig(max_context=c,max_horizon=128,normalize_inputs=False,per_core_batch_size=b,use_continuous_quantile_head=False,force_flip_invariance=False,infer_is_positive=True))
F={}; IS={}
for c,ctx,yil,adim,enaz in (('TR',416,52,4,156),('ES',96,12,1,30)):
    L=[]
    for (k,o),y in Y.items():
        if k[:2]!=c or len(y)<enaz+yil//4+1: continue
        n=len(y); org=[i for i in range(n-1,enaz-2,-adim) if i>=n-1-4*yil][::-1]; IS[k,o]=org
        for i in org:
            g=y[:i+1][-ctx:]; z=g.mean()
            if z>0: L.append((k,o,i,g/z,z))
    kur(ctx,64); print(c,len(L),flush=True)
    for a in range(0,len(L),1024):
        b=L[a:a+1024]; _,q=model.forecast(horizon=yil,inputs=[x[3] for x in b])
        for (k,o,i,_,z),p in zip(b,q): F[k,o,i]=np.maximum(p[:,0],0)*z                                 # ortalama: toplam için uygun
        print(a+len(b),flush=True)
R={}; oz={}
for (k,o),org in IS.items():
    y=Y[k,o]; n=len(y); yil=52 if k[:2]=='TR' else 12; c=np.r_[0,y.cumsum()]; top=lambda a,b:c[b+1]-c[a]
    for ad,H in (('3',yil//4),('12',yil)):
        def hepsi(i):
            s=top(i-H+1,i); g=np.clip(top(i-yil+1,i)/top(i-2*yil+1,i-yil),.5,2.5) if i>=2*yil-1 and top(i-2*yil+1,i-yil)>0 else 1
            gy=top(i-yil+1,i-yil+H) if i>=yil-1 else s
            return float(F[k,o,i][:H].sum()) if (k,o,i) in F else 0.,s,gy*g
        dn=[i for i in org if i+H<n]
        if len(dn)<12 or n<yil+1: continue
        A=np.array([top(i+1,i+H) for i in dn]); Q=np.array([hepsi(i) for i in dn]); 
        if A.sum()<=0: continue
        E=abs(Q-A[:,None]); e=E.sum(0)/A.sum(); b=1 if e[1]<=e[2] else 2; h=len(dn)//2
        kaz=bool(e[0]<=.9*e[b] and E[:h,0].sum()<E[:h,b].sum() and E[h:,0].sum()<E[h:,b].sum()); s=0 if kaz else b
        ok=Q[:,s]>0; or_=A[ok]/Q[ok,s]
        if ok.sum()<10: continue
        lo,hi=np.quantile(or_,[.1,.9]); f=hepsi(n-1)[s]; gy=top(n-yil,n-1-yil+H)
        rr=lambda v:float(f'{v:.4g}')
        R.setdefault(k,{}).setdefault(o,{})[ad]=[rr(f),rr(f*min(lo,1)),rr(f*max(hi,1)),rr(gy),round(float(e[s]),3),s,round(float(e[0]),3),round(float(e[b]),3),len(dn)]
        z=oz.setdefault(k[:2]+o+ad,[0,0,[],[]]); z[0]+=1; z[1]+=kaz; z[2].append(e[0]); z[3].append(e[b])
oz={k:{'sinav':a,'kazandi':b,'tfm':round(float(np.median(x)),3),'basit':round(float(np.median(y)),3)} for k,(a,b,x,y) in oz.items()}
print(json.dumps(oz,indent=0)); 
if len(R)<150: sys.exit('HATA: beklenenden az sonuç; eski dosya korunuyor')
(ROOT/'pusula'/'pazar.json').write_text(json.dumps({'tarih':date.today().isoformat(),'son':{'TR':son.isoformat(),'ES':ay[-1].date().isoformat()},'ozet':oz,'seg':R},separators=(',',':')),encoding='utf-8'); print('yazıldı',len(R))
