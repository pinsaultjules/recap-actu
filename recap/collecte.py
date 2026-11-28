"""Collecte : relève les flux toutes les 4 heures et conserve les titres dans data/titres/ (et data/titres-agri/).

Chaque article garde la trace du nombre de relevés où il apparaissait (« vues ») et du
nombre de relevés où il était en page d'accueil (« une ») : c'est un bon indice d'importance.
"""
import json
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

from . import config
from .dates import iso, lire_iso, maintenant
from .flux import charger_sources, identifiant, recuperer_tous
from .rubriques import RUBRIQUES, Rubrique


def charger_titres(t: datetime, dossier: Path = config.DOSSIER_TITRES) -> dict[str, dict]:
    limite = (t - timedelta(days=config.JOURS_CONSERVATION)).date()
    titres = {}
    if not dossier.exists():
        return titres
    for fichier in sorted(dossier.glob("*.json")):
        try:
            jour = date.fromisoformat(fichier.stem)
        except ValueError:
            continue
        if jour < limite:
            continue
        for article in json.loads(fichier.read_text(encoding="utf-8")):
            titres[article["id"]] = article
    return titres


def enregistrer_titres(titres: dict[str, dict], t: datetime, dossier: Path = config.DOSSIER_TITRES) -> None:
    """Un fichier par jour de première apparition, un article par ligne (lisible et léger pour git)."""
    dossier.mkdir(parents=True, exist_ok=True)
    limite = (t - timedelta(days=config.JOURS_CONSERVATION)).date()
    par_jour = defaultdict(list)
    for article in titres.values():
        par_jour[article["premiere_vue"][:10]].append(article)

    for jour, articles in par_jour.items():
        if date.fromisoformat(jour) < limite:
            continue
        articles.sort(key=lambda a: (a["premiere_vue"], a["id"]))
        lignes = ",\n".join(json.dumps(a, ensure_ascii=False, sort_keys=True) for a in articles)
        contenu = f"[\n{lignes}\n]\n"
        fichier = dossier / f"{jour}.json"
        if not fichier.exists() or fichier.read_text(encoding="utf-8") != contenu:
            fichier.write_text(contenu, encoding="utf-8", newline="\n")

    for fichier in dossier.glob("*.json"):
        try:
            if date.fromisoformat(fichier.stem) < limite:
                fichier.unlink()
        except ValueError:
            pass


def collecter(cles: list[str] | None = None) -> None:
    """Relève les flux de toutes les rubriques (chaque adresse n'est téléchargée qu'une fois)."""
    t = maintenant()
    rubriques = [RUBRIQUES[c] for c in (cles or RUBRIQUES)]
    paires = [(r, s) for r in rubriques for s in charger_sources(r.fichier_sources)]
    print(f"Collecte du {iso(t)} : {len(paires)} flux")
    resultats = recuperer_tous([s for _, s in paires])
    total_erreurs = 0
    for r in rubriques:
        lot = [res for (rub, _), res in zip(paires, resultats) if rub is r]
        total_erreurs += integrer(r, lot, t)
    if total_erreurs == len(paires):
        raise SystemExit("Aucun flux n'a pu être lu : problème de connexion ?")


def integrer(r: Rubrique, lot: list, t: datetime) -> int:
    """Ajoute les articles relevés au stock de titres de la rubrique. Renvoie le nombre de flux en erreur."""
    titres = charger_titres(t, r.dossier_titres)
    print(f"\n[{r.nom}] {len(lot)} flux, {len(titres)} titres déjà connus")
    vus, en_une = set(), set()
    nouveaux = erreurs = 0
    for source, articles, erreur in lot:
        if erreur:
            erreurs += 1
            print(f"  ✗ {source['id']:<24} {erreur}")
            continue
        retenus = 0
        for a in articles:
            if source.get("filtre") and r.filtre and not r.filtre.search(f"{a['titre']} {a['chapo']}"):
                continue
            publie = a["publie"] or t
            if publie > t + timedelta(hours=2):
                publie = t
            if t - publie > timedelta(hours=config.AGE_MAX_ARTICLE_H):
                continue
            ident = identifiant(a["url"])
            article = titres.get(ident)
            if article is None:
                article = titres[ident] = {
                    "id": ident,
                    "media": source["media"],
                    "langue": source["langue"],
                    "flux": [],
                    "titre": a["titre"],
                    "chapo": a["chapo"],
                    "url": a["url"],
                    "publie": iso(publie),
                    "premiere_vue": iso(t),
                    "derniere_vue": iso(t),
                    "vues": 0,
                    "une": 0,
                }
                nouveaux += 1
            else:
                article["derniere_vue"] = iso(t)
                article["titre"] = a["titre"]          # les titres sont parfois mis à jour
                if a["chapo"]:
                    article["chapo"] = a["chapo"]
            if source["id"] not in article["flux"]:
                article["flux"] = sorted([*article["flux"], source["id"]])
            vus.add(ident)
            if source.get("une"):
                en_une.add(ident)
            retenus += 1
        print(f"  ✓ {source['id']:<24} {len(articles):>3} articles, {retenus:>3} retenus")

    for ident in vus:
        titres[ident]["vues"] += 1
    for ident in en_une:
        titres[ident]["une"] += 1

    enregistrer_titres(titres, t, r.dossier_titres)
    print(f"→ {nouveaux} nouveaux titres, {len(titres)} au total sur {config.JOURS_CONSERVATION} jours"
          + (f", {erreurs} flux en erreur" if erreurs else ""))
    return erreurs


def articles_de_la_periode(titres: dict[str, dict], debut: datetime, fin: datetime) -> list[dict]:
    marge = timedelta(hours=1)
    return [a for a in titres.values() if debut - marge <= lire_iso(a["publie"]) <= fin]
