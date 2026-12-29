# La faille du bookmaker lent, partout : mêmes seuils que le foot, relevés toutes les 5 min, prix jouables au moment du relevé
import pandas as pd,numpy as np,glob,sys,warnings;warnings.filterwarnings('ignore');sys.path.insert(0,'/home/claude/btb');from prep_f import power
D='/home/claude/chasse/donnees/prets/';R=[]
res=pd.read_parquet(D+'resultats_us_2024-27.parquet');nn=lambda s:s.astype(str).str.lower().str.replace('é','e').str.replace('st.','st',regex=False).str.replace(r'[^a-z0-9]','',regex=True);res['k']=nn(res.dom)+'|'+nn(res.ext);res['t']=pd.to_datetime(res.debut_r,utc=True);RES={}
for r in res.dropna(subset=['sdom','sext']).itertuples():RES.setdefault(r.k,[]).append((r.t,r.sdom,r.sext))
def dv(O):
    s=O.reshape(-1,O.shape[-1]);k=np.isfinite(s).all(1);P=np.full(s.shape,np.nan);m=(1/s[k]).sum(1);g=np.flatnonzero(k)[(m>.98)&(m<1.25)];q=s[g]
    if q.shape[1]==2:q=np.c_[q,np.full(len(q),1e9)]
    if len(g):P[g]=power(q)[:,:O.shape[-1]]
    return P.reshape(O.shape)
for lg in sys.argv[1:]:
    x=pd.read_parquet(D+f'instantanes5min_{lg}_2025-26.parquet');x=x[x.avant].drop(columns=['maj_livre','sport','avant'])
    for c in('match_id','dom','ext','livre','marche','issue'):x[c]=x[c].astype(str)
    x['c']=np.where(x.prix_us>0,1+x.prix_us/100,1+100/x.prix_us.abs());x['t']=(pd.to_datetime(x.debut,utc=True)-pd.to_datetime(x.vu,utc=True)).dt.total_seconds()//300;x=x[(x.t>=1)&(x.t<864)];x['i']=np.where((x.issue==x.dom)|(x.issue=='Over'),0,np.where(x.issue=='Draw',2,1));x['li']=np.where(x.marche=='h2h',0.,np.where((x.marche=='spreads')&(x.i==1),-x.ligne,x.ligne));x=x.sort_values('vu');nm=0;trouve=0
    for (mid,mk),g in x.groupby(['match_id','marche'],sort=False):
        if mk not in('h2h','spreads','totals'):continue
        B=g.livre.unique()
        if len(B)<5:continue
        nm+=1;K=3 if (g.i==2).any() else 2;T0=int(g.t.max());n=T0;j=T0-g.t.values.astype(int);bi=pd.Series(range(len(B)),B)[g.livre].values
        C=np.full((n+1,len(B),K),np.nan);LI=np.full((n+1,len(B)),np.nan);C[j,bi,g.i.values]=g.c.values;LI[j,bi]=g.li.values
        # état : on garde la dernière paire complète
        ix=np.where(np.isfinite(C).all(2),np.arange(n+1)[:,None],-1);ix=np.maximum.accumulate(ix,0);ok=ix>=0;C=np.where(ok[:,:,None],C[ix,np.arange(len(B))],np.nan);LI=np.where(ok,LI[ix,np.arange(len(B))],np.nan);C=C[:n];LI=LI[:n]
        if n<3:continue
        F=dv(C);C[~np.isfinite(F)]=np.nan;deb=pd.Timestamp(g.debut.iloc[0]);key=nn(pd.Series([g.dom.iloc[0]]))[0]+'|'+nn(pd.Series([g.ext.iloc[0]]))[0];sc=next(((a,b) for t,a,b in RES.get(key,[]) if abs((t-deb).total_seconds())<43200),None);trouve+=sc is not None
        best=None
        for b in range(len(B)):
            o=[u for u in range(len(B)) if u!=b];G=np.where((LI[:,o]==LI[:,[b]])[:,:,None],F[:,o],np.nan);nb=np.isfinite(G[:,:,0]).sum(1);med=np.nanmedian(G,1);e=C[:,b]*med-1
            lim=(C[:,b]>=1.2)&(C[:,b]<=2.5)
            if mk=='h2h':lim&=med==np.nanmax(med,1,keepdims=True)
            SH=[u for u in o if B[u] in('circasports','betonlineag','lowvig')]
            if B[b] in('circasports','betonlineag','lowvig') or not SH:continue
            gs=np.where((LI[:,SH]==LI[:,[b]])[:,:,None],F[:,SH],np.nan);es=C[:,b]*np.nanmedian(gs,1)-1
            w=(es>.02)&(e>.0)&(e<.2)&lim&(nb>=4)[:,None]
            for q,i in zip(*np.nonzero(w)):
                if best is None or q<best[0] or q==best[0] and e[q,i]>best[3]:best=(q,b,i,e[q,i],nb[q])
                break
        if best is None:continue
        q,b,i,e,nb=best;c,li=C[q,b,i],LI[q,b];ap=np.flatnonzero((C[q:,b,i]<c*.99)|(LI[q:,b]!=li));dur=(ap[0] if len(ap) else n-q)*5;f=F[-1][LI[-1]==li] if mk!='h2h' else F[-1];pf=np.nanmedian(f[:,i]) if np.isfinite(f[:,i]).sum()>=3 else np.nan
        c5=C[min(q+1,n-1),b,i] if LI[min(q+1,n-1),b]==li else np.nan;y=np.nan
        if sc:
            a_,b_=sc
            if mk=='h2h':y=np.nan if K==3 else (c-1 if (a_>b_)==(i==0) else -1) if a_!=b_ else 0
            else:d=((a_+b_-li) if mk=='totals' else (a_+li-b_))*(1 if i==0 else -1);y=c-1 if d>0 else -1. if d<0 else 0.
        R.append((lg,mk,B[b],mid,(n-q)/12,c,e,nb,dur,pf,c5,y,deb))
    print(lg,nm,'match-marchés, résultat trouvé',trouve,flush=True)
d=pd.DataFrame(R,columns='lg mk livre m h c e nb dur pf c5 y deb'.split());d['clv']=d.c*d.pf-1;d.to_pickle('vif_'+sys.argv[1]+'.pkl')
