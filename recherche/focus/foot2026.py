import pandas as pd,numpy as np,sys;sys.path.insert(0,'/home/claude/btb');from prep_f import power
x=pd.read_csv('/home/claude/src/tipsaudit_track-record-public/datasets/tipsaudit-predictions-all.csv',low_memory=False);x=x[x.result.isin(['1','X','2'])].reset_index(drop=True)
K=['home','draw','away'];A=lambda p:x[[p+k for k in K]].values.astype(float)
S,PO,PC,FP=A('best_soft_'),A('pin_open_'),A('pin_close_'),A('fair_prob_');BK=x[['best_soft_book_'+k for k in K]].values
def dv(O):
    k=np.isfinite(O).all(1)&(O>1).all(1);R=np.full(O.shape,np.nan);R[k]=power(O[k]);return R
po,pc=dv(PO),dv(PC);G=np.stack([x.result=='1',x.result=='X',x.result=='2'],1);mo=x.kickoff_utc.str[5:7].values;BO=np.isin(BK.astype(str),['Betfair','Matchbook','Smarkets'])
print('marge meilleure cote',round(100*((1/S).sum(1).mean()-1),2),'Pinnacle ouv',round(100*((1/PO).sum(1).mean()-1),2),'clô',round(100*(np.nanmean((1/PC).sum(1))-1),2),'| fair_prob contre Pinnacle sans marge, écart moyen',round(100*np.nanmean(abs(FP-po)),2),'pts')
def L(nom,k,q=1.,C=S):
    r,c=np.nonzero(k&np.isfinite(C)&(C>1));y=np.where(G[r,c],C[r,c]*q-1,-1.);v=C[r,c]*q*pc[r,c]-1;m=mo[r]
    if len(y)<40:return print(f'  {nom:52} {len(y)} : trop peu')
    print(f'  {nom:52} {len(y):5} {100*y.mean():+6.2f} % ± {196*y.std()/len(y)**.5:5.2f} | avance clôture {100*np.nanmean(v):+5.2f} % ± {196*np.nanstd(v)/len(v)**.5:.2f}, positive {100*np.nanmean(v>0):.0f} % | '+' '.join(f'{z}:{100*y[m==z].mean():+.0f}({(m==z).sum()})' for z in np.unique(m)))
F=(S>=1.2)&(S<=2.5)&~BO;e=S*po-1;ef=S*FP-1;e2=np.fmin(e,ef)
for t in(0,.01,.02,.04,.06):L(f'règle, écart > {t:.0%} sur Pinnacle et prix moyen',F&(e2>t)&(ef<.3))
L('règle > 2 %, cote 2 % plus basse',F&(e2>.02)&(ef<.3),.98)
L('toutes cotes < 4, > 4 %',(S<4)&~BO&(e2>.04)&(e2<.15));L('nuls > 2 %',~BO&(e2>.02)&(e2<.3)&(np.arange(3)==1))
L('sans condition : tous les favoris',F&(po==po.max(1,keepdims=True)))
nb=x.books_priced.values[:,None]
for a,b in((0,12),(12,25),(25,99)):L(f'> 2 %, {a}-{b} bookmakers suivis',F&(e2>.02)&(ef<.3)&(nb>=a)&(nb<b))
print('par bookmaker (> 2 %)');z=F&(e2>.02)&(ef<.3)
for b,n in pd.Series(BK[z]).value_counts().head(16).items():L('  '+b,z&(BK==b))
print('occasions par mois',pd.Series(mo[np.nonzero(z)[0]]).value_counts().sort_index().to_dict(),'matchs',pd.Series(mo).value_counts().sort_index().to_dict())
print('\n===== PROPRE : matchs à partir du 1er octobre 2026 (cotes vraiment affichées au moment du relevé)')
ap=(x.kickoff_utc.values>='2026-10-01')[:,None];inv=(x.teams_reversed_after_logging==0).values[:,None]
for t in(.0,.01,.02,.03,.04,.06):L(f'règle, écart > {t:.0%}',ap&inv&F&(e2>t)&(ef<.3))
for q in(.99,.98,.97):L(f'règle > 2 %, cote {100-100*q:.0f} % plus basse',ap&inv&F&(e2>.02)&(ef<.3),q)
z=ap&inv&F&(e2>.02)&(ef<.3);L('témoin : tous les favoris',ap&F&(po==po.max(1,keepdims=True)))
U=np.char.startswith(BK.astype(str),'Unibet');L('Unibet (toutes versions) > 0',ap&inv&F&U&(e2>0));L('Unibet (toutes versions) > 2 %',z&U);L('hors Unibet > 2 %',z&~U)
L('1xBet > 2 %',z&(BK=='1xBet'));L('Bet365 > 2 %',z&(BK=='Bet365'))
n=ap[:,0].sum();j=pd.to_datetime(x.kickoff_utc[ap[:,0]]).dt.date.nunique();print('matchs',n,'jours',j,'occasions par jour',round(z.any(1).sum()/j,1),'; écart > 1 % :',round((ap&inv&F&(e2>.01)&(ef<.3)).any(1).sum()/j,1))
w=np.nonzero(z);C=S[w];rng=np.random.default_rng(0);print('hasard, cotes justes, 95 % des mondes entre',np.percentile([100*np.where(rng.random(len(C))<1/C,C-1,-1).mean() for _ in range(3000)],[2.5,97.5]).round(1));print(x.country[np.nonzero(z)[0]].value_counts().head(12).to_dict())
