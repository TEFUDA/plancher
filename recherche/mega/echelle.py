import numpy as np,pandas as pd,subprocess,warnings,json;warnings.filterwarnings('ignore')
exec(open('../lancer.py').read().split("t=time.time();mini=")[0].replace("sys.argv[1],int(sys.argv[2])","sys.argv[1],0").replace("pd.read_pickle(sp","pd.read_pickle('../'+sp"))
mini=400 if n>30000 else 250
for K in(100000,1000000,10000000,30000000):
    if n>200000 and K>3000000:continue
    v=list(map(int,subprocess.run(['./cherche',str(n),str(na),str(len(C)),str(K),str(mini)],capture_output=True,text=True).stdout.split()));T=np.fromfile('top.bin').reshape(-1,11);L=[]
    for z in range(4):
        U=T[T[:,0]==z];U=U[np.argsort(-U[:,1])];_,ix=np.unique(np.round(U[:,7:9],5),axis=0,return_index=True);U=U[np.sort(ix)][:200];L.append((U[0,1],100*U[:,8].mean(),100*(U[:,10]*U[:,9]).sum()/U[:,9].sum()))
    print(f'{sp:18} {K:>11,} règles | 200 meilleures : réglage {L[0][1]:+5.1f} % -> vérif {L[0][2]:+5.1f} % | hasard réglage {np.mean([l[1] for l in L[1:]]):+5.1f} % -> vérif {np.mean([l[2] for l in L[1:]]):+5.1f} %',flush=True)
