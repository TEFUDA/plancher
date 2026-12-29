from base import *
def faire(s,nom,K,av):
    d=us(s);E=defaultdict(Eq);elo=defaultdict(lambda:1500.);R=[];se=None;face={};g=lambda c:d[c].values.astype(float) if c in d else np.full(len(d),nan);HF,AF,OH,OA,CH,CA=g('home_final'),g('away_final'),g('open_h'),g('open_a'),g('close_h'),g('close_a');HSO,HSC,TO,TC=g('home_open_spread'),g('home_close_spread'),g('open_over_under'),g('close_over_under');to=g('close_over_under_odds');q1=('home_1stQtr','away_1stQtr') if s in('nba','nfl') else ('home_1stPeriod','away_1stPeriod') if s=='nhl' else ('home_1stInn','away_1stInn');q1=[g(c) for c in q1];ok=np.isfinite(CH);p=np.full((len(d),2),nan);p[ok]=dv(np.c_[CH,CA][ok]);po=np.full((len(d),2),nan);k2=np.isfinite(OH);po[k2]=dv(np.c_[OH,OA][k2]) if k2.any() else po[k2]
    for i,(h,w,sa,dt) in enumerate(zip(d.h,d.a,d.season,d.date)):
        if sa!=se:
            se=sa;E=defaultdict(Eq)
            for k in elo:elo[k]=1500+.7*(elo[k]-1500)
        A,B=E[h],E[w];pe=1/(1+10**((elo[w]-elo[h]-av)/400));y=HF[i]>AF[i];tot=HF[i]+AF[i];mt=(moy(A.pour)+moy(A.contre)+moy(B.pour)+moy(B.contre))/2
        if ok[i]:
            for k in(0,1):
                a,b=(A,B) if k==0 else (B,A);sg=1-2*k;c=commun(a,b,dt,k);co=dict(cote=(CH,CA)[k][i],proba=p[i,k],lieu_=k,mouv_cote=p[i,k]-po[i,k],ligne=sg*HSC[i] if s in('nba','nfl') else nan,mouv_ligne=sg*(HSC[i]-HSO[i]) if s in('nba','nfl') else nan,total=TC[i],mouv_total=TC[i]-TO[i],elo=(pe if k==0 else 1-pe)-p[i,k],elo_dif=sg*(elo[h]-elo[w]),depart=moy(a.x['q'])-moy(b.x['q']),contre_ligne=moy(a.x['ats']),contre_ligne_adv=moy(b.x['ats']),attaque=moy(a.pour)-moy(b.contre),face=sg*face.get((h,w),nan),mois=dt.month,jour=dt.weekday(),rythme=mt-TC[i],plus=moy(A.x['ou'])+moy(B.x['ou'])-1,**c)
                O=(CH,CA)[k][i];R.append(dict(S=float(sa),O=O,Y=(y if k==0 else not y)*O-1,type=0,**co))
                if s in('nba','nfl') and HSC[i]==HSC[i] and abs(HSC[i])<40:
                    z=sg*(HF[i]-AF[i])+sg*HSC[i];R.append(dict(S=float(sa),O=1.909,Y=.909 if z>0 else 0. if z==0 else -1.,type=1,**co))
                lim={'nba':(150,260),'nfl':(28,70),'nhl':(4,9)}.get(s)
                if lim and lim[0]<TC[i]<lim[1]:
                    od=1.909
                    if s=='nhl':
                        if not abs(to[i])>=100: continue
                        q=1+(to[i]/100 if to[i]>0 else -100/to[i]);od=q if k==1 else 1/max(.05,1.045-1/q)      # la source range la cote du « moins » dans le champ du « plus » (vérifié sur 13 664 matchs)
                    z=(tot-TC[i])*sg;cc=dict(co);cc['lieu_']=2+k;R.append(dict(S=float(sa),O=od,Y=od-1 if z>0 else 0. if z==0 else -1.,type=2+k,**cc))
        ou=nan if TC[i]!=TC[i] else float(tot>TC[i]);at=HF[i]-AF[i]+HSC[i] if s in('nba','nfl') else (y-p[i,0] if ok[i] else nan)
        A.maj(dt,float(y),HF[i],AF[i],0,q=q1[0][i]-q1[1][i],ats=at,ou=ou);B.maj(dt,float(not y),AF[i],HF[i],1,q=q1[1][i]-q1[0][i],ats=-at,ou=ou);z=K*(y-pe);elo[h]+=z;elo[w]-=z;face[h,w]=HF[i]-AF[i];face[w,h]=AF[i]-HF[i]
    sauver(nom,R,['type','lieu_','mois','jour'])
import sys
if len(sys.argv)>1: faire('nhl','Ice Hockey',8,30);sys.exit()
faire('nba','Basketball',20,70);faire('nfl','American Football',25,50);faire('nhl','Ice Hockey',8,30);faire('mlb','Baseball',4,24)
