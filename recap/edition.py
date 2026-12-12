"""Édition : choisit les 10 informations de la période et écrit les fichiers lus par l'application."""
import json
import re
from collections import Counter
from pathlib import Path

from . import classement, config
from .collecte import articles_de_la_periode, charger_titres
from .dates import (JOURS, JOURS_EDITION, a_paris, date_courte, date_longue, date_moyenne, iso, lire_iso,
                    maintenant, periode_edition)
from .flux import charger_sources, nettoyer
from .gemini import appeler_gemini
from .ia import ErreurIA, appeler_claude, schema
from .rubriques import RUBRIQUES

# Contenus qui ne sont pas de l'actualité : jeux, recettes, critiques, podcasts, galeries photo…
BRUIT = re.compile(r"(?i)\b(mots croisés|mots fléchés|sudoku|énigme|horoscope|newsletter|quiz|recette|programme tv"
                   r"|bons? plans?|codes? promo|crossword|wordle|puzzle|podcast|recipes?|blind date|in pictures"
                   r"|cocktail of the week|the guide #\d+|people on the move|webinaire|webinar|sponsored|publi-?reportage)\b|\breview\s[–-]|\|\s*(editorial|leading questions"
                   r"|the sweet spot|the good mixer)\b")
ETRANGER = set("""
russie ukraine etatsunis chine israel palestine gaza cisjordanie iran syrie liban turquie inde japon coree taiwan
afghanistan pakistan soudan venezuela mexique bresil argentine canada quebec pologne groenland danemark royaumeuni
allemagne espagne italie belgique suisse egypte arabiesaoudite onu otan moyenorient trump poutine zelensky netanyahou
pekin washington londres moscou bruxelles berlin madrid afrique congo rdc nigeria mali algerie maroc tunisie
""".split())


def generer(args) -> None:
    t = lire_iso(args.maintenant) if args.maintenant else maintenant()
    debut, fin = periode_edition(t)
    r = RUBRIQUES[getattr(args, "rubrique", None) or "actu"]
    sources = charger_sources(r.fichier_sources)
    par_flux = {s["id"]: s for s in sources}
    articles = [a for a in articles_de_la_periode(charger_titres(t, r.dossier_titres), debut, fin)
                if not BRUIT.search(a["titre"])]
    if not articles:
        raise SystemExit(f"[{r.nom}] Aucun titre collecté sur la période : lancez d'abord « python -m recap collecte ».")
    for i, a in enumerate(articles):
        a["_index"] = i
    liens = classement.voisins(articles)
    classement.noter(articles, liens)

    paris = a_paris(t)
    if getattr(args, "rattrapage", False) and deja_redigee(paris.date().isoformat(), r.dossier_editions):
        print(f"[{r.nom}] L'édition du jour a déjà été rédigée par l'IA : rien à rattraper.")
        return
    jour_edition = paris.weekday() in JOURS_EDITION
    titre = f"Édition {'du' if jour_edition else 'spéciale du'} {date_longue(paris)}"
    periode_texte = f"du {date_moyenne(a_paris(debut))} au {date_moyenne(paris)}"
    precedente = edition_precedente(paris.date().isoformat(), r.dossier_editions)
    demande, numeros = preparer_demande(articles, par_flux, titre, periode_texte, precedente)
    print(f"[{r.nom}] {titre} — période {periode_texte} — {len(articles)} articles")

    if args.prompt:
        Path(args.prompt).write_text(demande, encoding="utf-8")
        print(f"Demande écrite dans {args.prompt} : {len(numeros)} articles, {len(demande)} caractères "
              f"(≈ {len(demande) // 3500} k tokens)")
        return

    mode, modele, consommation, avertissement = "ia", None, None, None
    infos = accroche = None
    try:
        if args.reponse:
            donnees = json.loads(Path(args.reponse).read_text(encoding="utf-8"))
            modele = donnees.get("_modele", "réponse importée")
            infos, accroche = infos_depuis_ia(donnees, numeros, articles, liens)
        elif args.sans_ia:
            pass
        elif config.env("GEMINI_API_KEY"):
            print(f"Envoi de {len(numeros)} articles à Gemini (offre gratuite)…")
            donnees, modele, consommation = appeler_gemini(demande, config.env("GEMINI_API_KEY"),
                                                           r.consignes, schema(r.themes))
            infos, accroche = infos_depuis_ia(donnees, numeros, articles, liens)
            print(f"Réponse de {modele} : {consommation}")
        elif config.env("ANTHROPIC_API_KEY"):
            print(f"Envoi de {len(numeros)} articles à {config.MODELE} (effort {config.EFFORT})…")
            donnees, modele, consommation = appeler_claude(demande, r.consignes, schema(r.themes))
            infos, accroche = infos_depuis_ia(donnees, numeros, articles, liens)
            print(f"Réponse de {modele} : {consommation}")
        else:
            avertissement = "Aucune clé d'IA n'est configurée : les résumés rédigés par l'IA ne sont pas disponibles."
    except ErreurIA as e:
        print(f"⚠ IA indisponible : {e}")
        avertissement = f"L'IA n'a pas pu rédiger cette édition ({e})."

    if infos is None:
        mode, modele = "simple", None
        infos, accroche = infos_mode_simple(articles, liens, par_flux, r.preference_fr)

    edition = {
        "version": 1,
        "rubrique": r.cle,
        "date": paris.date().isoformat(),
        "titre": titre,
        "jour": JOURS[paris.weekday()],
        "speciale": not jour_edition,
        "periode": {"debut": iso(debut), "fin": iso(fin), "texte": periode_texte},
        "generee_le": iso(t),
        "mode": mode,
        "modele": modele,
        "accroche": accroche,
        "avertissement": avertissement,
        "stats": {
            "articles": len(articles),
            "medias": len({a["media"] for a in articles}),
            "envoyes_ia": len(numeros) if mode == "ia" else 0,
        },
        "infos": infos,
    }
    chemin = ecrire_edition(edition, sources, r.dossier_editions)
    print(f"✓ {chemin.parent.name}/{chemin.name} (mode {mode}, {len(infos)} infos)")
    for info in infos:
        print(f"  {info['rang']:>2}. [{info['categorie']}] {info['titre']}")


def rubrique(a: dict, par_flux: dict) -> str:
    flux = [par_flux[f] for f in a.get("flux", []) if f in par_flux]
    sections = [f["rubrique"] for f in flux if not f.get("une")] or [f["rubrique"] for f in flux]
    return sections[0] if sections else ""


def entete(a: dict, par_flux: dict) -> str:
    parties = [a["media"], rubrique(a, par_flux), date_courte(a_paris(lire_iso(a["publie"])))]
    if a.get("une"):
        parties.append(f"une ×{a['une']}")
    if a.get("_couverture"):
        parties.append(f"≈{a['_couverture']} médias")
    return " · ".join(p for p in parties if p)


def preparer_demande(articles, par_flux, titre, periode_texte, precedente):
    """Texte envoyé à Claude et correspondance numéro → article."""
    total = config.NB_ARTICLES_AVEC_CHAPO + config.NB_ARTICLES_TITRE_SEUL
    plafond = max(40, int(0.18 * total))      # pas plus de 18 % des articles pour un même média
    par_media = Counter()
    choisis = []
    for i in classement.par_importance(articles):
        a = articles[i]
        if par_media[a["media"]] >= plafond:
            continue
        par_media[a["media"]] += 1
        choisis.append(a)
        if len(choisis) >= total:
            break
    avec_chapo = choisis[:config.NB_ARTICLES_AVEC_CHAPO]
    titre_seul = choisis[config.NB_ARTICLES_AVEC_CHAPO:]

    lignes = [f"Édition : {titre}", f"Période couverte : {periode_texte} (heure de Paris).", ""]
    if precedente:
        lignes.append(f"Sujets de l'édition précédente ({precedente['titre']}) :")
        lignes += [f"- {info['titre']}" for info in precedente.get("infos", [])]
    else:
        lignes.append("Pas d'édition précédente.")
    lignes += [
        "",
        f"Articles de la période : {len(articles)} collectés ; voici les {len(choisis)} plus mis en avant, "
        "classés par importance estimée.",
        "Indices : « une ×N » = vu N fois en page d'accueil du média lors des relevés (un relevé toutes les 4 h) ; "
        "« ≈N médias » = nombre estimé d'autres médias traitant le même sujet.",
        "",
        "=== Articles avec chapô ===",
    ]
    numeros = {}
    for n, a in enumerate(avec_chapo, 1):
        numeros[n] = a
        lignes.append(f"[{n}] {entete(a, par_flux)}")
        lignes.append(a["titre"])
        if a.get("chapo"):
            lignes.append(nettoyer(a["chapo"], 240))
        lignes.append("")
    if titre_seul:
        lignes.append("=== Autres articles (titre seul) ===")
        for n, a in enumerate(titre_seul, len(avec_chapo) + 1):
            numeros[n] = a
            lignes.append(f"[{n}] {entete(a, par_flux)} — {a['titre']}")
    return "\n".join(lignes), numeros


def fiche_source(a: dict) -> dict:
    return {"media": a["media"], "titre": a["titre"], "url": a["url"], "langue": a["langue"], "publie": a["publie"]}


def nombre_de_medias(membres: list[dict], articles: list[dict], liens: list[dict]) -> int:
    """Médias qui ont traité le sujet : ceux des articles cités et de leurs voisins proches."""
    medias = set()
    for a in membres:
        medias.add(a["media"])
        medias.update(articles[j]["media"] for j in liens[a["_index"]])
    return len(medias)


def infos_depuis_ia(donnees: dict, numeros: dict, articles: list[dict], liens: list[dict]):
    infos = []
    for brute in donnees.get("infos", [])[:config.NB_INFOS]:
        cites, deja = [], set()
        for n in brute.get("sources", []):
            a = numeros.get(n) if isinstance(n, int) else None
            if a and a["id"] not in deja:
                deja.add(a["id"])
                cites.append(a)
        notion = brute.get("notion") or {}
        terme = (notion.get("terme") or "").strip()
        definition = (notion.get("definition") or "").strip()
        infos.append({
            "rang": len(infos) + 1,
            "categorie": brute.get("categorie") or "International",
            "theme": brute.get("theme") or "",
            "titre": (brute.get("titre") or "").strip(),
            "resume": (brute.get("resume") or "").strip(),
            "pourquoi": (brute.get("pourquoi") or "").strip(),
            "a_retenir": [x.strip() for x in brute.get("a_retenir", []) if x.strip()][:4],
            "notion": {"terme": terme, "definition": definition} if terme and definition else None,
            "nb_medias": nombre_de_medias(cites, articles, liens) if cites else 0,
            "sources": [fiche_source(a) for a in cites[:5]],
        })
    if len(infos) < 6:
        raise ErreurIA(f"réponse incomplète ({len(infos)} informations)")
    return infos, (donnees.get("accroche") or "").strip()


def categorie_simple(membres: list[dict], par_flux: dict) -> str:
    france = monde = 0.0
    for a in membres:
        zones = {par_flux[f]["zone"] for f in a.get("flux", []) if f in par_flux}
        if "monde" in zones:
            monde += 1
        elif "france" in zones:
            france += 1
        elif ETRANGER & set(classement.mots(f"{a['titre']} {a.get('chapo', '')}")):
            monde += 0.5
        else:
            france += 0.5
    return "France" if france > monde else "International"


def infos_mode_simple(articles: list[dict], liens: list[dict], par_flux: dict, preference: list[str]):
    """Sans IA : les sujets repris par le plus de médias, présentés avec le titre et le chapô d'un article français."""
    choix = {"France": [], "International": []}
    reserve = []
    for score, indices in classement.sujets(articles, liens):
        membres = [articles[j] for j in indices]
        francais = sorted((a for a in membres if a["langue"] == "fr"),
                          key=lambda a: (preference.index(a["media"]) if a["media"] in preference else 99,
                                         -a.get("une", 0)))
        if not francais:
            continue                                   # pas de texte en français à afficher
        principal = next((a for a in francais if a.get("chapo")), francais[0])
        sources, medias = [], set()
        for a in [principal, *sorted(membres, key=lambda a: (a["langue"] != "fr", -a.get("une", 0)))]:
            if a["media"] not in medias:
                medias.add(a["media"])
                sources.append(fiche_source(a))
        categorie = categorie_simple(membres, par_flux)
        info = {
            "categorie": categorie, "theme": "", "titre": principal["titre"],
            "resume": principal.get("chapo", ""), "pourquoi": "", "a_retenir": [], "notion": None,
            "nb_medias": len(medias), "sources": sources[:5], "_score": score,
        }
        (choix[categorie] if len(choix[categorie]) < 5 else reserve).append(info)
        if len(choix["France"]) >= 5 and len(choix["International"]) >= 5:
            break
    infos = choix["France"] + choix["International"]
    infos += reserve[:config.NB_INFOS - len(infos)]
    infos.sort(key=lambda x: -x["_score"])
    for rang, info in enumerate(infos, 1):
        info["rang"] = rang
        del info["_score"]
    return infos, "Les sujets les plus repris par les médias pendant la période, sélectionnés automatiquement."


def deja_redigee(date_du_jour: str, dossier: Path) -> bool:
    """Vrai si l'édition de ce jour existe et a été rédigée par l'IA (pas en mode simple)."""
    index = dossier / "index.json"
    if not index.exists():
        return False
    editions = json.loads(index.read_text(encoding="utf-8")).get("editions", [])
    return any(e.get("date") == date_du_jour and e.get("mode") == "ia" for e in editions)


def edition_precedente(date_du_jour: str, dossier: Path = config.DOSSIER_EDITIONS) -> dict | None:
    index = dossier / "index.json"
    if not index.exists():
        return None
    for e in json.loads(index.read_text(encoding="utf-8")).get("editions", []):
        fichier = dossier / e["fichier"]
        if e["date"] < date_du_jour and fichier.exists():
            return json.loads(fichier.read_text(encoding="utf-8"))
    return None


def ecrire_edition(edition: dict, sources: list[dict], dossier: Path = config.DOSSIER_EDITIONS) -> Path:
    dossier.mkdir(parents=True, exist_ok=True)
    chemin = dossier / f"{edition['date']}.json"
    chemin.write_text(json.dumps(edition, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")

    fichier_index = dossier / "index.json"
    index = json.loads(fichier_index.read_text(encoding="utf-8")) if fichier_index.exists() else {}
    editions = [e for e in index.get("editions", []) if e.get("date") != edition["date"]]
    editions.append({
        "date": edition["date"], "fichier": chemin.name, "titre": edition["titre"],
        "speciale": edition["speciale"], "accroche": edition["accroche"], "mode": edition["mode"],
        "nb_infos": len(edition["infos"]), "generee_le": edition["generee_le"],
    })
    editions.sort(key=lambda e: e["date"], reverse=True)
    medias = list(dict.fromkeys((s["media"], s["langue"]) for s in sources))
    index = {
        "maj": edition["generee_le"],
        "medias": [{"nom": nom, "langue": langue} for nom, langue in medias],
        "editions": editions,
    }
    fichier_index.write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return chemin
