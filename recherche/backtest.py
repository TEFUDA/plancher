"""Test sur l'historique. M1 = prédire mieux que le marché. M2 = repérer une cote décalée par rapport à Pinnacle."""
import json,io,math,numpy as np,pandas as pd
from sklearn.linear_model import LogisticRegression
S='/home/claude/flancast90/sportsbookreview-scraper/data/';T='/home/claude/maxfar/tennis-data/';C='/home/claude/minmaxxxer/champions-league-odds/data/'
lg=lambda p:np.log(np.clip(p,1e-6,1-1e-6)/(1-np.clip(p,1e-6,1-1e-6)))
def devig(o):
    """Marge retirée par la méthode puissance."""
    q=[1/x for x in o]
    lo,hi=.3,4
    for _ in range(50):
        k=(lo+hi)/2
        if sum(x**k for x in q)>1: lo=k
        else: hi=k
    return [x**k for x in q]
dec=lambda a:np.where(a>0,1+a/100,1+100/np.maximum(-a,1))
def ll(p,y): p=np.clip(p,1e-6,1-1e-6);return -(y*np.log(p)+(1-y)*np.log(1-p))
def stat(b):
    b=pd.DataFrame(b)
    if not len(b): return dict(n=0)
    r=np.where(b.win==1,b.o-1,-1.);z=r.sum()/math.sqrt((b.o-1).sum())
    d=dict(n=len(b),roi=round(100*r.mean(),2),se=round(100*r.std()/math.sqrt(len(b)),2),cote=round(b.o.mean(),2),ev=round(100*b.ev.mean(),2),z=round(z,2))
    if 'clv' in b and b.clv.notna().any(): d['clv']=round(100*b.clv.mean(),2)
    return d
# ---------- chargement
def us(s):
    d=pd.DataFrame(json.load(open(S+s+'_archive_10Y.json')))
    for c in d.columns:
        if c not in('home_team','away_team'): d[c]=pd.to_numeric(d[c],errors='coerce')
    if s=='mlb':  # fichier source décalé d'une ligne : 'home_*' = visiteur du match, le receveur est en 'away_*' de la ligne suivante
        V=d[[c for c in d if c.startswith('home_')]].rename(columns=lambda c:'away_'+c[5:])
        H=d.groupby('season')[[c for c in d if c.startswith('away_')]].shift(-1).rename(columns=lambda c:'home_'+c[5:])
        d=pd.concat([d[['season','date']],H,V],axis=1)
    d['date']=pd.to_datetime(d.date.astype('Int64').astype(str),format='%Y%m%d',errors='coerce')
    d=d.dropna(subset=['date','home_final','away_final']);d=d[d.home_final!=d.away_final]
    d['y']=(d.home_final>d.away_final).astype(int)
    d=d.rename(columns=dict(home_team='h',away_team='a'))
    for w in('open','close'):
        if f'home_{w}_ml' in d:
            a,b=d[f'home_{w}_ml'],d[f'away_{w}_ml'];ok=(a.abs()>=100)&(b.abs()>=100)
            oh,oa=np.where(ok,dec(a),np.nan),np.where(ok,dec(b),np.nan);m=1/oh+1/oa
            ok2=(m>1.0)&(m<1.10);d[w+'_h']=np.where(ok2,oh,np.nan);d[w+'_a']=np.where(ok2,oa,np.nan)
    return d.drop_duplicates(['date','h','a','home_final','away_final']).sort_values('date',kind='stable').reset_index(drop=True)
def tennis():
    L=[]
    for y in range(2001,2015):
        t=open(f'{T}{y}.csv','rb').read().decode('latin1').replace('\r\n','\n').replace('\r','\n')
        d=pd.read_csv(io.StringIO(t),low_memory=False);d['season']=y;L.append(d)
    d=pd.concat(L,ignore_index=True);d['date']=pd.to_datetime(d.Date,dayfirst=True,errors='coerce')
    d=d[d.Comment.astype(str).str.strip().eq('Completed')&d.date.notna()]
    for c in d.columns:
        if c[-1] in'WL' and c not in('W','L') and c[:2] in('B3','CB','EX','LB','PS','SJ','UB','GB','IW','SB'): d[c]=pd.to_numeric(d[c],errors='coerce')
    return d.sort_values('date',kind='stable').reset_index(drop=True)
# ---------- M1
def elo(d,K,hfa,reg):
    R={};out=np.zeros(len(d));se=None
    for i,(h,a,y,s) in enumerate(zip(d.h,d.a,d.y,d.season)):
        if s!=se:
            se=s
            for k in R:R[k]*=reg
        x=(R.get(h,0)-R.get(a,0)+hfa)/400*math.log(10);out[i]=x;p=1/(1+math.exp(-x))
        R[h]=R.get(h,0)+K*(y-p);R[a]=R.get(a,0)-K*(y-p)
    return out
def m1(d,w,start,thr=.03):
    d=d[d[w+'_h'].notna()].copy();f=np.array([devig(o)[0] for o in zip(d[w+'_h'],d[w+'_a'])]);d['m']=f
    P=np.full(len(d),np.nan);X=np.c_[lg(f),d.e];y=d.y.values;s=d.season.values
    E=np.full(len(d),np.nan)
    for q in sorted(set(s)):
        if q<start: continue
        tr,te=s<q,s==q
        P[te]=LogisticRegression(C=1e3).fit(X[tr],y[tr]).predict_proba(X[te])[:,1]
        E[te]=LogisticRegression(C=1e3).fit(X[tr][:,1:],y[tr]).predict_proba(X[te][:,1:])[:,1]
    k=~np.isnan(P);b=[]
    dd=d[k];cl=None
    for i,(p,oh,oa,yy,dt) in enumerate(zip(P[k],dd[w+'_h'],dd[w+'_a'],dd.y,dd.date)):
        for pp,o,win,cs in((p,oh,yy,'close_h'),(1-p,oa,1-yy,'close_a')):
            if pp*o-1>thr:
                r=dd.iloc[i];clv=np.nan
                if w=='open' and not np.isnan(r['close_h']):
                    fc=devig((r['close_h'],r['close_a']));clv=o*fc[0 if cs=='close_h' else 1]-1
                b.append(dict(date=dt,o=o,p=pp,win=win,ev=pp*o-1,clv=clv))
    return dict(matchs=int(k.sum()),ll_marche=round(ll(f[k],y[k]).mean(),5),ll_elo=round(ll(E[k],y[k]).mean(),5),ll_modele=round(ll(P[k],y[k]).mean(),5)),b
# ---------- M2
def m2_tennis(d):
    b=[]
    for r in d.to_dict('records'):
        w,l=r.get('PSW'),r.get('PSL')
        if not(w and l and w>1 and l>1 and 1<1/w+1/l<1.08): continue
        f=devig((w,l))
        for side,(p,win) in enumerate(((f[0],1),(f[1],0))):
            q=[(r.get(k+'WL'[side]),k) for k in('B365','CB','EX','LB','UB','SJ')
               if r.get(k+'W') and r.get(k+'L') and r[k+'W']>1 and r[k+'L']>1 and .99<1/r[k+'W']+1/r[k+'L']<1.2]
            if q:
                o,k=max(q);b.append(dict(date=r['date'],o=o,p=p,win=win,ev=p*o-1,book=k,sport='Tennis',clv=np.nan,season=r['season']))
    return b
def m2_foot(ex=()):
    b=[];n=0
    for f in('UCL_2024_25','UEL_2024_25','UCL_2025_26','UEL_2025_26'):
        for r in pd.read_csv(C+f+'.csv').to_dict('records'):
            ps=[r['PSH'],r['PSD'],r['PSA']]
            if not all(x>1 for x in ps) or not 1<sum(1/x for x in ps)<1.1: continue
            n+=1;fr=devig(ps);pc=[r['PSCH'],r['PSCD'],r['PSCA']];fc=devig(pc) if all(x>1 for x in pc) else [np.nan]*3
            for i,x in enumerate('HDA'):
                q=[]
                for k in('B365','BW','BF','WH','BMGM','BV','CL','LB','IW'):
                    t=[r.get(k+c,np.nan) for c in'HDA']
                    if all(z>1 for z in t) and .99<sum(1/z for z in t)<1.2:q.append((t[i],k))
                if q:
                    o,k=max(q);b.append(dict(date=pd.to_datetime(r['Date'],dayfirst=True),o=o,p=fr[i],win=int(r['FTR']==x),ev=fr[i]*o-1,book=k,sport='Football',clv=fc[i]*o-1))
    return b,n
def compte(b,B0=50.,floor=35.):
    """Compte paper chronologique, règlement en fin de journée, même règle de mise que le moteur."""
    B=B0;pts=[];n=0;mises=0
    for dt,g in pd.DataFrame(b).sort_values('date',kind='stable').groupby('date',sort=True):
        op=0;pl=0
        for r in g.sort_values('ev',ascending=False).itertuples():
            k=(r.p*r.o-1)/(r.o-1);s=min(.25*k*B,.02*B,.1*(B-floor-op));s=math.floor(s*10+1e-9)/10
            if s<.1: continue
            op+=s;pl+=s*(r.o-1) if r.win else -s;n+=1;mises+=s
        if op: B+=pl;pts.append((str(dt.date()),round(B,2)))
    v=np.array([B0]+[p[1] for p in pts]);dd=(1-v/np.maximum.accumulate(v)).max() if len(v)>1 else 0
    return dict(fin=round(B,2),n=n,mises=round(mises,2),creux=round(100*dd,1),mini=round(float(v.min()),2),pts=pts)
if __name__=='__main__':
    R={'m1':{},'m2':{}};allb=[]
    for s,K,h,reg in(('nba',20,80,.75),('nfl',28,50,.66),('nhl',8,30,.75),('mlb',4,24,.7)):
        d=us(s);d['e']=elo(d,K,h,reg)
        for w in('open','close'):
            if w+'_h' in d:
                a,b=m1(d,w,2014);a['paris']=stat(b);R['m1'][f'{s}_{w}']=a;print(s,w,a)
    t=tennis()
    # tennis M1 : ordre des joueurs tiré par ordre alphabétique (sans rapport avec le vainqueur)
    k=t[(t.B365W>1)&(t.B365L>1)].copy();sw=(k.Winner.astype(str)<k.Loser.astype(str)).values
    al=t.copy();s2=(al.Winner.astype(str)<al.Loser.astype(str)).values
    al['h']=np.where(s2,al.Winner,al.Loser);al['a']=np.where(s2,al.Loser,al.Winner);al['y']=s2.astype(int)
    al['close_h']=np.where(s2,al.B365W,al.B365L);al['close_a']=np.where(s2,al.B365L,al.B365W)
    m=1/al.close_h+1/al.close_a;bad=~((m>1)&(m<1.15));al.loc[bad,['close_h','close_a']]=np.nan
    al['e']=elo(al,32,0,.95);a,b=m1(al,'close',2006);a['paris']=stat(b);R['m1']['tennis_close']=a;print('tennis',a)
    tb=m2_tennis(t);fb,nf=m2_foot()
    for nom,b,cut in(('Tennis 2004-2009',[x for x in tb if x['season']<2010],0),('Tennis 2010-2014',[x for x in tb if x['season']>=2010],0),('Football Europe 2024-2026',fb,0)):
        R['m2'][nom]={}
        for lo,hi in((-1,0),(0,.02),(.02,.05),(.05,.10),(.10,9)):
            z=stat([x for x in b if lo<x['ev']<=hi]);R['m2'][nom][f'{lo}:{hi}']=z;print(nom,lo,hi,z)
        sel=[x for x in b if .02<x['ev']<=.10];c=compte(sel);R['m2'][nom]['compte']=c;R['m2'][nom]['regle']=stat(sel);print('  compte',{q:v for q,v in c.items() if q!='pts'},stat(sel))
    R['n']=dict(tennis=len(t),football=nf,**{s:len(us(s)) for s in('nba','nfl','nhl','mlb')})
    print(R['n'],sum(R['n'].values()));json.dump(R,open('resultats.json','w'))
