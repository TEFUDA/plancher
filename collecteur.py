"""Collecte API-Sports depuis l'ordinateur de Loïc (une seule adresse IP). N'envoie sur GitHub que les résultats des modèles, jamais les données brutes.

Variables : API_SPORTS_KEY (clé), PLANCHER_PRIVE (dossier privé, hors du dépôt). Lancé par pc/lancer.ps1.
"""
import datetime as D, hashlib, json, os, subprocess, sys, time, urllib.request
import moteur as M, tournoi as T, apisports as A
ICI = os.path.dirname(os.path.abspath(__file__)); COL = os.path.join(ICI, "docs", "collecte.json"); DEPOT = "TEFUDA/plancher"

def git(*a): return subprocess.run(["git", "-C", ICI, *a], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
def lire(f, x):
    if not os.path.exists(f): return x
    with open(f, encoding="utf-8") as g: return json.load(g)
def ecrire(f, x):
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f + ".tmp", "w", encoding="utf-8") as g: json.dump(x, g, ensure_ascii=False)
    os.replace(f + ".tmp", f)

def occupe():
    """Le moteur de GitHub est-il en train d'écrire ?"""
    for s in ("in_progress", "queued"):
        try:
            with urllib.request.urlopen(f"https://api.github.com/repos/{DEPOT}/actions/workflows/moteur.yml/runs?status={s}", timeout=30) as f:
                if json.load(f)["total_count"]: return True
        except Exception: pass
    return False

def envoyer(attente, infos, cfg, now, libre=occupe, pause=30):
    """Repart toujours de la dernière version en ligne : un envoi refusé ne laisse rien derrière lui, et rien n'est compté deux fois."""
    for k in range(6):
        for _ in range(40):
            if not attente or not libre(): break         # rien à compter : pas besoin d'attendre la fin du moteur
            time.sleep(pause)
        if git("fetch", "-q", "origin", "main").returncode: time.sleep(pause); continue
        git("reset", "-q", "--hard", "origin/main"); tour = lire(COL, {}).get("tournoi", {}); jour = now.strftime("%Y-%m-%d")
        for sp in sorted({x["sport"] for x in attente}):
            tour.update(T.passer([x for x in attente if x["sport"] == sp], {**cfg, "couverts": infos["couverts"]}, jour, seul=sp))
        ecrire(COL, {**infos, "tournoi": tour}); git("add", "-A", "docs")
        if git("commit", "-qm", "collecte").returncode: return False
        if git("push", "-q", "origin", "HEAD:main").returncode == 0: return True
        time.sleep(pause)
    return False

def main(client=A.Client, libre=occupe, pause=30, now=None):
    cle = os.environ.get("API_SPORTS_KEY", "").strip(); prive = os.environ.get("PLANCHER_PRIVE", "")
    if not cle or not prive: sys.exit("Clé ou dossier privé absent.")
    now = now or D.datetime.now(D.timezone.utc).replace(microsecond=0); cfg = lire(os.path.join(ICI, "config.json"), {})
    fe, fa = os.path.join(prive, "apisports.json"), os.path.join(prive, "attente.json"); etat, attente = lire(fe, {}), lire(fa, []); pb = None
    q = lire(M.ETAT, {}).get("propline") or {}                  # les sports déjà couverts par PropLine n'ont pas besoin d'être collectés deux fois
    if q.get("t") and now - M.lire(q["t"]) < D.timedelta(hours=36):
        for sp in [s for s in A.SPORTS if q["sports"].get(s, {}).get("suivis")]:
            del A.SPORTS[sp]; etat.pop(sp, None)
    fp = os.path.join(prive, "pause.json"); pause_, marque = lire(fp, {}), hashlib.sha256(cle.encode()).hexdigest()[:12]
    if pause_.get("cle") == marque and now - M.lire(pause_["t"]) < D.timedelta(hours=20): pb = pause_["pb"]        # clé refusée ou compte bloqué : un seul essai par jour
    else:
        try: client("v3.football", cle)("status")
        except Exception as e:
            pb = "compte suspendu" if "suspend" in str(e).lower() else "accès impossible : " + (str(e)[:80] or type(e).__name__)
            if "suspend" in str(e).lower() or "token" in str(e).lower(): ecrire(fp, {"cle": marque, "t": M.iso(now), "pb": pb})
    if not pb:
        for v in etat.values(): v.get("dernier", {}).update(erreur=None)
        attente += A.collecter(etat, cle, now, budget=31, client=client)
        ecrire(fa, attente); ecrire(fe, etat)
        if A.suspendu(etat): pb = "compte suspendu"
    infos = {"t": M.iso(now), "probleme": pb, "couverts": [] if pb else sorted(k for k, v in etat.items() if v.get("suivis") or v.get("finis")),
             "apisports": {k: {**v.get("dernier", {}), "finis": v.get("finis", 0)} for k, v in etat.items()}, "controle": {} if pb else A.controle(etat, lire(M.REL, {}))}
    ok = envoyer(attente, infos, cfg, now, libre, pause)
    if ok: ecrire(fa, [])
    print(M.iso(now), "|", pb or "collecte réussie", "|", sum(len(v.get("suivis", {})) for v in etat.values()), "matchs suivis |", len(attente), "matchs terminés |", "résultats envoyés" if ok else "ENVOI EN ÉCHEC, nouvel essai au prochain passage")
    return pb, ok
if __name__ == "__main__": main()
