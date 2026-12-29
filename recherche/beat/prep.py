import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
SH=[9,24,19,26];HS=[23,35,47,53,59,63,65,67,69,70]
def power(A):
    lo=np.full(A.shape[0],.5);hi=np.full(A.shape[0],2.5)
    for _ in range(30):m=(lo+hi)/2;g=((1/A)**m[:,None]).sum(1)>1;lo=np.where(g,m,lo);hi=np.where(g,hi,m)
    return (1/A)**m[:,None]
def pow4(O):   # O (n,32,3) -> justes prix par livre
    n,b,_=O.shape;F=O.reshape(-1,3);k=np.isfinite(F).all(1)&(F>1).all(1);R=np.full(F.shape,np.nan,'float32');z=(1/F[k]).sum(1);g=np.flatnonzero(k)[(z>.97)&(z<1.35)];R[g]=power(F[g]);return R.reshape(n,b,3)
T=[]
for n in('odds_series','odds_series_b'):
    A=np.load(n+'.npy',mmap_mode='r');I=pd.read_pickle(n+'.pkl');mt=pd.read_csv(f'x/{n}_matches.csv.gz',skipinitialspace=True,encoding='latin-1',on_bad_lines='skip').drop_duplicates('match_id').set_index('match_id');lg=I.match_id.map(mt.league).fillna('?').values;d=pd.to_datetime(I.match_date).values
    hs,as_=I.score_home.values,I.score_away.values;G=np.stack([hs>as_,hs==as_,hs<as_],1)
    for a in range(0,len(A),6000):
        S=np.array(A[a:a+6000],dtype='float32');S[S<=1]=np.nan;C={}
        for h in sorted(set(HS+[71]+[max(0,h-k) for h in HS for k in(1,3,6,12,24)]+[h+1 for h in HS])):
            O=S[...,h];P=pow4(O);C[h]=(O if h in HS or h-1 in HS or h==71 else None,np.nanmean(P,1),np.nanmean(P[:,SH],1),np.nanstd(P,1),np.isfinite(P[...,0]).sum(1),P if h in HS else None)
        for h in HS:
            O,p,ps,sd,nb,PP=C[h];O1=C[h+1][0];ok=np.isfinite(O)&np.isfinite(PP[...,:1])
            Oo=np.where(ok,O,0);m=Oo.max(1);lv=Oo.argmax(1)
            for i in range(3):
                q=np.flatnonzero((nb>=8)&(m[:,i]>1)&(m[:,i]<8));b=lv[q,i]
                # juste prix sans le bookmaker joué
                px=PP[q,:,i];px=px.copy();px[np.arange(len(q)),b]=np.nan;pex=np.nanmean(px,1);med=np.nanmedian(px,1)
                f=dict(match=a+q+(0 if n=='odds_series' else 10**6),serie=n,d=d[a+q],lg=lg[a+q],h=h,i=i,cote=m[q,i],livre=b,p=pex,med=med,ps=ps[q,i],sd=sd[q,i],nb=nb[q],w=G[a+q,i],pf=C[71][1][q,i],psf=C[71][2][q,i],reste=O1[q,b,i],cf=C[71][0][q,b,i],nul=p[q,1],fav=p[q].max(1),second=np.sort(np.where(ok[q,:,i],O[q,:,i],0),1)[:,-2])
                for k in(1,3,6,12,24):f[f'c{k}']=p[q,i]-C[max(0,h-k)][1][q,i];f[f's{k}']=ps[q,i]-C[max(0,h-k)][2][q,i]
                for z,nm in((3,'unibet'),(15,'betclic'),(1,'bwin')):f[nm]=O[q,z,i]
                T.append(pd.DataFrame({k:(v.astype('float32') if getattr(v,'dtype',None)==np.float64 else v) for k,v in f.items()}))
    print(n,sum(map(len,T)),flush=True)
pd.concat(T,ignore_index=True).to_pickle('T.pkl')
