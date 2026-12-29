import json,os,urllib.request,collections
def g(u,h):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={**h,"User-Agent":"plancher/1.0"}),timeout=40) as f: return json.load(f),{k:v for k,v in f.headers.items() if 'limit' in k.lower() or 'remain' in k.lower()}
    except Exception as e: return ("ERR",getattr(e,'code',type(e).__name__),(e.read(200) if hasattr(e,'read') else '')),{}
K={"X-API-Key":os.environ["PROPLINE_API_KEY"].strip()}
for s in("soccer_epl","soccer_england_efl_cup","tennis","volleyball","hockey_czech_extraliga","basketball_nba","table_tennis","cricket","darts","esports","soccer_championship","hockey_slovakia_extraliga"):
    r,_=g(f"https://api.prop-line.com/v1/sports/{s}/scores",K)
    if isinstance(r,list):
        f=[x for x in r if x["status"]=="final"]; print("FINI",s,len(r),len(f),"sans score",sum(x["home_score"] is None for x in f),"nuls",sum(x["home_score"]==x["away_score"] for x in f),collections.Counter(str(x.get("period")) for x in f).most_common(4),[(x["home_score"],x["away_score"]) for x in f[:4]])
    else: print("FINI",s,r)
P=os.environ.get("PINNAPI_KEY","").strip(); print("PINN cle presente",bool(P))
r,_=g("https://pinnapi.com/openapi.json",{}); print("PINN spec",list(r.get("paths",{}).items())[:0] or list(r.get("paths",{})) if isinstance(r,dict) else r)
