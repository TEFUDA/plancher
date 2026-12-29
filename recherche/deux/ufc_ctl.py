import pandas as pd,numpy as np
exec(open('ufc_lit.py').read().split("for n,z in R.groupby")[0])
rng=np.random.default_rng(1)
for nom in(24,72,'3 livres','veille'):
    z=R[R.nom==nom];z=z[z.nb>=3];tout=paris(z.assign(p=.5),t=0);tout['q']=np.where(tout.s==1,tout.p0,1-tout.p0);b=paris(z);b['q']=np.where(b.s==1,b.p0,1-b.p0)
    bins=np.arange(0,1.01,.05);tout['k']=np.digitize(tout.q,bins);b['k']=np.digitize(b.q,bins);G=tout.groupby('k').g.mean();print('\n',nom,'n',len(b),'part favoris',round((b.q>.5).mean(),2));print('  modele',round(100*b.g.mean(),1),'| temoin meme cote sans modele',round(100*b.k.map(G).mean(),1))
    # hasard : memes tranches, tirage 2000 fois
    P={k:g.g.values for k,g in tout.groupby('k')};cn=b.k.value_counts();T=np.array([sum(rng.choice(P[k],c).sum() for k,c in cn.items())/len(b) for _ in range(2000)]);print('  hasard fait aussi bien :',(T>=b.g.mean()).mean())
    li('  favoris',b[b.q>.5]);li('  outsiders',b[b.q<=.5])
    for l,h in((1.02,1.05),(1.05,1.1),(1.1,9)):
        e=np.where(b.s==1,b.p,1-b.p)*b.o;li(f'  gain annonce {l}-{h}',b[(e>l)&(e<=h)])
    print('  meilleurs livres',b.liv.value_counts().head(6).to_dict())
    y=b.sample(frac=1,random_state=0).sort_values('f');print('  banque : 1 % par pari, sur',len(b),'paris ->',round(100*np.prod(1+.01*b.g),0),'(depart 100)')
x=pd.read_parquet('../chasse/donnees/prets/mma_ufc_ouv_clot_multilivres.parquet');x['date']=pd.to_datetime(x.date);u=x[x.evenement.str.contains('UFC')];print(u.date.min(),u.date.max(),u.groupby(u.date.dt.year).bout_id.nunique().to_dict(),u.d1_open.notna().groupby(u.date.dt.year).mean().round(2).to_dict())
