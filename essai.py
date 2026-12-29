import json,os,urllib.request,urllib.error,collections,datetime as D
K={"X-API-Key":os.environ["PROPLINE_API_KEY"].strip(),"User-Agent":"plancher/1.0"};B="https://api.prop-line.com/v1/sports/";Q=[None]
def g(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(B+u,headers=K),timeout=60) as f: Q[0]=f.headers.get("x-daily-remaining");return json.load(f)
    except urllib.error.HTTPError as e: return {"ERR":e.code,"d":e.read(160).decode()}
    except Exception as e: return {"ERR":type(e).__name__}
def forme(x,n=0):
    if isinstance(x,dict): return {k:forme(v,n+1) if n<3 else type(v).__name__ for k,v in list(x.items())[:28]}
    if isinstance(x,list): return [len(x),forme(x[0],n+1)] if x else [0]
    return str(x)[:28]
for s in("soccer_epl","basketball_nba","hockey_nhl","football_nfl","tennis","basketball_ncaab"):
    for p in("injuries","lineups","standings","referees","splits"): r=g(f"{s}/{p}");print("INFO",s,p,json.dumps(forme(r),ensure_ascii=False)[:520])
for s in("soccer_epl","basketball_nba","hockey_nhl","tennis","volleyball","soccer_championship","basketball_ncaab"):
    r=g(f"{s}/odds?markets=h2h,spreads,totals");c=collections.Counter();pin=collections.Counter();fr=collections.Counter();lig=collections.Counter()
    if isinstance(r,dict): print("MARCHES",s,r);continue
    for e in r:
        for b in e["bookmakers"]:
            for m in b["markets"]:
                c[m["key"]]+=1
                if b["key"]=="pinnacle": pin[m["key"]]+=1
                if b["key"] in("winamax","betclic","pmu"): fr[b["key"]+" "+m["key"]]+=1
                if m["key"]!="h2h": lig[str(m.get("line_type"))]+=1
    print("MARCHES",s,len(r),dict(c),"pinnacle",dict(pin),"FR",dict(fr),"type",dict(lig))
e=g("basketball_nba/events");i=e[0]["id"] if isinstance(e,list) and e else 0
for p in("context","odds/history","odds/closing","markets","best-line","ev","movement","predictions","projections"): print("MATCH",p,json.dumps(forme(g(f"basketball_nba/events/{i}/{p}")),ensure_ascii=False)[:420])
e=g("soccer_epl/events");i=e[0]["id"];print("MATCH foot context",json.dumps(forme(g(f"soccer_epl/events/{i}/context")),ensure_ascii=False)[:600])
r=g(f"soccer_epl/events/{i}/markets");print("MATCH foot markets",json.dumps(r)[:900]);print("QUOTA",Q)
