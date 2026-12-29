import pandas as pd,numpy as np
x=pd.read_csv('/home/claude/src/minmaxxxer_pinnacle-historical-odds/data/pinnacle_closing_odds_2024_25.csv');print(x.groupby('sport').size().to_dict(),x.result.value_counts().to_dict())
def power(O):
    P=[]
    for o in O:
        o=o[np.isfinite(o)]
        if len(o)<2:P.append([np.nan]*3);continue
        a,b=.5,2.
        for _ in range(40):
            c=(a+b)/2
            if ((1/o)**c).sum()>1:a=c
            else:b=c
        p=(1/o)**c;P.append(list(p)+[np.nan]*(3-len(p)))
    return np.array(P)
for sp,d in x.groupby('sport'):
    d=d[d[['open_home','open_away','close_home','close_away']].notna().all(axis=1)];nul=d.open_draw.notna().any();c=['home','away']+(['draw'] if nul else [])
    if nul:d=d[d.open_draw.notna()&d.close_draw.notna()]
    O=d[['open_'+z for z in c]].values.astype(float);C=d[['close_'+z for z in c]].values.astype(float);PO,PC=power(O)[:,:len(c)],power(C)[:,:len(c)];G=np.stack([(d.result==z).values for z in c],1)
    print(f'\n== {sp} : {len(d)} matchs ; marge ouverture {100*((1/O).sum(1).mean()-1):.1f} % clôture {100*((1/C).sum(1).mean()-1):.1f} %')
    ll=lambda P:-np.log(np.clip((P*G).sum(1),1e-9,1)).mean();print('   erreur de prévision ouverture',round(ll(PO),4),'clôture',round(ll(PC),4))
    Y=np.where(G,O-1,-1.);YC=np.where(G,C-1,-1.);mv=PC-PO
    for nom,k in(('cote d’ouverture qui baissera de ≥ 3 pts',mv>.03),('cote qui montera de ≥ 3 pts',mv<-.03)):print(f'   {nom}: {k.sum()} paris ouverture {100*Y[k].mean():+.1f} % ± {196*Y[k].std()/max(1,k.sum())**.5:.1f} ; clôture {100*YC[k].mean():+.1f} % ± {196*YC[k].std()/max(1,k.sum())**.5:.1f}')
    for lo,hi in((1,1.3),(1.3,1.6),(1.6,2.2),(2.2,4),(4,99)):
        k=(C>=lo)&(C<hi)
        if k.sum()>150:print(f'   clôture {lo}-{hi}: {k.sum()} paris {100*YC[k].mean():+.1f} % ± {196*YC[k].std()/k.sum()**.5:.1f}')
