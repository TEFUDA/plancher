import sys;sys.path.insert(0,'/home/claude/btb')
import pandas as pd,numpy as np
x=pd.read_csv('/home/claude/btb/x/closing_odds.csv.gz');A=x[['avg_odds_home_win','avg_odds_draw','avg_odds_away_win']].values;M=x[['max_odds_home_win','max_odds_draw','max_odds_away_win']].values;N=x[['n_odds_home_win','n_odds_draw','n_odds_away_win']].values.min(1)
G=np.stack([x.home_score>x.away_score,x.home_score==x.away_score,x.home_score<x.away_score],1);ok=(A>1).all(1)&(M>=1).all(1)&x.home_score.notna().values;x,A,M,N,G=x[ok].reset_index(drop=True),A[ok],M[ok],N[ok],G[ok]
lo,hi=np.full(len(A),.5),np.full(len(A),2.)
for _ in range(40):m=(lo+hi)/2;g=((1/A)**m[:,None]).sum(1)>1;lo=np.where(g,m,lo);hi=np.where(g,hi,m)
P=(1/A)**m[:,None];E=M*P-1;an=pd.to_datetime(x.match_date).dt.year.values;ml=x.league.map(pd.Series(N).groupby(x.league.values).mean()).values
yr=an
def L(n,k):
    y=np.where(G,M-1,-1.)[k]
    if len(y)<150:return
    a=np.repeat(yr[:,None],3,1)[k];u,v=y[a<=2010],y[a>2010];print(f'{n:44} {len(y):6} {100*y.mean():+6.1f} ± {196*y.std()/len(y)**.5:4.1f} cote {M[k].mean():.2f} | 2005-10 {100*u.mean():+.1f} 2011-15 {100*v.mean():+.1f}')
F=(M>=1.2)&(M<=2.5)
for a,b in((3,6),(6,10),(10,14),(14,18),(18,22),(22,26),(26,40)):
    z=(ml>=a)&(ml<b)&(N>=4);print('-- ligues suivies par',a,'a',b,'livres en moyenne :',z.sum(),'matchs',len(set(x.league[z])),'ligues, marge',round(100*((1/A[z]).sum(1).mean()-1),1))
    for t,u in((.02,.05),(.05,.1),(.1,.3)):L(f'   favoris ecart {t}-{u}',F&(E>t)&(E<=u)&z[:,None])
nom=x.league.str.lower()
for n,r in(('femmes','women|feminin|frauen'),('jeunes U17-U23','u17|u18|u19|u20|u21|u23|youth|primavera'),('reserves','reserve'),('coupes','cup|copa|coupe|pokal|coppa'),('amicaux','friendl'),('D3 et moins','division 3|3\\.|third|league two|league one|regional|conference|serie c|serie d|national 2')):
    z=nom.str.contains(r).values&(N>=4);print('--',n,z.sum())
    for t,u in((.02,.05),(.05,.3)):L(f'   favoris ecart {t}-{u}',F&(E>t)&(E<=u)&z[:,None])
