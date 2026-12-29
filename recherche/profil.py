import numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
exec(open('/tmp/fact.py').read().split('for sp in NOM')[0])
print('PROFIL : favori, écart > 1 %, cote 1.2 à 2.5')
for sp in NOM:
    A=np.fromfile(f'/home/claude/evo/{sp}.bin','float32').reshape(-1,13).astype(float);P=A[:,7:10];j=P.argmax(1);i=np.arange(len(A));p=P[i,j];o=A[i,1+j];w=A[i,10+j];ev=p*o-1;v=(ev>.01)&(ev<.15)&(o>1.2)&(o<2.5);y=(w*o-1)[v];s=A[v,0]
    ligne(sp,y,s);print('   par saison',{int(q):(int((s==q).sum()),round(100*y[s==q].mean(),1)) for q in np.unique(s)});print('   réussite %.1f%% cote moyenne %.2f'%(100*w[v].mean(),o[v].mean()),'saisons gagnantes',sum(y[s==q].mean()>0 for q in np.unique(s)),'/',len(np.unique(s)))
    B=100.;tot=100.;m=0;L=y;per=max(1,len(y)//(12*len(np.unique(s))));f=.015;mois=[]
    for q in range(0,len(L),per):
        if q: B+=100;tot+=100
        b0=B
        for x,oo in zip(L[q:q+per],o[v][q:q+per]): B+=min(f*B,50)*x
        mois.append(B-b0)
    print('   banque 100 € + 100 €/mois, mise 1,5 %% plafond 50 € : mis %d, final %d, mois gagnants %.0f%%, %d paris/mois'%(tot,B,100*np.mean(np.array(mois)>0),per))
a=pd.read_pickle('/tmp/mince.pkl');a=a[(a.date<'2025-07-23')&(a.date>='2012-07-01')].sort_values('date').reset_index(drop=True);num=lambda c:pd.to_numeric(a[c],errors='coerce').values
import sys;sys.path[:0]=['/home/claude/plancher/recherche','/home/claude/plancher/app','/home/claude/depot-plancher'];import moteur as M
def dv(X):
    lo=np.full(len(X),.5);hi=np.full(len(X),2.);q=1/X
    for _ in range(40):
        k=(lo+hi)/2;g=(q**k[:,None]).sum(1)>1;lo=np.where(g,k,lo);hi=np.where(g,hi,k)
    return q**k[:,None]
PS=np.c_[num('PSH'),num('PSD'),num('PSA')];PC=np.c_[num('PSCH'),num('PSCD'),num('PSCA')];ok=(PS>1).all(1)&(PC>1).all(1)&((1/PS).sum(1)<1.1)&((1/PC).sum(1)<1.1)
BK=['B365','BW','IW','WH','VC','LB','GB','SB','SJ','BF','1XB','BV','CL','BMGM'];X=np.stack([np.c_[num(b+'H'),num(b+'D'),num(b+'A')] for b in BK],1);mm=(1/X).sum(2);X[~((mm>.99)&(mm<1.2))]=np.nan
# forme : tirs cadrés des 6 derniers matchs, connus avant le match
from collections import defaultdict,deque
H=defaultdict(lambda:deque(maxlen=6));f=np.full(len(a),np.nan);hs,as_=num('HST'),num('AST');rep=np.full(len(a),np.nan);der={};dt=a.date.values.astype('datetime64[D]')
for i,(h,w) in enumerate(zip(a.HomeTeam,a.AwayTeam)):
    if len(H[h])==6 and len(H[w])==6: f[i]=np.mean(H[h])-np.mean(H[w])
    if h in der and w in der: rep[i]=min(10,(dt[i]-der[h]).astype(int))-min(10,(dt[i]-der[w]).astype(int))
    der[h]=der[w]=dt[i]
    if hs[i]==hs[i] and as_[i]==as_[i]: H[h].append(hs[i]-as_[i]);H[w].append(as_[i]-hs[i])
i=np.where(ok&(np.isfinite(X[:,:,0]).sum(1)>=3))[0];p=dv(PS[i]);pc=dv(PC[i]);x=X[i];o=np.nanmax(x,1);med=np.nanmedian(x,1);nb=np.isfinite(x[:,:,0]).sum(1);R=np.stack([(a.FTR.values[i]==c) for c in'HDA'],1)*1.;j=p.argmax(1);r=np.arange(len(i));S=a.saison.values[i].astype(float)
pf,of,yf,cf=p[r,j],o[r,j],R[r,j]*o[r,j]-1,pc[r,j];ev=pf*of-1;sg=np.where(j==0,1,-1);F=f[i]*sg;Rp=rep[i]*sg;n2=(x[r,:,j]*pf[:,None]-1>.01).sum(1);mv=cf/pf-1;disp=np.nanstd(1/x[r,:,j],axis=1)
v=(ev>.01)&(ev<.15)&(of>1.2)&(of<2.5);print('\nFOOTBALL, à profil égal (favori, écart > 1 %), ce que chaque information ajoute');ligne('profil seul',yf[v],S[v])
for t,c in(('un seul bookmaker en retard',n2==1),('2 bookmakers ou plus en retard',n2>=2),('bookmakers d’accord (faible écart)',disp<np.median(disp[v])),('bookmakers en désaccord',disp>=np.median(disp[v])),('meilleure forme (tirs cadrés)',F>1),('forme égale',abs(F)<=1),('moins bonne forme',F<-1),('plus de repos',Rp>0),('moins de repos',Rp<0),('domicile',j==0),('extérieur',j==2),('cote ensuite confirmée par Pinnacle',mv>.01),('cote stable',abs(mv)<=.01),('cote ensuite contredite',mv<-.01)): ligne(t,yf[v&c],S[v&c])
z=v;clv=(cf*of-1)[z];print('   valeur à la clôture du profil %.1f%%, positive %.0f%% du temps'%(100*clv.mean(),100*(clv>0).mean()))
print('   par bookmaker (favori, écart>1%)')
for k,b in enumerate(BK):
    q=x[r,k,j];e=pf*q-1;g=(e>.01)&(e<.15)&(q>1.2)&(q<2.5);ligne(b+' (%.0f%% des matchs)'%(100*g.sum()/max(1,np.isfinite(q).sum())),(R[r,j]*q-1)[g],S[g])
