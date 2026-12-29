import pandas as pd,numpy as np,glob,re,warnings;warnings.filterwarnings('ignore')
B,L='BEST_BACK_PRICE_%s_MIN_PRIOR','BEST_LAY_PRICE_%s_MIN_PRIOR';R=[]
for f in glob.glob('/home/claude/src/bfd/*.csv'):
    n=f.split('/')[-1]
    if n.startswith('ANZ') or 'All' not in n:continue
    x=pd.read_csv(f,low_memory=False,encoding='utf-8-sig')
    if B%60 not in x or 'RUNNER_STATUS' not in x:continue
    x['lg']=re.sub(r'[^A-Za-z]','',re.split(r'20|All|Match|\d',n)[0]);R.append(x[['lg','EVENT_DATE','EVENT_ID','MARKET_ID','MARKET_NAME','SELECTION_ID','HANDICAP','RUNNER_STATUS',B%60,L%60,B%30,L%30,B%1,L%1,'TOTAL_MATCHED_VOLUME']])
x=pd.concat(R,ignore_index=True)
for c in x.columns[8:]:x[c]=pd.to_numeric(x[c],errors='coerce')
x=x.drop_duplicates(['MARKET_ID','SELECTION_ID','HANDICAP']);x=x[x.RUNNER_STATUS.isin(['WINNER','LOSER'])];x['w']=x.RUNNER_STATUS=='WINNER';x['an']=pd.to_datetime(x.EVENT_DATE,dayfirst=True,errors='coerce').dt.year
print(len(x),'sélections',x.EVENT_ID.nunique(),'matchs',x.groupby('lg').EVENT_ID.nunique().to_dict())
x=x[x.an.notna()].reset_index(drop=True);x['pr']=(x[L%60]/x[B%60]-1)
def P(nom,k,o):
    y=np.where(x.w,(o-1)*.95,-1.)[k]        # commission 5 %
    e=x.EVENT_ID.values[k]
    if len(y)<150:return
    s=pd.Series(y).groupby(e).sum();er=196*np.sqrt(((s-s.mean())**2).sum())/len(y);print(f'  {nom:44} {len(y):7} {100*y.mean():+6.1f} % ± {er:4.1f} | '+' '.join(f'{int(q)%100}:{100*y[x.an.values[k]==q].mean():+.0f}' for q in np.unique(x.an.values[k])))
liq=(x.pr<.08).values
for mk in x.MARKET_NAME.value_counts().head(8).index:
    k0=liq&(x.MARKET_NAME==mk).values;print('==',mk,k0.sum())
    for lo,hi in((1.01,1.5),(1.5,2.2),(2.2,5),(5,1000)):P(f'acheter 60 min avant, cote {lo}-{hi}',k0&x[B%60].between(lo,hi,inclusive="left").values,x[B%60].values)
m0=1/np.sqrt(x[B%60]*x[L%60]);m3=1/np.sqrt(x[B%30]*x[L%30]);mv=(m3-m0).values;l1=((x[L%1]/x[B%1]-1)<.08).values
for t in(.015,.03):P(f'suivre une hausse 60->30 min > {t:.1%}, au prix de 1 min',liq&l1&(mv>t),x[B%1].values);P(f'contre une baisse 60->30 min > {t:.1%}',liq&l1&(mv<-t),x[B%1].values)
