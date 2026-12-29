from base import *
t=tennis();N=lambda c:pd.to_numeric(t[c],errors='coerce').values.astype(float) if c in t else np.full(len(t),nan)
PW,PL=N('PSW'),N('PSL');m=1/PW+1/PL;ok=(PW>1)&(PL>1)&(m>1)&(m<1.08);BK=['B365','CB','EX','LB','UB','SJ','IW','SB','GB'];X=np.stack([np.c_[N(b+'W'),N(b+'L')] for b in BK],1);mm=(1/X).sum(2);X[~((mm>.99)&(mm<1.2))]=nan;O=np.nanmax(X,1);P=np.full((len(t),2),nan);P[ok]=dv(np.c_[PW,PL][ok]);med=np.nanmedian(1/X/(1/X).sum(2)[:,:,None],1);dis=np.nanstd(1/X,1);nb=np.isfinite(X[:,:,0]).sum(1)
E=defaultdict(Eq);elo=defaultdict(lambda:1500.);es=defaultdict(lambda:1500.);face=defaultdict(int);code=lambda c:{v:i for i,v in enumerate(sorted(t[c].astype(str).unique()))};cs,cc,cr,ce=[code(c) for c in('Surface','Court','Round','Series')];rw,rl,pw,pl=N('WRank'),N('LRank'),N('WPts'),N('LPts');gw=np.nansum([N(f'W{k}') for k in range(1,6)],0);gl=np.nansum([N(f'L{k}') for k in range(1,6)],0);bo=N('Best of');R=[]
for i,(w,l,su,co,ro,se,d,s) in enumerate(zip(t.Winner,t.Loser,t.Surface.astype(str),t.Court.astype(str),t.Round.astype(str),t.Series.astype(str),t.date,t.season)):
    A,B=E[w],E[l];pe=1/(1+10**((elo[l]-elo[w])/400));ps=1/(1+10**((es[l,su]-es[w,su])/400))
    if ok[i] and nb[i]>=2:
        for k,(a,b,ra,rb,qa,qb,e1,e2,x,y) in enumerate(((A,B,rw[i],rl[i],pw[i],pl[i],pe,ps,w,l),(B,A,rl[i],rw[i],pl[i],pw[i],1-pe,1-ps,l,w))):
            p=P[i,k];q=commun(a,b,d,0);q.pop('lieu')
            R.append(dict(S=float(s),O=O[i,k],Y=(O[i,k]-1 if k==0 else -1.),cote=O[i,k],ecart=p*O[i,k]-1,proba=p,favori=int(p>.5),moyenne=med[i,k]-p,retard=int((X[i,:,k]*p>1.01).sum()),desaccord=dis[i,k],bookmakers=nb[i],marge=m[i]-1,elo=e1-p,elo_surface=e2-p,surface_plus=e2-e1,classement=ra,classement_adv=rb,rapport_class=np.log(rb/ra) if ra>0 and rb>0 else nan,points=np.log(qa/qb) if qa>0 and qb>0 else nan,face=face[x,y]-face[y,x],sur_surface=moy(a.x[su])-moy(b.x[su]),jeux=moy(a.x['j'])-moy(b.x['j']),surface=cs[su],court=cc[co],tour=cr[ro],serie_tournoi=ce[se],sets=bo[i],mois=d.month,**q))
    A.maj(d,1.,gw[i],gl[i],0,**{su:1.,'j':gw[i]+gl[i]});B.maj(d,0.,gl[i],gw[i],0,**{su:0.,'j':gw[i]+gl[i]});z=24*(1-pe);elo[w]+=z;elo[l]-=z;z=24*(1-ps);es[w,su]+=z;es[l,su]-=z;face[w,l]+=1
sauver('Tennis',R,['favori','surface','court','tour','serie_tournoi','mois','sets'])
