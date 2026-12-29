import pandas as pd,numpy as np
x=pd.read_csv('x/closing_odds.csv.gz');x['an']=pd.to_datetime(x.match_date).dt.year;print(len(x),x.league.nunique(),x.groupby('an').size().to_dict())
A=x[['avg_odds_home_win','avg_odds_draw','avg_odds_away_win']].values;M=x[['max_odds_home_win','max_odds_draw','max_odds_away_win']].values;N=x[['n_odds_home_win','n_odds_draw','n_odds_away_win']].values
G=np.stack([x.home_score>x.away_score,x.home_score==x.away_score,x.home_score<x.away_score],1);ok=(A>1).all(1)&(M>=1).all(1)&x.home_score.notna().values;x,A,M,N,G=x[ok].reset_index(drop=True),A[ok],M[ok],N[ok],G[ok];an=x.an.values
print('marge moyenne',round(100*((1/A).sum(1).mean()-1),1),'à la meilleure cote',round(100*((1/M).sum(1).mean()-1),1))
YR=np.repeat(an[:,None],3,1)
def L(nom,k,C=M):
    y=np.where(G,C-1,-1.)[k];q=YR[k]
    if len(y)<100:return print(' ',nom,len(y),'trop peu')
    print(f'  {nom:52} {len(y):7} {100*y.mean():+6.2f} % ± {196*y.std()/len(y)**.5:4.2f} cote {C[k].mean():.2f} | '+' '.join(f'{z%100}:{100*y[q==z].mean():+.1f}' for z in np.unique(q)))
print('prix par tranche, cote moyenne puis meilleure cote')
for lo,hi in((1,1.2),(1.2,1.5),(1.5,2),(2,3),(3,5),(5,10),(10,999)):k=(A>=lo)&(A<hi);L(f'moyenne {lo}-{hi}',k,A);L(f'meilleure {lo}-{hi}',k,M)
s=(1/A).sum(1,keepdims=True)
def power(A):
    lo=np.full(len(A),.5);hi=np.full(len(A),2.)
    for _ in range(40):m=(lo+hi)/2;g=((1/A)**m[:,None]).sum(1)>1;lo=np.where(g,m,lo);hi=np.where(g,hi,m)
    return (1/A)**m[:,None]
P=power(A);E=M*P-1;np.save('P.npy',P)
print('règle publiée en 2017 : cote max > 1/(1/moyenne - 0,05), au moins 4 bookmakers')
K=(M>1/np.maximum(1/A-.05,1e-6))&(1/A>.05)&(N>=4);L('Kaunitz',K)
for t in(0,.01,.02,.04,.06,.1):
    L(f'écart > {t:.0%}, 8 bookmakers et plus',(E>t)&(E<.3)&(N>=8));L(f'   dont favoris cote 1,2-2,5',(E>t)&(E<.3)&(N>=8)&(M<=2.5)&(M>=1.2))
B=x[['top_bookie_home_win','top_bookie_draw','top_bookie_away_win']].values;k=(E>.02)&(E<.3)&(N>=8)&(M<=2.5)
print('qui affiche ces bonnes cotes (favoris, écart > 2 %) ?')
for b,n in pd.Series(B[k]).value_counts().head(18).items():L(str(b),k&(B==b))
