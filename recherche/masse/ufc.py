import pandas as pd,numpy as np
x=pd.read_csv('/home/claude/src/nlbair_ufc-data/data/ufc_all_fights_wide.csv',low_memory=False);dec=lambda a:np.where(a>0,1+a/100,1+100/np.abs(a))
x=x[x.has_odds.astype(str).str.lower().eq('true')&x.favorite_won.notna()&x.f1_open.notna()&x.f1_close_high.notna()&x.f2_close_high.notna()];f1=((x.favorite_open==1)==(x.favorite_won.astype(str).str.lower()=='true')).values;an=x.event_year.values
O=np.stack([dec(x.f1_open.values.astype(float)),dec(x.f2_open.values.astype(float))],1);H=np.stack([dec(x.f1_close_high.values.astype(float)),dec(x.f2_close_high.values.astype(float))],1);B=np.stack([dec(x.f1_close_low.values.astype(float)),dec(x.f2_close_low.values.astype(float))],1);G=np.stack([f1,~f1],1);P=np.stack([x.f1_close_prob_novig,x.f2_close_prob_novig],1).astype(float);PO=np.stack([x.f1_open_prob_novig,x.f2_open_prob_novig],1).astype(float);A=np.stack([an,an],1)
print(len(x),'combats',an.min(),an.max(),'marge ouverture',round(100*((1/O).sum(1).mean()-1),1),'meilleure cote clôture',round(100*((1/H).sum(1).mean()-1),1))
def L(n,k,C):
    y=np.where(G,C-1,-1.)[k];q=A[k]
    if len(y)>60:print(f'  {n:52} {len(y):5} {100*y.mean():+6.1f} % ± {196*y.std()/len(y)**.5:4.1f} | '+' '.join(f'{z%100}:{100*y[q==z].mean():+.0f}' for z in np.unique(q)))
for lo,hi in((1,1.25),(1.25,1.5),(1.5,1.9),(1.9,2.5),(2.5,4),(4,50)):L(f'meilleure cote de clôture {lo}-{hi}',(H>=lo)&(H<hi),H)
E=H*P-1
for t in(0,.02,.04):L(f'meilleure clôture > juste prix + {t:.0%}',E>t,H);L(f'  dont favoris (cote < 1,9)',(E>t)&(H<1.9),H)
for t in(.03,.06,.1):L(f'cote qui a baissé de plus de {t:.0%} (suivre, au prix final)',P-PO>t,H);L(f'cote qui a monté de plus de {t:.0%} (contre-pied)',P-PO<-t,H)
