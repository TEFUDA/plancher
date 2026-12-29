import pandas as pd,numpy as np
exec(open('us.py').read().split('def traits')[0])
for lg in('ncaab','ncaaf','nba','wnba','nhl','mlb'):
    x=charge(lg);h,a=dec(x.home_moneyline.values),dec(x.away_moneyline.values);mg=1/h+1/a;m=(x.home_score-x.away_score).values;ok=(mg>1)&(mg<1.12);s=x.season.values
    o=np.r_[h[ok],a[ok]];g=np.r_[m[ok]>0,m[ok]<0];S=np.r_[s[ok],s[ok]];dom=np.r_[np.ones(ok.sum()),np.zeros(ok.sum())];adv=np.r_[a[ok],h[ok]]
    # incohérence cote/handicap : écarte les lignes aux côtés inversés
    sg=np.sign(x.spread_line.corr(x.home_score-x.away_score));sp=(x.spread_line*sg).values[ok];sp=np.r_[sp,-sp];coh=np.isnan(sp)|(np.sign(sp)==np.sign(adv-o))|(abs(sp)<2)
    print('\n==',lg,'marge',round(100*(mg[ok].mean()-1),1),'% incohérents',round(100*(~coh).mean(),1),'%')
    for lo,hi in((1,1.05),(1.05,1.1),(1.1,1.2),(1.2,1.3),(1.3,1.5),(1.5,1.9),(1.9,2.5),(2.5,4),(4,8),(8,99)):
        k=(o>=lo)&(o<hi)&coh;y=np.where(g,o-1,-1.)[k]
        if k.sum()>150:print(f'  {lo:4}-{hi:<4} {k.sum():6} {100*y.mean():+6.1f} % ± {196*y.std()/k.sum()**.5:4.1f}  réussite {100*g[k].mean():.1f} % ; +1 % de cote -> {100*(y+np.where(g[k],o[k]*.01,0)).mean():+.1f} % ; +3 % -> {100*(y+np.where(g[k],o[k]*.03,0)).mean():+.1f} % |',' '.join(f'{int(q)%100}:{100*y[S[k]==q].mean():+.0f}' for q in np.unique(S[k])))
