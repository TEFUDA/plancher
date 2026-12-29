import json,os,urllib.request,urllib.error,collections
def g(u,h={}):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={**h,"User-Agent":"plancher/1.0"}),timeout=60) as f: return json.load(f),{k:v for k,v in f.headers.items() if 'limit' in k.lower() or 'remain' in k.lower()}
    except urllib.error.HTTPError as e: return ("ERR",e.code,e.read(200)),{}
    except Exception as e: return ("ERR",type(e).__name__),{}
K={"X-API-Key":os.environ["PROPLINE_API_KEY"].strip()};B="https://api.prop-line.com/v1/sports/"
r,_=g(B+"tennis/scores",K);f=[x for x in r if x["status"]=="final"]
for x in f[:2]: print("TEN",{k:v for k,v in x.items() if v is not None and "logo" not in k})
print("TEN situation",collections.Counter(bool(x.get("situation")) for x in f))
for s,i in(("tennis",f[0]["id"]),):
    q,_=g(f"{B}{s}/events/{i}/results",K);print("TEN results",str(q)[:900])
for s in("volleyball","table_tennis","hockey_czech_extraliga","cricket","basketball_ncaab","basketball_euroleague","soccer_eredivisie","basketball_ncaaw"):
    r,_=g(B+s+"/scores",K);print("STAT",s,collections.Counter(x["status"] for x in r) if isinstance(r,list) else r)
P={"x-portal-apikey":os.environ.get("PINNAPI_KEY","").strip()}
for n,i in(("Other",10),("Tennis",2),("Rugby",7)):
    r,h=g(f"https://pinnapi.com/kit/v1/prematch/fixtures?sport_id={i}",P)
    if isinstance(r,dict):
        E=r.get("events") or r.get("fixtures") or [];print("PINN",n,list(r)[:12],len(E),h,collections.Counter(str(e.get("sport_name") or e.get("sport") or "")+"|"+str(e.get("league_name") or e.get("league") or "")[:30] for e in E).most_common(8));print("PINN champs",sorted(E[0])[:40] if E else None)
    else: print("PINN",n,str(r)[:200],h)
