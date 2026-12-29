import pandas as pd,numpy as np,glob
d=pd.concat([pd.read_pickle(f) for f in glob.glob('cinq_*.pkl')],ignore_index=True);S='nba nhl ncaab wnba mlb kbo nfl ncaaf epl laliga ucl worldcup'.split()
def L(n,x):
    if len(x)<30:return print(f'  {n:26} {len(x):5} trop peu')
    y=x.y.dropna();v=x.clv.dropna();a=f'{100*y.mean():+6.1f} % ± {196*y.std()/len(y)**.5:4.1f} ({len(y)})' if len(y)>30 else '        pas de résultat     ';w=f'{100*v.mean():+5.2f} % ± {196*v.std()/max(1,len(v))**.5:.2f} ({len(v)})' if len(v)>20 else 'n/a'
    print(f'  {n:26} {len(x):5} paris | rendement {a} | avance clôture {w} | durée méd. {x.dur.median():.0f} min, >5 min {100*(x.dur>5).mean():.0f} %')
print('PREMIÈRE OCCASION > 2 %, relevé toutes les 5 min')
for s in S:
    for k in('h2h','spreads','totals'):L(s+' '+k,d[(d.lg==s)&(d.mk==k)])
print('--- ensemble');[L(k,d[d.mk==k]) for k in('h2h','spreads','totals')];L('tout',d)
print('--- encore affichée au relevé suivant (≥ 99 %)');z=d[d.c5>=d.c*.99].copy();L('tout',z);[L(k,z[z.mk==k]) for k in('h2h','spreads','totals')]
print('--- écart');[L(f'{a:.0%}-{b:.0%}',d[(d.e>=a)&(d.e<b)]) for a,b in((.02,.03),(.03,.05),(.05,.08),(.08,.2))]
print('--- heures avant');[L(f'{a}-{b} h',d[(d.h>=a)&(d.h<b)]) for a,b in((0,1),(1,6),(6,24),(24,72))]
print('--- bookmakers');[L(b,d[d.livre==b]) for b in d.livre.value_counts().index]
