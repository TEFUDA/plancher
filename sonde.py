import json,urllib.request,urllib.parse
def g(u):
    try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"arene-papier/1.0"}),timeout=40))
    except Exception as e: print("KO",u[:110],type(e).__name__,e); return None
B="https://api.db.nomics.world/v22/"
for q in ("M2 seasonally adjusted money stock","Federal Reserve total assets weekly Wednesday","federal funds effective rate"):
    j=g(B+"search?limit=8&q="+urllib.parse.quote(q))
    for d in (j or {}).get("results",{}).get("docs",[]): print(q[:12],"|",d.get("provider_code"),d.get("code"),d.get("name"),d.get("nb_matching_series"))
for ds,q in (("FED/H6_H6_M2","M2"),("FED/H6","M2"),("FED/H41_H41","total assets"),("FED/H41","total assets")):
    j=g(B+f"series/{ds}?limit=12&observations=0&q="+urllib.parse.quote(q))
    for d in (j or {}).get("series",{}).get("docs",[]): print(ds,"|",d["series_code"],"|",d.get("series_name","")[:140])
j=g(B+"datasets/FED?limit=100")
for d in (j or {}).get("datasets",{}).get("docs",[]): print("DS",d["code"],d.get("name","")[:90],d.get("indexed_at"))
import yfinance as yf
for s in ("^IRX","^GSPC"):
    x=yf.download(s,start="1950-01-01",progress=False)["Close"]; print(s,len(x),x.index[0],x.index[-1],float(x.iloc[-1].iloc[0] if hasattr(x.iloc[-1],'iloc') else x.iloc[-1]))
