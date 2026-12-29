"""Alerte sur le téléphone par ntfy (gratuit, sans compte). Tout est sur papier : l'alerte sert à mesurer si la cote est encore là quand on regarde.

Le nom du canal est un secret GitHub (NTFY_TOPIC). Seules les cotes de bookmakers présents en France déclenchent une alerte."""
import datetime as D, json, os, statistics, urllib.request
from zoneinfo import ZoneInfo
import moteur as M
CANAL = os.environ.get("NTFY_TOPIC", "").strip()
FRANCE = {"winamax": "Winamax", "betclic": "Betclic", "pmu": "PMU", "genybet": "Genybet", "unibet": "Unibet"}      # pour Unibet, notre source lit un site étranger du groupe : la cote française est à vérifier
MAX_JOUR, HEURES = 15, (8, 23)
def poster(corps):
    r = urllib.request.Request("https://ntfy.sh/", data=json.dumps(corps).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=15) as f: return json.load(f)
def bouton(nom, i, mot): return {"action": "http", "label": nom, "url": "https://ntfy.sh/", "method": "POST", "body": json.dumps({"topic": CANAL + "-r", "message": f"{i}|{mot}"}), "clear": True}

def bienvenue(A):
    if CANAL and A.get("canal") != CANAL[-4:]:
        poster({"topic": CANAL, "title": "Plancher est branché", "message": "Les alertes arriveront ici. Tout est sur papier : regarde si la cote est encore là et touche un bouton. Ne parie rien."}); A["canal"] = CANAL[-4:]

def envoyer(A, x, affiche, sport, juste, now):
    """x : pari de papier déjà enregistré. juste : juste prix. Rend vrai si l'alerte est partie."""
    ici = now.astimezone(ZoneInfo("Europe/Paris")); jour = str(ici.date()); J = A.setdefault("jours", {})
    if not CANAL or x["livre"] not in FRANCE or not HEURES[0] <= ici.hour < HEURES[1] or J.get(jour, 0) >= MAX_JOUR: return False
    deb = M.lire(x["debut"]); mn = (deb - now).total_seconds() / 60
    if mn < 6: return False
    n = A["n"] = A.get("n", 0) + 1; d = deb.astimezone(ZoneInfo("Europe/Paris")); quand = d.strftime("%H:%M") if d.date() == ici.date() else d.strftime("%d/%m à %H:%M"); mini = round(1.01 / juste + .004, 2); f = lambda v: f"{v:.2f}".replace(".", ",")
    poster({"topic": CANAL, "title": f"{FRANCE[x['livre']]} : {x['choix']} à {f(x['cote'])}", "priority": 4, "message": f"{sport}, {affiche}, {quand}.\nEncore bon si la cote est d'au moins {f(mini)}. Papier seulement." + ("\nVérifie sur Unibet France." if x["livre"] == "unibet" else ""),
        "actions": [bouton("Encore là", n, "oui"), bouton("A baissé", n, "non"), bouton("Pas trouvé", n, "absent")]})
    J[jour] = J.get(jour, 0) + 1; x["alerte"] = n; A.setdefault("envois", {})[str(n)] = {"t": M.iso(now), "livre": x["livre"], "sport": sport}; return True

def reponses(A, ouverts, now):
    """Lit les boutons touchés. Le délai entre l'alerte et la réponse est mesuré."""
    if not CANAL or not A.get("envois") or A.get("lu") and now - M.lire(A["lu"]) < D.timedelta(minutes=10): return
    with urllib.request.urlopen(f"https://ntfy.sh/{CANAL}-r/json?poll=1&since=11h", timeout=20) as f: L = [json.loads(l) for l in f.read().decode().splitlines() if l.strip()]
    A["lu"] = M.iso(now); P = {str(x["alerte"]): x for x in ouverts.values() if x.get("alerte")}
    for m in L:
        i, _, mot = str(m.get("message", "")).partition("|"); e = A["envois"].get(i)
        if m.get("event") != "message" or not e or mot not in ("oui", "non", "absent") or "rep" in e: continue
        e["rep"] = mot; e["min"] = max(0, round((m["time"] - M.lire(e["t"]).timestamp()) / 60, 1))
        if i in P: P[i]["rep"] = mot
    A["envois"] = dict(list(A["envois"].items())[-1000:])

def resume(A):
    E = list(A.get("envois", {}).values()); R = [e for e in E if "rep" in e]
    return {"branche": bool(CANAL), "envoyees": len(E), **{k: sum(e["rep"] == k for e in R) for k in ("oui", "non", "absent")}, "delai": round(statistics.median(e["min"] for e in R), 1) if R else None}
