# Betfair AU : dog = mise au prix BSP (commission 7 % sur les gains nets, usage courant)
import pandas as pd,numpy as np,glob,sys,zipfile,re
D='/home/claude/src/bfd/';C=['LOCAL_MEETING_DATE','SCHEDULED_RACE_TIME','STATE_CODE','WIN_MARKET_ID','TAB_NUMBER','WIN_RESULT','WIN_BSP','PLACE_RESULT','PLACE_BSP','WIN_BSP_VOLUME','WIN_PREPLAY_MAX_PRICE_TAKEN','WIN_PREPLAY_MIN_PRICE_TAKEN','WIN_PREPLAY_LAST_PRICE_TAKEN','WIN_PREPLAY_WEIGHTED_AVERAGE_PRICE_TAKEN','WIN_PREPLAY_VOLUME','BEST_AVAIL_BACK_AT_SCHEDULED_OFF','BEST_AVAIL_LAY_AT_SCHEDULED_OFF','DISTANCE']
for k in ('Greyhounds','Harness','Thoroughbreds'):
    L=[];pr=set()
    for y in range(2020,2027):
        z=f'{D}ANZ_{k}_{y}.zip'
        try:
            for n in zipfile.ZipFile(z).namelist():
                if n.lower().endswith('.csv') and '__MACOSX' not in n:
                    m=re.search(r'(20\d\d_\d\d)',n);
                    if m and m[1] in pr:continue
                    pr.add(m[1] if m else n);L.append(pd.read_csv(zipfile.ZipFile(z).open(n),usecols=lambda c:c.strip('\ufeff') in C,low_memory=False).assign(f=n))
        except Exception as e:print(z,type(e).__name__)
    for n in sorted(glob.glob(f'{D}ANZ_{k}_*.csv')):
        m=re.search(r'(20\d\d_\d\d)',n)
        if m[1] in pr:continue
        try:L.append(pd.read_csv(n,usecols=lambda c:c.strip('\ufeff') in C,low_memory=False).assign(f=n.split('/')[-1]));pr.add(m[1])
        except Exception as e:print(n,type(e).__name__)
    x=pd.concat(L,ignore_index=True);x.columns=[c.strip('\ufeff') for c in x.columns];x['an']=x.f.str.extract(r'(20\d\d)').astype(int);x=x.drop(columns='f')
    for c in C[6:]:
        if c not in('PLACE_RESULT',):x[c]=pd.to_numeric(x[c],errors='coerce').astype('float32')
    x=x.drop_duplicates(['WIN_MARKET_ID','TAB_NUMBER','WIN_BSP']);x.to_pickle(k+'.pkl');print(k,len(x),'partants',x.WIN_MARKET_ID.nunique(),'courses',x.groupby('an').size().to_dict(),flush=True)
