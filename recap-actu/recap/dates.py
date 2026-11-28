"""Dates : heure de Paris (sans dépendance externe) et calcul de la période couverte."""
from datetime import datetime, timedelta, timezone

UTC = timezone.utc
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
JOURS_COURTS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]

JOURS_EDITION = (1, 3)    # mardi et jeudi (lundi = 0)
HEURE_CRENEAU_UTC = 4     # le créneau de chaque édition commence à 4 h UTC (5 h ou 6 h à Paris)


def maintenant() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def iso(dt: datetime) -> str:
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def lire_iso(texte: str) -> datetime:
    dt = datetime.fromisoformat(texte.replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def _dernier_dimanche(annee: int, mois: int) -> datetime:
    if mois == 12:
        fin = datetime(annee, 12, 31, tzinfo=UTC)
    else:
        fin = datetime(annee, mois + 1, 1, tzinfo=UTC) - timedelta(days=1)
    return fin - timedelta(days=(fin.weekday() - 6) % 7)


def decalage_paris(dt: datetime) -> timedelta:
    """UTC+2 entre le dernier dimanche de mars et le dernier dimanche d'octobre (1 h UTC), sinon UTC+1."""
    debut_ete = _dernier_dimanche(dt.year, 3).replace(hour=1)
    fin_ete = _dernier_dimanche(dt.year, 10).replace(hour=1)
    return timedelta(hours=2) if debut_ete <= dt.astimezone(UTC) < fin_ete else timedelta(hours=1)


def a_paris(dt: datetime) -> datetime:
    decalage = decalage_paris(dt)
    return dt.astimezone(timezone(decalage))


def date_longue(dt: datetime) -> str:
    """« mardi 1er décembre 2026 » (dt déjà à l'heure de Paris)."""
    jour = "1er" if dt.day == 1 else str(dt.day)
    return f"{JOURS[dt.weekday()]} {jour} {MOIS[dt.month - 1]} {dt.year}"


def date_moyenne(dt: datetime) -> str:
    """« jeudi 26 novembre à 5 h » (dt déjà à l'heure de Paris)."""
    jour = "1er" if dt.day == 1 else str(dt.day)
    return f"{JOURS[dt.weekday()]} {jour} {MOIS[dt.month - 1]} à {dt.hour} h"


def date_courte(dt: datetime) -> str:
    """« jeu. 26/11 18h » (dt déjà à l'heure de Paris)."""
    return f"{JOURS_COURTS[dt.weekday()]} {dt.day:02d}/{dt.month:02d} {dt.hour}h"


def creneau_precedent(t: datetime) -> datetime:
    """Dernier créneau d'édition (mardi ou jeudi, 4 h UTC) antérieur ou égal à t."""
    d = t.astimezone(UTC).replace(hour=HEURE_CRENEAU_UTC, minute=0, second=0, microsecond=0)
    if d > t:
        d -= timedelta(days=1)
    while d.weekday() not in JOURS_EDITION:
        d -= timedelta(days=1)
    return d


def periode_edition(t: datetime) -> tuple[datetime, datetime]:
    """Période couverte par une édition générée à l'instant t.

    Édition du mardi : du jeudi précédent au mardi. Édition du jeudi : du mardi au jeudi.
    Si on lance une édition à la main plus de 30 h après le dernier créneau (un samedi par
    exemple), elle couvre la période depuis ce dernier créneau.
    """
    dernier = creneau_precedent(t)
    if t - dernier < timedelta(hours=30):
        debut = creneau_precedent(dernier - timedelta(seconds=1))
    else:
        debut = dernier
    return debut, t
