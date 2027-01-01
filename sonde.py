import json,urllib.request
def g(u): return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"arene-papier/1.0"}),timeout=60))
B="https://api.db.nomics.world/v22/"
j=g(B+"series/FED/H41?limit=1000&observations=0")
for d in j["series"]["docs"]:
    n=d.get("series_name","")
    if "XCH" in d["series_code"] or "XAW" in d["series_code"]: continue
    if any(k in n.lower() for k in ("total assets","treasury, general","treasury general","general account","reverse repurchase","reserve balances")): print("|",d["series_code"],"|",n[:170])
for s in ("FED/H6_H6_M2/M2.M",):
    d=g(B+f"series/{s}?observations=1")["series"]["docs"][0]; print("|",s,d["period_start_day"][:2],d["period_start_day"][-2:],d["value"][:2],d["value"][-2:])
