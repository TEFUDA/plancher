# Marche en avant : 10 championnats, 3 types de paris, cotes réelles de clôture d'un seul bookmaker
import pandas as pd,numpy as np,lightgbm as lgb,sys,warnings;warnings.filterwarnings('ignore')
from collections import defaultdict,deque
dec=lambda a:np.where(a>0,1+a/100,1+100/np.abs(a))
def charge(lg):
    x=pd.read_csv(f'/home/claude/src/BobbyPalms_boardroom-bets/history/{lg}.csv',low_memory=False);x=x[x.home_score.notna()&x.away_score.notna()].copy();x['t']=pd.to_datetime(x.start,utc=True,errors='coerce').fillna(pd.to_datetime(x.gameday,utc=True));x=x.sort_values('t').reset_index(drop=True)
    for c in('home_moneyline','away_moneyline','draw_moneyline','spread_line','home_spread_odds','away_spread_odds','total_line','over_odds','under_odds'):x[c]=pd.to_numeric(x[c],errors='coerce')
    return x
def traits(x):
    E=defaultdict(lambda:0.);H=defaultdict(lambda:deque(maxlen=15));U=defaultdict(lambda:deque(maxlen=15));T=defaultdict(lambda:deque(maxlen=15));V={};N=defaultdict(int);S={};R=[];K=.05;adv=0.;moy=None
    for i,r in enumerate(x.itertuples()):
        h,a=r.home_id,r.away_id;m=r.home_score-r.away_score;tt=r.home_score+r.away_score
        for q in(h,a):
            if S.get(q)!=r.season:S[q]=r.season;E[q]*=.6;H[q].clear();U[q].clear();T[q].clear();N[q]=0
        f=dict(elo=E[h]-E[a]+(0 if r.neutral==1 else adv),nh=N[h],na=N[a],neutre=float(r.neutral==1),conf=float(r.conf_game) if str(r.conf_game) in('0','1','0.0','1.0','True','False') else np.nan)
        for p,q in(('h',h),('a',a)):
            f[p+'rep']=min(15,(r.t-V[q]).total_seconds()/86400) if q in V else 15;f[p+'cv5']=np.mean(list(H[q])[-5:]) if H[q] else 0;f[p+'cv15']=np.mean(H[q]) if H[q] else 0;f[p+'ou5']=np.mean(list(U[q])[-5:]) if U[q] else 0;f[p+'ou15']=np.mean(U[q]) if U[q] else 0;f[p+'tot']=np.mean(T[q]) if T[q] else np.nan
        f['mois']=r.t.month;R.append(f);d=m-f['elo'];E[h]+=K*2*d;E[a]-=K*2*d
        if r.neutral!=1:adv+=.003*d
        for q in(h,a):V[q]=r.t;N[q]+=1;T[q].append(tt)
        if r.spread_line==r.spread_line:H[h].append(m-r._sp);H[a].append(r._sp-m)
        if r.total_line==r.total_line:
            for q in(h,a):U[q].append(tt-r.total_line)
    return pd.DataFrame(R)
def res(nom,y,k,s,sortie):
    n=k.sum()
    if n<40:sortie.append(f'    {nom:34} {n} paris : trop peu');return
    z=y[k];sortie.append(f'    {nom:34} {n:6} paris {100*z.mean():+6.1f} % ± {196*z.std()/n**.5:4.1f} | '+' '.join(f'{int(q)%100}:{100*y[k&(s==q)].mean():+.0f}' for q in np.unique(s[k])))
def un(lg):
    x=charge(lg);out=[f'\n===== {lg.upper()} : {len(x)} matchs']
    # signe du handicap : on le vérifie sur les données
    m=(x.home_score-x.away_score);c=x.spread_line.corr(m);x['_sp0']=x.spread_line*(1 if c>0 else -1);x=x.rename(columns={'_sp0':'sp'});X2=x.copy();X2['_sp']=0
    # namedtuple n'accepte pas les noms en _ : on passe par une colonne simple
    global traits
    import inspect;src=inspect.getsource(traits) if hasattr(traits,'__code__') and not hasattr(un,'t') else None
    if src:ns=dict(globals());exec(src.replace('r._sp','r.sp'),ns);un.t=ns['traits']
    F=un.t(x);tot=x.home_score+x.away_score;s=x.season.values
    hm,am,dm=(dec(x[c].values) for c in('home_moneyline','away_moneyline','draw_moneyline'));nul=x.draw_moneyline.notna().values
    marge=1/hm+1/am+np.where(nul,1/dm,0);ph=1/hm/marge;pa=1/am/marge;ok=np.isfinite(marge)&(marge>1)&(marge<1.15)
    g=(m>0).values
    out.append(f'  cotes utilisables {ok.sum()} ; marge moyenne {100*(marge[ok].mean()-1):.1f} % ; favori attendu {100*np.maximum(ph,pa)[ok].mean():.1f} % réel {100*np.where(ph>pa,m>0,m<0)[ok].mean():.1f} %')
    so,sa=dec(x.home_spread_odds.values),dec(x.away_spread_odds.values);oo,ou=dec(x.over_odds.values),dec(x.under_odds.values);bon=lambda a,b:np.isfinite(a)&np.isfinite(b)&(1/a+1/b>1)&(1/a+1/b<1.13)
    M=(m-x.sp).values;TT=(tot-x.total_line).values;gain=lambda v,o:np.where(v>0,o-1,np.where(v==0,0,-1.))
    A=dict(ML=(ok,np.where(m>0,hm-1,-1.),np.where(m<0,am-1,-1.),g-ph),HAND=(bon(so,sa)&np.isfinite(M),gain(M,so),gain(-M,sa),(M>0)-1/so/(1/so+1/sa)),TOTAL=(bon(oo,ou)&np.isfinite(TT),gain(TT,oo),gain(-TT,ou),(TT>0)-1/oo/(1/oo+1/ou)))
    F['sp']=x.sp;F['tl']=x.total_line;F['ph']=ph;F['ecartelo']=F.elo-x.sp;F['deltot']=(F.htot+F.atot)/2-x.total_line
    ans=np.unique(s);deb=ans[3]
    for mk,(k,y1,y2,r) in A.items():
        k=k&(F.nh>=3).values&(F.na>=3).values;pr=np.full(len(x),np.nan)
        for q in ans[ans>=deb]:
            a=k&(s<q);b=k&(s==q)
            if a.sum()<600 or not b.sum():continue
            pr[b]=np.mean([lgb.train(dict(objective='l2',learning_rate=.02,num_leaves=8,min_data_in_leaf=max(60,a.sum()//60),feature_fraction=.5,bagging_fraction=.7,bagging_freq=1,lambda_l2=50,verbosity=-1,num_threads=1,seed=z),lgb.Dataset(F[a],r[a]),150).predict(F[b]) for z in range(2)],0)
        v=np.isfinite(pr);out.append(f'  {mk} : {v.sum()} matchs jugés, lien prévision/réalité {np.corrcoef(pr[v],r[v])[0,1]:+.3f} (hasard ± {1.96/max(1,v.sum())**.5:.3f}) ; tout jouer {100*np.r_[y1[v],y2[v]].mean():+.1f} %')
        y=np.where(pr>0,y1,y2)
        for nom,qq in(('20 % des avis les plus forts',.8),('5 % des avis les plus forts',.95)):
            if v.sum()>400:res(nom,y,v&(np.abs(pr)>=np.nanquantile(np.abs(pr),qq)),s,out)
        # règles simples, sans apprentissage
        S_={'domicile':(y1,k),'extérieur':(y2,k)} if mk!='TOTAL' else {'plus':(y1,k),'moins':(y2,k)}
        for n,(yy,kk) in S_.items():res(n,yy,kk,s,out)
        if mk=='ML':res('gros favori (cote < 1,30)',np.where(ph>pa,y1,y2),k&(np.minimum(hm,am)<1.3),s,out);res('gros outsider (cote > 4)',np.where(ph>pa,y2,y1),k&(np.maximum(hm,am)>4),s,out)
        if mk=='HAND':res('contre série de 5 matchs couverts',np.where(F.hcv5>F.acv5,y2,y1),k&(abs(F.hcv5-F.acv5)>abs(F.hcv5-F.acv5).quantile(.9)).values,s,out);res('mieux reposé (≥ 2 j d’écart)',np.where(F.hrep>F.arep,y1,y2),k&(abs(F.hrep-F.arep)>=2).values,s,out);res('Elo contre la ligne (10 % extrêmes)',np.where(F.ecartelo>0,y1,y2),k&(abs(F.ecartelo)>abs(F.ecartelo).quantile(.9)).values,s,out)
        if mk=='TOTAL':res('contre série de plus/moins',np.where(F.hou5+F.aou5>0,y2,y1),k&(abs(F.hou5+F.aou5)>abs(F.hou5+F.aou5).quantile(.9)).values,s,out)
    print('\n'.join(out),flush=True)
for lg in sys.argv[1:]:
    try:un(lg)
    except Exception as e:
        import traceback;traceback.print_exc()
