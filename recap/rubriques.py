"""Les deux éditions de l'appli : l'actualité générale et les marchés agricoles et alimentaires.

Chaque rubrique a ses flux RSS, son stock de titres, ses éditions et ses consignes pour l'IA.
"""
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import config
from .ia import CONSIGNES, CONSIGNES_AGRI, THEMES, THEMES_AGRI

# Pour les flux généralistes de la rubrique agricole : on ne garde que les articles qui en parlent.
MOTS_AGRI = re.compile(
    r"(?i)\b(agri\w*|agro\w*|paysan\w*|[ée]lev(age|eur|euse)s?|exploitations? agricoles?|c[ée]r[ée]al\w*|bl[ée]s?"
    r"|maïs|orge|colza|soja|tournesol|ol[ée]agineu\w*|betteraves?|sucres?|sucri\w*|cacao|riz"
    r"|lait|laiti\w*|fromages?|beurre|viandes?|b(œ|oe)ufs?|bovins?|vaches?|porcs?|porcin\w*|volailles?|poulets?"
    r"|(œ|oe)ufs?|vins?|viti\w*|vignes?|vignerons?|vendanges?|moissons?|r[ée]coltes?|fruits et l[ée]gumes"
    r"|pommes? de terre|engrais|pesticides?|glyphosate|mercosur|fnsea|conf[ée]d[ée]ration paysanne"
    r"|coordination rurale|egalim|abattoirs?|chocolat\w*|huile d'olive|foie gras|cognac|champagne"
    r"|lactalis|danone|nestl[ée]|bigard|savencia|sodiaal|cargill|bunge|unilever"
    r"|alimentaires?|alimentation|inflation alimentaire|grande distribution"
    r"|famines?|faim|s[ée]curit[ée] alimentaire|grippe aviaire|peste porcine|dermatose nodulaire"
    r"|fi[èe]vre catarrhale|p[êe]che(s|urs?)?|aquaculture"
    r"|farm\w*|food|foods|crops?|grains?|wheat|maize|corn|barley|soy\w*|cocoa|coffee|sugar|dairy|milk"
    r"|cheese|beef|cattle|pork|poultry|wine\w*|vineyards?|fertili[sz]ers?|harvests?"
    r"|livestock|hunger|famine|bird flu|avian|swine fever|bluetongue|fisheries|fishing|fishermen"
    r"|commodit(y|ies) prices?)\b"
    r"|\bPAC\b|\bFAO\b")


@dataclass
class Rubrique:
    cle: str
    nom: str
    fichier_sources: Path
    dossier_titres: Path
    dossier_editions: Path
    consignes: str
    themes: list[str]
    preference_fr: list[str] = field(default_factory=list)   # médias préférés pour le texte en mode simple
    filtre: re.Pattern | None = None                          # pour les sources marquées « filtre »


RUBRIQUES = {
    "actu": Rubrique(
        cle="actu",
        nom="Actualité",
        fichier_sources=config.RACINE / "config" / "sources.json",
        dossier_titres=config.RACINE / "data" / "titres",
        dossier_editions=config.RACINE / "docs" / "editions",
        consignes=CONSIGNES,
        themes=THEMES,
        preference_fr=["Le Monde", "franceinfo", "France 24", "RFI", "Le Figaro", "Libération", "La Croix",
                       "Courrier international"],
    ),
    "agri": Rubrique(
        cle="agri",
        nom="Marchés agricoles",
        fichier_sources=config.RACINE / "config" / "sources-agri.json",
        dossier_titres=config.RACINE / "data" / "titres-agri",
        dossier_editions=config.RACINE / "docs" / "agri" / "editions",   # appli Récap Agri : docs/agri/
        consignes=CONSIGNES_AGRI,
        themes=THEMES_AGRI,
        preference_fr=["La France Agricole", "Terre-net", "Le Monde", "Web-agri", "Réussir", "franceinfo",
                       "Le Figaro", "France 24", "RFI", "Vitisphere"],
        filtre=MOTS_AGRI,
    ),
}
