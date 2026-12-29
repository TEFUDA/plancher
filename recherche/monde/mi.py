import pandas as pd,numpy as np,sys,warnings;warnings.filterwarnings('ignore');sys.path.insert(0,'/home/claude/btb');from prep_f import power
P='/home/claude/chasse/donnees/prets/';x=pd.read_parquet(P+'us_multilivres_2024-26.parquet')
for c in x.columns:
    if str(x[c].dtype)=='category':x[c]=x[c].astype(str)
x=x[~x.livre.isin(['fliff','rebet'])&(x.phase!='open_am')&(x.marche!='ml3')];x['c']=np.where(x.prix_us>0,1+x.prix_us/100,1+100/x.prix_us.abs());x=x[(x.c>1)&np.isfinite(x.c)]
q=x.cote_de.values;x['mk']=np.where(x.marche=='tt','tt_'+pd.Series(q,x.index).str.split('_').str[0],x.marche);x['s']=pd.Series(q,x.index).str.split('_').str[-1].map({'home':0,'away':1,'over':0,'under':1,'yes':0,'no':1,'yrfi':0,'nrfi':1});x['li']=np.where(x.marche=='ats',np.where(x.s==0,x.ligne,-x.ligne),x.ligne);x['li']=x.li.fillna(0)
K=['sport','jour','debut','ext','dom','segment','mk','phase','li'];W=x.pivot_table(index=K,columns=['s','livre'],values='c',aggfunc='first');B=W[0].columns.tolist();A=np.stack([W[0].reindex(columns=B).values,W[1].reindex(columns=B).values],2);I=W.index.to_frame(index=False);print(len(I),B)
s=A.reshape(-1,2);k=np.isfinite(s).all(1);F=np.full(s.shape,np.nan);m=(1/s[k]).sum(1);g=np.flatnonzero(k)[(m>.98)&(m<1.2)]
for a in range(0,len(g),200000):h=g[a:a+200000];F[h]=power(np.c_[s[h],np.full(len(h),1e9)])[:,:2]
F=F.reshape(A.shape);A[~np.isfinite(F)]=np.nan;n=np.isfinite(F[:,:,0]).sum(1);tout=np.nanmedian(F,1)
clo={tuple(r):i for i,r in zip(I.index[I.phase=='close'],I[I.phase=='close'][['sport','jour','ext','dom','segment','mk','li']].values)}
R=[]
for j,b in enumerate(B):
    o=[u for u in range(len(B)) if u!=j];med=np.nanmedian(F[:,o],1);nb=np.isfinite(F[:,o,0]).sum(1);e=A[:,j]*med-1
    for s_ in(0,1):
        w=np.flatnonzero((e[:,s_]>.02)&(e[:,s_]<.2)&(nb>=4)&(A[:,j,s_]>=1.2)&(A[:,j,s_]<=2.5)&(I.phase=='open').values);R.append(pd.DataFrame(dict(i=w,livre=b,s=s_,c=A[w,j,s_],e=e[w,s_],nb=nb[w])))
R=pd.concat(R).join(I,on='i');R=R.sort_values('e',ascending=False).drop_duplicates(['sport','jour','ext','dom','segment','mk','debut'])
R['pf']=[tout[clo[k]][s] if (k:=(a,b,c,d,f,g_,l)) in clo and n[clo[k]]>=3 else np.nan for a,b,c,d,f,g_,l,s in R[['sport','jour','ext','dom','segment','mk','li','s']].itertuples(index=False,name=None)]
R['h']=(pd.to_datetime(R.debut,utc=True,errors='coerce')).dt.hour
# résultats MLB
AB={'ANA':'laa','LAA':'laa','WAS':'wsh','WSN':'wsh','CHA':'chw','CWS':'chw','CHW':'chw','CHN':'chc','CHC':'chc','KCA':'kc','KCR':'kc','LAN':'lad','LAD':'lad','NYA':'nyy','NYY':'nyy','NYN':'nym','NYM':'nym','SDN':'sd','SDP':'sd','SFN':'sf','SFG':'sf','SLN':'stl','STL':'stl','TBA':'tb','TBR':'tb','ATH':'ath','OAK':'oak','ARI':'ari'}
ls=pd.read_csv('/home/claude/src/ethanbell528-cmd_fda-project-1/data/mlb_linescores.csv',dtype=str)
ln=lambda t:[int(z[1:-1]) if z[0]=='(' else int(z) for z in __import__('re').findall(r'\(\d+\)|\d',str(t))]
M={}
for g_,a,h in ls.itertuples(index=False,name=None):
    if g_[3:7]>='2024':
        d=f'{g_[3:7]}-{g_[7:9]}-{g_[9:11]}';M.setdefault((d,AB.get(g_[:3],g_[:3].lower())),[]).append((ln(a),ln(h)))
print('exemple',list(M.items())[-1],'équipes sans correspondance',sorted(set(R[R.sport=='mlb'].dom)-{k[1] for k in M}))
def y(r):
    if r.sport!='mlb' or r.segment=='game':return np.nan
    v=M.get((r.jour,r.dom))
    if not v or len(v)>1:return np.nan
    a,h=v[0];n_=1 if r.segment=='1i' else 5
    if len(a)<n_ or len(h)<n_:return np.nan
    a,h=sum(a[:n_]),sum(h[:n_])
    d={'nrfi_yrfi':a+h-.5,'total':a+h-r.li,'ats':h+r.li-a,'ml':h-a}.get(r.mk);d=d if r.s==0 else -d;return r.c-1 if d>0 else -1. if d<0 else 0.
R['y']=[y(r) for r in R.itertuples()];R.to_pickle('mi.pkl')
def L(n,z):
    v=z.y.dropna();w=(z.c*z.pf-1).dropna()
    if len(z)<40:return
    print(f'  {n:28} {len(z):6} occasions | '+(f'rendement {100*v.mean():+6.2f} % ± {196*v.std()/len(v)**.5:4.1f} ({len(v)})' if len(v)>40 else 'rendement : pas de résultat   ')+(f' | avance clôture {100*w.mean():+.2f} % ± {196*w.std()/len(w)**.5:.2f} ({len(w)})' if len(w)>25 else ''))
tot=I[(I.phase=='open')].drop_duplicates(['sport','jour','ext','dom','segment','mk']).groupby(['sport','segment','mk']).size()
for (a,b,c),z in R.groupby(['sport','segment','mk']):L(f'{a} {b} {c} /{tot[a,b,c]}',z)
print('---');[L('segment '+b,R[R.segment==b]) for b in R.segment.unique()];L('mi-temps/quarts',R[R.segment!='game']);L('match entier',R[R.segment=='game'])
z=R[(R.sport=='mlb')&(R.segment!='game')];print('MLB par an');[L(a+' '+str(q),z[(z.jour.str[:4]==a)&(z.segment==q)]) for a in('2024','2025','2026') for q in('1i','f5')];[L(f'écart {a:.0%}-{b:.0%}',z[(z.e>=a)&(z.e<b)]) for a,b in((.02,.03),(.03,.05),(.05,.2))];[L(b,z[z.livre==b]) for b in z.livre.value_counts().index]
