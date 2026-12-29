"""Rejoue l'historique avec les règles exactes du moteur."""
import warnings;warnings.filterwarnings('ignore')
import sys;sys.path[:0]=['/home/claude/plancher/recherche','/home/claude/plancher/app']
from foot2 import *;import moteur as M
cfg=json.load(open('/home/claude/plancher/app/config.json'));cfg['plancher'],cfg['depart']=35,50
one=lambda r:r.sort_values('ev',ascending=False).drop_duplicates('match')
def rejeu(b,sport):
    B=50.;s={'prior':M.a_priori(sport)};n=0;mis=0;c=[['',50.]]
    for dt,g in b.sort_values('date',kind='stable').groupby('date'):
        op=pl=0;L=[]
        for r in g.sort_values('ev',ascending=False).itertuples():
            m=M.mise(cfg,B,op,r.o,r.ev,s);L.append((r.ev,r.clv))
            if m:op+=m;pl+=m*(r.o-1) if r.win else -m;n+=1;mis+=m
        for e,cl in L:
            if cl==cl:M.apprendre(s,e,cl)
        if op:B=round(B+pl,2);c.append([str(dt.date()),B])
    v=np.array([x[1] for x in c]);return dict(fin=B,n=n,mises=round(mis,1),mini=float(v.min()),creux=round(100*float((1-v/np.maximum.accumulate(v)).max()),1),beta=round(M.beta(s),3),statut=M.statut(s),courbe=c)
A=pd.read_pickle('/tmp/A.pkl');A=A[A.date<'2025-07-23']   # Pinnacle n'est plus fiable après cette date
def df(b):
    d=pd.DataFrame(b);d['match']=d.date.astype(str)+'_'+(np.arange(len(d))//2).astype(str);return d
t=df(m2_tennis(tennis()));fb,_=m2_foot();fb=[x for x in fb if x['date']<pd.Timestamp('2025-07-23')];f=pd.DataFrame(fb);f['match']=[f"m{i//3}" for i in range(len(f))]
R=lambda r:one(r[(r.ev>cfg['ev_min'])&(r.ev<=cfg['ev_max'])&(r.o<=cfg['cote_max'])])
P={'Championnats 2012-2020 (réglage)':(A[A.saison<=2020],'Soccer'),'Championnats 2021-2024 (vérification)':(A[A.saison>=2021],'Soccer'),'Coupes d\'Europe 2024-2025':(f,'Soccer'),'Tennis 2004-2014':(t,'Tennis')}
old=json.load(open('/home/claude/plancher/app/docs/historique.json'))
out=dict(m1=old['m1'],n={**old['n'],'championnats':189897},rejeu={},tranches=[])
for k,(d,sp) in P.items():
    q=R(d);out['rejeu'][k]={**S(q),**rejeu(q,sp)};out['rejeu'][k]['paris']=len(q);print(k,{a:(round(v,2) if isinstance(v,float) else v) for a,v in out['rejeu'][k].items() if a!='courbe'})
b=A.sort_values('ev',ascending=False).drop_duplicates(['match','issue'])
for n,x in(('Cote moins bonne que la référence',b[b.ev<=0]),('Écart de 1 à 10 %, cote au-dessus de 5',b[(b.ev>.01)&(b.ev<=.1)&(b.o>5)]),('Écart de 1 à 10 %, cote jusqu\'à 3 : règle du moteur',R(A))):out['tranches'].append(dict(nom=n,**S(x)));print(out['tranches'][-1])
out['saisons']=[dict(saison=int(y),**S(q)) for y,q in R(A).groupby('saison')]
for z in out['saisons']:print(z['saison'],z['n'],round(z['clv'],2),round(z['roi'],1))
# labo sur le football récent : une observation par match et par issue
o=b[(b.saison>=2021)&(b.ev>0)&(b.ev<=.1)&b.clv.notna()]
obs=[[str(x.match),x.ligue,x.book,x.o,x.ev,24,x.clv,str(x.date)] for x in o.itertuples()]
M.H_S=(24,);out['labo']=M.labo(obs);print({k:v for k,v in out['labo'].items() if k!='podium'});[print(p) for p in out['labo']['podium']]
json.dump(out,open('/home/claude/plancher/app/docs/historique.json','w'),default=float,ensure_ascii=False)
