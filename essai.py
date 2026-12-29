import json,os,urllib.request
K={"X-API-Key":os.environ["PROPLINE_API_KEY"].strip(),"User-Agent":"plancher/1.0"};B="https://api.prop-line.com/v1/sports/"
def g(u):
    with urllib.request.urlopen(urllib.request.Request(B+u,headers=K),timeout=90) as f: d=f.read();return json.loads(d),len(d)
for s in("basketball_nba","soccer_epl"):
    r,_=g(s+"/splits");print("SPLIT",s,json.dumps(r["games"][0]["markets"])[:1300]);print("NOTE",r["note"])
r,_=g("basketball_nba/lineups");print("LINEUP",json.dumps(r["games"][0]["teams"][0])[:500])
for s in("soccer_epl","basketball_nba","tennis"):
    r,n=g(s+"/odds?markets=h2h,spreads,totals");print("TAILLE",s,n)
    vus=set()
    for e in r:
        for b in e["bookmakers"]:
            if b["key"] in("pinnacle","winamax","pmu","betclic","onexbet"):
                for m in b["markets"]:
                    c=(b["key"],m["key"])
                    if m["key"]!="h2h" and c not in vus: vus.add(c);print("MARCHE",s,c,{k:m[k] for k in("description","line_type","period","team")},[(o["name"],o["point"],o["side"],o["price"],o["description"]) for o in m["outcomes"]][:8],len(m["outcomes"]))
