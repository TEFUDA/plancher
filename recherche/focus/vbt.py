import pandas as pd,numpy as np,sys,warnings;warnings.filterwarnings('ignore');sys.path.insert(0,'/home/claude/btb');from prep_f import power
x=pd.read_parquet('/home/claude/chasse/donnees/prets/tennis_ouv_clot_2021-26.parquet');x['d']=pd.to_datetime(x.date);x['an']=x.d.dt.year
print('fin des données',x.d.max());print(x.groupby('an').agg(n=('match_id','size'),ouv=('cote1_ouverture','count'),clo=('cote1_cloture','count')).T.to_string())
x=x[x.cote1_ouverture.gt(1)&x.cote2_ouverture.gt(1)&x.cote1_cloture.gt(1)&x.cote2_cloture.gt(1)&x.gagne1.notna()].reset_index(drop=True)
def dv(a,b):
    O=np.c_[a,b,np.full(len(a),1e9)];s=1/a+1/b;k=(s>1)&(s<1.15);R=np.full((len(a),2),np.nan);R[k]=power(O[k])[:,:2];return R
O=x[['cote1_ouverture','cote2_ouverture']].values;C=x[['cote1_cloture','cote2_cloture']].values;po,pc=dv(*O.T),dv(*C.T);ok=np.isfinite(po[:,0])&np.isfinite(pc[:,0]);x,O,C,po,pc=x[ok].reset_index(drop=True),O[ok],C[ok],po[ok],pc[ok];g=x.gagne1.values==1;G=np.c_[g,~g];x.to_pickle('vbt.pkl')
ll=lambda P:-np.log(np.clip(np.where(g,P[:,0],P[:,1]),1e-9,1)).mean();print(len(x),'matchs avec ouverture et clôture')
cats=['Tous']+x.categorie.value_counts().index.tolist()
for c in cats:
    for an in(None,2021,2022,2023,2024,2025,2026) if c in('Tous','Challenger','ITF','Main tour') else(None,):
        k=np.ones(len(x),bool) if c=='Tous' else (x.categorie==c).values
        if an:k=k&(x.an==an).values
        if k.sum()<300:continue
        Lo=lambda P:-np.log(np.clip(np.where(g[k],P[k,0],P[k,1]),1e-9,1)).mean();mv=pc[k]-po[k];y=np.where(G[k],O[k]-1,-1.);s=mv>.03;hi=(O[k]>=1.2)&(O[k]<=2.5)
        print(f'{c:14} {an or "tout"} {k.sum():6} marge ouv {100*((1/O[k]).sum(1).mean()-1):4.1f} clô {100*((1/C[k]).sum(1).mean()-1):4.1f} | erreur ouv {Lo(po):.4f} clô {Lo(pc):.4f} | bouge de > 3 pts : {100*s.any(1).mean():3.0f} % des matchs | ouverture sur ceux qui baissent {100*y[s&hi].mean():+.1f} % | clôture favori < 1,5 : {100*np.where(G[k],C[k]-1,-1.)[(C[k]<1.5)].mean():+.1f} %')
