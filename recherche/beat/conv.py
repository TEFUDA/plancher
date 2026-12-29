import pandas as pd,numpy as np,gzip,sys
for n in('odds_series','odds_series_b'):
    A=[];I=[]
    for c in pd.read_csv(f'x/{n}.csv.gz',chunksize=3000,dtype={**{f'{s}_b{b}_{t}':'float32' for s in('home','draw','away') for b in range(1,33) for t in range(72)}}):
        o=c.columns[5:];assert o[0]=='home_b1_0' and o[72]=='draw_b1_0' and o[144]=='away_b1_0' and o[216]=='home_b2_0' and len(o)==6912,(o[72],len(o));A.append(np.clip(c[o].values.astype('float32'),0,200).astype('float16').reshape(-1,32,3,72));I.append(c.iloc[:,:5])
    A=np.concatenate(A);np.save(n+'.npy',A);pd.concat(I,ignore_index=True).to_pickle(n+'.pkl');print(n,A.shape,flush=True)
