import memes as M, datetime as D, numpy as np
m=M.Memes.charger(); cibles={round(x[0]-x[1][0]*60):x for x in m.memoire if x[2]>=1 and x[0]>1798590000}; print(cibles.keys())
v=m.vus; tr=[]
for i in range(0,len(v),30):
    j=M.lire("pools/multi/"+",".join(v[i:i+30]))
    for p in (j or {}).get("data",[]):
        c=D.datetime.fromisoformat(p["attributes"]["pool_created_at"].replace("Z","+00:00")).timestamp()
        for k,x in cibles.items():
            if abs(c-k)<4: tr.append((x,p["attributes"]))
for x,a in tr:
    t=x[0]; print("==",a["address"],a["name"],"liq photo",np.expm1(x[1][1]),"liq maintenant",a["reserve_in_usd"],"prix",a["base_token_price_usd"],"fdv photo",np.expm1(x[1][2]))
    j=M.lire(f"pools/{a['address']}/ohlcv/minute?aggregate=1&limit=300&currency=usd&before_timestamp={t+(M.DUREE+5)*60}")
    L=sorted(j["data"]["attributes"]["ohlcv_list"]); R=M.sorties(L,t); print("R max",None if R is None else (R.max(),R[M.GROK]),"bougies",len(L))
    L=[b for b in L if b[0]>=t+60]
    if not L: continue
    h=max(range(len(L)),key=lambda i:L[i][2])
    for b in L[:4]+[["..."]]+L[max(0,h-3):h+5]: print("  ",(b[0]-t)//60 if len(b)>1 else "",b[1:])
