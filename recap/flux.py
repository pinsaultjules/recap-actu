"""Téléchargement et lecture des flux RSS / Atom (bibliothèque standard uniquement)."""
import concurrent.futures as cf
import email.utils
import gzip
import hashlib
import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

from . import config
from .dates import UTC

TAILLE_MAX = 5_000_000
BALISE = re.compile(r"<[^>]+>")
ESPACES = re.compile(r"\s+")
FIN_PARASITE = re.compile(r"\s*(Continue reading|Lire la suite|Read more)\W*$", re.IGNORECASE)
CARACTERES_INVALIDES = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
CARACTERES_INVISIBLES = re.compile(r"[­​-‏⁠﻿]")


def charger_sources(fichier=config.FICHIER_SOURCES) -> list[dict]:
    with open(fichier, encoding="utf-8") as f:
        sources = json.load(f)["sources"]
    return [s for s in sources if s.get("actif", True)]


def nettoyer(texte: str, limite: int = 0) -> str:
    """Retire le HTML et les espaces superflus ; coupe proprement à « limite » caractères."""
    if not texte:
        return ""
    t = html.unescape(texte)
    t = BALISE.sub(" ", t)
    t = html.unescape(t)
    t = CARACTERES_INVISIBLES.sub("", t)
    t = ESPACES.sub(" ", t).strip()
    t = FIN_PARASITE.sub("", t).strip()
    if limite and len(t) > limite:
        t = t[:limite].rsplit(" ", 1)[0].rstrip(",;:—–-") + "…"
    return t


def lire_date(texte: str | None) -> datetime | None:
    if not texte:
        return None
    texte = texte.strip()
    try:
        d = email.utils.parsedate_to_datetime(texte)
    except (TypeError, ValueError, IndexError):
        try:
            d = datetime.fromisoformat(texte.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=UTC)
    return d.astimezone(UTC)


PARAMETRES_DE_SUIVI = re.compile(r"^(utm_.*|at_.*|xtor|maca|traffic_source|cmp|ref|src|ns_.*|partner|origin|from)$", re.IGNORECASE)


def nettoyer_url(url: str) -> str:
    """Retire les paramètres de suivi publicitaire (utm_…, xtor…) d'un lien."""
    parties = urllib.parse.urlsplit(url.strip())
    requete = [(k, v) for k, v in urllib.parse.parse_qsl(parties.query, keep_blank_values=True)
               if not PARAMETRES_DE_SUIVI.match(k)]
    return urllib.parse.urlunsplit((parties.scheme or "https", parties.netloc, parties.path,
                                    urllib.parse.urlencode(requete), ""))


def normaliser_url(url: str) -> str:
    parties = urllib.parse.urlsplit(url.strip())
    chemin = parties.path.rstrip("/") or "/"
    return urllib.parse.urlunsplit(("https", parties.netloc.lower(), chemin, "", ""))


def identifiant(url: str) -> str:
    return hashlib.sha1(normaliser_url(url).encode("utf-8")).hexdigest()[:12]


def _nom(balise) -> str:
    return balise.rsplit("}", 1)[-1] if isinstance(balise, str) else ""


def _texte(el) -> str:
    return "".join(el.itertext())


def analyser(donnees: bytes) -> list[dict]:
    """Extrait titre, lien, chapô et date de chaque article (RSS 2.0, RSS 1.0/RDF ou Atom)."""
    try:
        racine = ET.fromstring(donnees)
    except ET.ParseError:
        texte = CARACTERES_INVALIDES.sub("", donnees.decode("utf-8", "replace")).lstrip("﻿ \r\n\t")
        racine = ET.fromstring(texte.encode("utf-8"))

    articles = []
    for el in racine.iter():
        if _nom(el.tag) not in ("item", "entry"):
            continue
        titre = lien = guid = chapo = contenu = date = ""
        for enfant in el:
            n = _nom(enfant.tag)
            if n == "title":
                titre = _texte(enfant)
            elif n == "link":
                href = enfant.get("href")
                if href:
                    if enfant.get("rel", "alternate") == "alternate" and not lien:
                        lien = href
                elif (enfant.text or "").strip() and not lien:
                    lien = enfant.text.strip()
            elif n == "guid" and (enfant.text or "").startswith("http"):
                guid = enfant.text.strip()
            elif n in ("description", "summary") and not chapo:
                chapo = _texte(enfant)
            elif n in ("encoded", "content") and not contenu:
                contenu = _texte(enfant)
            elif n in ("pubDate", "date", "published", "updated", "issued") and not date:
                date = enfant.text or ""
        lien = lien or guid
        titre = nettoyer(titre, 300)
        if not titre or not lien.startswith("http"):
            continue
        articles.append({
            "titre": titre,
            "url": nettoyer_url(lien),
            "chapo": nettoyer(chapo or contenu, 300),
            "publie": lire_date(date),
        })
    return articles


def telecharger(url: str) -> bytes:
    requete = urllib.request.Request(url, headers={
        "User-Agent": config.USER_AGENT,
        "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
    })
    with urllib.request.urlopen(requete, timeout=25) as reponse:
        donnees = reponse.read(TAILLE_MAX)
        if reponse.headers.get("Content-Encoding", "").lower() == "gzip":
            donnees = gzip.decompress(donnees)
    return donnees


def _recuperer(source: dict):
    try:
        return source, analyser(telecharger(source["url"])), None
    except urllib.error.HTTPError as e:
        return source, [], f"HTTP {e.code}"
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return source, [], f"réseau : {e}"
    except ET.ParseError as e:
        return source, [], f"flux illisible : {e}"


def recuperer_tous(sources: list[dict]):
    """Télécharge tous les flux en parallèle (une seule fois par adresse). Renvoie [(source, articles, erreur)]."""
    adresses = list(dict.fromkeys(s["url"] for s in sources))
    with cf.ThreadPoolExecutor(max_workers=8) as pool:
        resultats = dict(zip(adresses, pool.map(lambda url: _recuperer({"url": url})[1:], adresses)))
    return [(s, *resultats[s["url"]]) for s in sources]
