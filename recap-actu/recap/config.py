"""Réglages communs. Les valeurs « env » peuvent être changées sans toucher au code
(variables du dépôt GitHub : Settings > Secrets and variables > Actions > Variables)."""
import os
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FICHIER_SOURCES = RACINE / "config" / "sources.json"
DOSSIER_TITRES = RACINE / "data" / "titres"        # titres collectés (un fichier par jour)
DOSSIER_EDITIONS = RACINE / "docs" / "editions"    # éditions lues par l'application

JOURS_CONSERVATION = 10      # on garde 10 jours de titres
AGE_MAX_ARTICLE_H = 72       # à la collecte, on ignore les articles de plus de 72 h
NB_INFOS = 10

# Nombre d'articles envoyés à Claude : les plus mis en avant avec leur chapô, puis d'autres avec le titre seul.
NB_ARTICLES_AVEC_CHAPO = 250
NB_ARTICLES_TITRE_SEUL = 350

USER_AGENT = "Mozilla/5.0 (compatible; RecapActu/1.0; lecteur RSS personnel)"


def env(nom: str, defaut: str = "") -> str:
    valeur = os.environ.get(nom, "").strip()
    return valeur or defaut


MODELE = env("CLAUDE_MODEL", "claude-opus-5-5")
EFFORT = env("CLAUDE_EFFORT", "high")   # low, medium, high, xhigh ou max
