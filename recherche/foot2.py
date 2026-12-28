import warnings;warnings.filterwarnings('ignore')
import sys;sys.path[:0]=['/home/claude/plancher/recherche','/home/claude/plancher/app']
from foot import *;from scipy.stats import norm
def dv(O):
    q=1/O;lo=np.full(len(O),.3);hi=np.full(len(O),4.)
    for _ in range(45):
        k=(lo+hi)/2;g=(q**k[:,None]).sum(1)>1;lo=np.where(g,k,lo);hi=np.where(g,hi,k)
    return q**k[:,None]
def bloc(a,ps,pc,books,win,sport):
    P=a[ps].apply(pd.to_numeric,errors='coerce').values.astype(float);m=(1/P).sum(1);ok=(P>1).all(1)&(m>1)&(m<1.10);a=a[ok];P=P[ok];W=win[ok]
    f=dv(P);C=a[pc].apply(pd.to_numeric,errors='coerce').values.astype(float);mc=(1/C).sum(1);okc=(C>1).all(1)&(mc>1)&(mc<1.1);fc=np.full(C.shape,np.nan);fc[okc]=dv(C[okc]);R=[]
    for b,cols in books.items():
        if not all(c in a for c in cols):continue
        O=a[cols].apply(pd.to_numeric,errors='coerce').values.astype(float);s=(1/O).sum(1);good=(O>1).all(1)&(s>.99)&(s<1.2)
        for i in range(P.shape[1]):
            R.append(pd.DataFrame(dict(match=a.index[good],date=a.date.values[good],saison=a.saison.values[good],ligue=a.ligue.values[good],book=b,issue=i,o=O[good,i],p=f[good,i],pc=fc[good,i],win=W[good,i])))
    r=pd.concat(R);r['ev']=r.p*r.o-1;r['clv']=r.pc*r.o-1;r['marche']=sport;return r
def S(x):
    r=np.where(x.win,x.o-1,-1.);n=len(x);c=x.clv.dropna()
    return dict(n=n,roi=100*r.mean(),se=100*r.std()/n**.5,cote=x.o.mean(),ev=100*x.ev.mean(),clv=100*c.mean() if len(c)>5 else None,t_clv=c.mean()/(c.std()/len(c)**.5) if len(c)>5 else None) if n>5 else dict(n=n)
fmt=lambda d:{k:round(float(v),2) for k,v in d.items()}
if __name__=='__main__':
    a=pd.read_pickle('/tmp/foot.pkl').reset_index(drop=True)
    A=bloc(a,['PSH','PSD','PSA'],['PSCH','PSCD','PSCA'],{b:[b+x for x in'HDA'] for b in BK},np.c_[a.FTR=='H',a.FTR=='D',a.FTR=='A'],'1N2')
    g=pd.to_numeric(a.FTHG,errors='coerce')+pd.to_numeric(a.FTAG,errors='coerce')
    B=bloc(a,['P>2.5','P<2.5'],['PC>2.5','PC<2.5'],{'B365':['B365>2.5','B365<2.5']},np.c_[g>2.5,g<2.5],'O/U 2,5')
    best=lambda r:r.sort_values('ev',ascending=False).drop_duplicates(['match','issue'])
    A.to_pickle('/tmp/A.pkl');B.to_pickle('/tmp/B.pkl')
    for n,r in(('1N2',best(A)),('O/U',best(B))):
        print(n,'matchs',r.match.nunique())
        for lo,hi in((-1,-.05),(-.05,-.02),(-.02,0),(0,.01),(.01,.02),(.02,.03),(.03,.05),(.05,.1),(.1,9)):
            print('  ',lo,hi,fmt(S(r[(r.ev>lo)&(r.ev<=hi)])))
    r=best(A);r=r[(r.ev>.02)&(r.ev<=.1)];print('règle de base par saison')
    for y,q in r.groupby('saison'):print('  ',y,fmt(S(q)))
    print('par bookmaker (seul)');q=A[(A.ev>.02)&(A.ev<=.1)]
    for b,x in q.groupby('book'):print('  ',b,fmt(S(x)))
    for l,h in((1,2),(2,3),(3,5),(5,99)):print('  cote',l,h,fmt(S(r[(r.o>l)&(r.o<=h)])))
