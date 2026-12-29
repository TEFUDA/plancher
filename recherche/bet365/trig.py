import numpy as np,pandas as pd
z=np.load('ev.npz');M,B,AV,O,P=[z[k] for k in('m','b','av','O','P')];m=pd.read_pickle('m.pkl');cut=np.flatnonzero(np.diff(np.r_[-1,M]));fin=np.r_[cut[1:],len(M)];SE=(0,.01,.02,.03,.04,.06);R=[]
for a,f in zip(cut,fin):
    b,av,o,p=B[a:f],AV[a:f],O[a:f],P[a:f];n=f-a;mid=M[a];idx=np.full((4,n),-1)
    for k in range(4):
        j=np.where(b==k,np.arange(n),-1);idx[k]=np.maximum.accumulate(j)
    if (idx[:,-1]<0)[0] or (idx[1:,-1]>=0).sum()<2:continue
    J=idx[0];pf=np.stack([np.where((idx[k]>=0)[:,None],p[idx[k]],np.nan) for k in(1,2,3)]);clo=np.nanmean(np.stack([p[idx[k,-1]] if idx[k,-1]>=0 else np.full(3,np.nan) for k in(1,2,3)]),0)
    with np.errstate(all='ignore'):
        nb=np.isfinite(pf[:,:,0]).sum(0);moy=np.nansum(pf,0)/np.maximum(nb,1)[:,None];mi=np.nanmin(np.where(np.isfinite(pf),pf,9),0)
    c=np.where((J>=0)[:,None],o[J],np.nan);derniers=np.r_[av[1:]!=av[:-1],True]     # état complet de la minute
    base=(J>=0)&(nb>=2)&(av<=72*60)&(av>=2)&derniers
    for s in(0,1,2):
        e=c[:,s]*moy[:,s]-1;emi=c[:,s]*mi[:,s]-1
        for t in SE:
            w=np.flatnonzero(base&(e>t)&(emi>0 if t else emi>-1)&(e<.3)&(c[:,s]>=1.2)&(c[:,s]<=4))
            if not len(w):continue
            q=w[0];t0=av[q];ap=np.flatnonzero((np.arange(n)>q)&(c[:,s]<c[q,s]*.995));dur=t0-av[ap[0]] if len(ap) else t0
            def c_a(d):
                u=np.flatnonzero(av>=t0-d);return c[u[-1],s]
            R.append((mid,s,t,t0,c[q,s],moy[q,s],mi[q,s],dur,len(ap)>0,c_a(5),c_a(15),c_a(60),clo[s],nb[q],av[J[q]]-t0,o[J[-1],s]))
d=pd.DataFrame(R,columns='m s t av c p pmin dur corrige c5 c15 c60 pf nb age cfin'.split());d=d.join(m[['kickoff_utc','league_name','ft_home','ft_away']],on='m');d['an']=d.kickoff_utc.str[:4].astype(int);g=np.sign((d.ft_home-d.ft_away).astype(float));d['w']=np.where(d.s==0,g>0,np.where(d.s==1,g==0,g<0));d.to_pickle('trig.pkl');print(len(d),d.m.nunique())
