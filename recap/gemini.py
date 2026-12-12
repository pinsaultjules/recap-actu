"""Synthèse par Google Gemini (offre gratuite, sans carte bancaire).

Une clé créée dans Google AI Studio sans compte de facturation reste sur l'offre gratuite :
elle ne peut rien coûter. Si un modèle n'est pas disponible gratuitement (quota épuisé, modèle
retiré), on essaie le suivant de la liste ; si aucun ne répond, l'édition passe en mode simple.
"""
import json
import time
import urllib.error
import urllib.request

from . import config
from .ia import CONSIGNES, SCHEMA, ErreurIA

ADRESSE = "https://generativelanguage.googleapis.com/v1beta/models/{modele}:generateContent"

# Du plus soigné au plus léger. La variable GEMINI_MODEL permet d'imposer un modèle.
MODELES = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash"]
PAUSES = [60, 180, 300]          # attente entre deux tours de la liste quand tout est saturé (secondes)


def _requete(modele: str, cle: str, corps: dict) -> dict:
    requete = urllib.request.Request(
        ADRESSE.format(modele=modele),
        data=json.dumps(corps).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": cle},
        method="POST",
    )
    with urllib.request.urlopen(requete, timeout=240) as reponse:
        return json.loads(reponse.read().decode("utf-8"))


def _detail_erreur(e: urllib.error.HTTPError) -> tuple[str, bool]:
    """(message, clé invalide ?) d'après la réponse d'erreur de Google."""
    try:
        erreur = json.loads(e.read().decode("utf-8")).get("error", {})
    except (ValueError, AttributeError):
        return "", False
    raisons = {d.get("reason") for d in erreur.get("details", []) if isinstance(d, dict)}
    message = str(erreur.get("message", ""))
    return message[:200], "API_KEY_INVALID" in raisons or "API key not valid" in message


def _lire_reponse(donnees: dict) -> dict:
    blocage = (donnees.get("promptFeedback") or {}).get("blockReason")
    if blocage:
        raise ErreurIA(f"demande bloquée par Gemini ({blocage})")
    candidats = donnees.get("candidates") or []
    if not candidats:
        raise ErreurIA("réponse vide de Gemini")
    fin = candidats[0].get("finishReason", "STOP")
    if fin == "MAX_TOKENS":
        raise ErreurIA("réponse tronquée (limite de longueur atteinte)")
    if fin not in ("STOP", "FINISH_REASON_UNSPECIFIED"):
        raise ErreurIA(f"Gemini a interrompu sa réponse ({fin})")
    morceaux = (candidats[0].get("content") or {}).get("parts") or []
    texte = "".join(p.get("text", "") for p in morceaux if not p.get("thought"))
    texte = texte.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        return json.loads(texte)
    except json.JSONDecodeError as e:
        raise ErreurIA("réponse illisible (JSON invalide)") from e


def _essayer(modele: str, cle: str, consignes: str, schema_reponse: dict, demande: str):
    """Un essai sur un modèle. Renvoie (résultat, consommation) ou lève ErreurIA (CleRefusee si la clé est mauvaise)."""
    corps = {
        "systemInstruction": {"parts": [{"text": consignes}]},
        "contents": [{"role": "user", "parts": [{"text": demande}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseJsonSchema": schema_reponse,
            "maxOutputTokens": 32768,
        },
    }
    for essai in ("avec schéma", "sans schéma"):
        try:
            donnees = _requete(modele, cle, corps)
            resultat = _lire_reponse(donnees)
            usage = donnees.get("usageMetadata") or {}
            return resultat, {"entree": usage.get("promptTokenCount"), "sortie": usage.get("candidatesTokenCount")}
        except urllib.error.HTTPError as e:
            detail, cle_invalide = _detail_erreur(e)
            if e.code in (401, 403) or cle_invalide:
                raise CleRefusee("clé Gemini refusée : vérifiez le secret GEMINI_API_KEY") from e
            if e.code == 400 and essai == "avec schéma":
                # Certains modèles refusent une partie du schéma : on réessaie en JSON simple,
                # la réponse est de toute façon vérifiée ensuite.
                del corps["generationConfig"]["responseJsonSchema"]
                continue
            raise ErreurIA(f"{modele} : HTTP {e.code} {detail}".strip()) from e
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise ErreurIA(f"{modele} : réseau ({e})") from e
        except ErreurIA as e:
            raise ErreurIA(f"{modele} : {e}") from e
    raise ErreurIA(f"{modele} : schéma refusé")


class CleRefusee(ErreurIA):
    """Inutile de réessayer : la clé est mauvaise."""


def appeler_gemini(demande: str, cle: str, consignes: str = CONSIGNES, schema_reponse: dict = SCHEMA):
    """Renvoie (données JSON, modèle utilisé, consommation), comme appeler_claude.

    Les modèles gratuits sont parfois saturés (« high demand », HTTP 503) pendant quelques minutes :
    on fait plusieurs tours de la liste en attendant de plus en plus longtemps entre deux tours,
    dans la limite de GEMINI_DUREE_MAX secondes (15 minutes par défaut).
    """
    modeles = [config.env("GEMINI_MODEL")] if config.env("GEMINI_MODEL") else MODELES
    fin = time.monotonic() + float(config.env("GEMINI_DUREE_MAX", "900"))
    erreurs = []
    for tour, pause in enumerate(PAUSES + [None], 1):
        for modele in modeles:
            if time.monotonic() > fin - 60:
                break
            try:
                resultat, consommation = _essayer(modele, cle, consignes, schema_reponse, demande)
                return resultat, modele, consommation
            except CleRefusee:
                raise
            except ErreurIA as e:
                erreurs.append(str(e))
                print(f"  ⚠ tour {tour} — {e}")
        if pause is None or time.monotonic() + pause > fin - 60:
            break
        print(f"  … Gemini indisponible, nouvel essai dans {pause} s")
        time.sleep(pause)
    dernieres = " ; ".join(erreurs[-len(modeles):])
    raise ErreurIA(f"aucun modèle Gemini gratuit n'a répondu après {tour} tour(s) ({dernieres[:300]})")
