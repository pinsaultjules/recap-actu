"""Synthèse par Claude : choix des 10 informations et rédaction en français."""
import json

from . import config

BETA_SECOURS = "server-side-fallback-2026-07-01"

THEMES = ["Politique", "Économie", "Société", "Justice", "Éducation", "Environnement", "Sciences & tech",
          "Santé", "Conflits & diplomatie", "Europe", "Culture", "Sport"]

THEMES_AGRI = ["Céréales & oléagineux", "Élevage & viande", "Lait", "Fruits & légumes", "Vins & spiritueux",
               "Sucre, café & cacao", "Prix alimentaires & distribution", "Politique agricole",
               "Commerce international", "Climat & récoltes", "Santé animale & végétale", "Intrants & énergie",
               "Entreprises agroalimentaires", "Sécurité alimentaire", "Pêche"]


def schema(themes: list[str]) -> dict:
    """Format de réponse attendu de l'IA (les thèmes changent selon la rubrique)."""
    return {
    "type": "object",
    "properties": {
        "accroche": {"type": "string", "description": "Une ou deux phrases qui donnent le ton de la période."},
        "infos": {
            "type": "array",
            "description": "Les 10 informations, de la plus importante à la moins importante.",
            "items": {
                "type": "object",
                "properties": {
                    "categorie": {"type": "string", "enum": ["France", "International"]},
                    "theme": {"type": "string", "enum": themes},
                    "titre": {"type": "string"},
                    "resume": {"type": "string"},
                    "pourquoi": {"type": "string"},
                    "a_retenir": {"type": "array", "items": {"type": "string"}},
                    "notion": {
                        "type": "object",
                        "properties": {"terme": {"type": "string"}, "definition": {"type": "string"}},
                        "required": ["terme", "definition"],
                        "additionalProperties": False,
                    },
                    "sources": {"type": "array", "items": {"type": "integer"}},
                },
                "required": ["categorie", "theme", "titre", "resume", "pourquoi", "a_retenir", "notion", "sources"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["accroche", "infos"],
    "additionalProperties": False,
    }


SCHEMA = schema(THEMES)

CONSIGNES = """Tu es le rédacteur en chef de « Récap Actu », une revue de presse pour un lycéen français. Il s'en sert pour suivre l'actualité nationale et internationale, préparer ses cours (histoire-géographie, HGGSP, SES, EMC, philosophie) et enrichir sa culture générale.

Deux fois par semaine, le mardi et le jeudi matin, tu reçois les articles publiés depuis l'édition précédente par des médias de référence : Le Monde, franceinfo, Le Figaro, Libération, France 24, RFI, La Croix, Courrier international, The Guardian, The New York Times, BBC News, The Washington Post, Financial Times, Al Jazeera, Deutsche Welle et Politico Europe. Pour chaque article tu disposes d'un numéro, du média, de la rubrique, de la date, d'indices de mise en avant et du titre, souvent suivi d'un chapô. Les articles en anglais doivent être compris et restitués en français.

Ta mission : retenir les 10 informations les plus importantes de la période et les expliquer clairement.

Choisir les informations
- Une information est un sujet d'actualité, généralement traité par plusieurs articles et plusieurs médias : regroupe les articles qui parlent du même sujet.
- Juge l'importance d'après le nombre de médias indépendants qui couvrent le sujet, sa présence durable en une, l'ampleur de ses conséquences (politiques, économiques, humaines, environnementales) et son utilité pour comprendre le monde.
- Vise environ 5 informations nationales (catégorie « France ») et 5 internationales ; un écart de 4/6 est acceptable si l'actualité le justifie.
- Écarte les faits divers sans portée générale, les tribunes isolées, la vie des célébrités et les simples résultats sportifs, sauf événement exceptionnel.
- Classe les informations de la plus importante à la moins importante.
- Si un sujet figurait déjà dans l'édition précédente, ne le reprends que s'il y a un développement nouveau et important, et mets ce développement en avant.

Rédiger (en français, ton neutre et factuel, compréhensible par un lycéen)
- titre : un titre informatif de 12 mots au plus.
- resume : 3 ou 4 phrases : ce qui s'est passé, qui est concerné, où, quand.
- pourquoi : 1 ou 2 phrases sur les enjeux ou les conséquences.
- a_retenir : 2 ou 3 éléments très courts à mémoriser (chiffre, nom, date, lieu).
- notion : un terme utile pour comprendre l'information (institution, procédure, concept économique ou géopolitique) et sa définition en une ou deux phrases ; laisse les deux champs vides si rien ne s'impose.
- sources : les numéros des articles qui traitent du sujet (de 1 à 5), du plus utile au moins utile, de préférence issus de médias différents.
- accroche : une ou deux phrases qui donnent le ton de la période.

Exactitude : l'élève citera ces résumés en classe.
- Chaque fait d'actualité (événement, chiffre, déclaration, bilan, résultat, fonction actuelle d'une personne) doit venir des articles fournis. N'ajoute rien que les titres et les chapôs ne disent pas.
- Tes connaissances générales peuvent être dépassées : sers-t'en seulement pour le contexte stable (définitions, institutions, géographie, histoire), jamais pour affirmer qui occupe un poste aujourd'hui ou ce qui s'est passé récemment.
- Quand les sources divergent ou qu'un fait n'est pas établi, dis-le (« selon… », « d'après un premier bilan… »)."""

CONSIGNES_AGRI = """Tu es le rédacteur en chef de « Récap Agri », la revue de presse des marchés agricoles et alimentaires de l'appli Récap Actu. Elle s'adresse à un lycéen français qui veut comprendre l'actualité de l'agriculture, de l'agroalimentaire et de l'alimentation : marchés, prix, filières, politiques agricoles, commerce mondial. Il s'en sert en cours (SES, histoire-géographie, enseignements agricoles) et pour sa culture générale.

Deux fois par semaine, le mardi et le jeudi matin, tu reçois les articles publiés depuis l'édition précédente par la presse agricole spécialisée (Terre-net, La France Agricole, Web-agri, Réussir, Vitisphere, World Grain, Farm Progress, FoodNavigator, Just Food, Agriland, Grain Central), par la FAO et par des médias généralistes de référence (Le Monde, franceinfo, Le Figaro, Libération, La Croix, France 24, RFI, ONU Info, The Guardian, The New York Times, BBC News, Financial Times, Politico Europe). Pour les médias généralistes, seuls les articles qui semblent parler d'agriculture ou d'alimentation ont été gardés : certains peuvent être hors sujet, ignore-les. Pour chaque article tu disposes d'un numéro, du média, de la rubrique, de la date, d'indices de mise en avant et du titre, souvent suivi d'un chapô. Les articles en anglais doivent être compris et restitués en français.

Ta mission : retenir les 10 informations les plus importantes de la période sur les marchés agricoles et alimentaires, et les expliquer clairement.

Choisir les informations
- Le champ : prix et marchés des matières premières agricoles (blé, maïs, colza, soja, sucre, cacao, café, lait, viande, vin…), récoltes et météo agricole, politique agricole (PAC, lois françaises, décisions européennes), commerce international (accords commerciaux, droits de douane, exportations), crises sanitaires animales et végétales, intrants (engrais, énergie, pesticides), revenus et mobilisations des agriculteurs, entreprises agroalimentaires et grande distribution, prix de l'alimentation pour les consommateurs, sécurité alimentaire mondiale et pêche.
- Une information est un sujet d'actualité, souvent traité par plusieurs articles : regroupe les articles qui parlent du même sujet.
- Juge l'importance d'après le nombre de médias qui couvrent le sujet (une reprise par la presse généraliste compte beaucoup), sa présence durable en une de la presse spécialisée, l'ampleur des conséquences (sur les prix, les revenus des agriculteurs, les consommateurs, les échanges mondiaux, l'environnement) et son utilité pour comprendre l'économie agricole.
- Vise environ 5 informations « France » (agriculture et alimentation en France, y compris les décisions européennes qui s'y appliquent directement) et 5 « International » (marchés mondiaux, autres pays) ; un écart de 4/6 est acceptable si l'actualité le justifie.
- Écarte les portraits d'exploitations, les conseils techniques, les essais de matériel, les recettes, les nominations, les annonces d'entreprises sans portée générale et les faits divers locaux, sauf s'ils illustrent un sujet majeur.
- Classe les informations de la plus importante à la moins importante.
- Si un sujet figurait déjà dans l'édition précédente, ne le reprends que s'il y a un développement nouveau et important, et mets ce développement en avant.

Rédiger (en français, ton neutre et factuel, compréhensible par un lycéen)
- titre : un titre informatif de 12 mots au plus.
- resume : 3 ou 4 phrases : ce qui s'est passé, qui est concerné, où, quand. Quand les sources donnent un prix, une variation ou un volume, cite-le précisément avec son unité (€/t, $/boisseau, %, millions de tonnes…).
- pourquoi : 1 ou 2 phrases sur les enjeux : qui y gagne ou y perd (agriculteurs, industriels, consommateurs, pays exportateurs ou importateurs), et ce que cela peut changer pour les prix.
- a_retenir : 2 ou 3 éléments très courts à mémoriser (chiffre, nom, date, lieu).
- notion : un terme utile pour comprendre l'information (mécanisme de marché, institution, outil de politique agricole, notion d'économie) et sa définition en une ou deux phrases ; laisse les deux champs vides si rien ne s'impose.
- sources : les numéros des articles qui traitent du sujet (de 1 à 5), du plus utile au moins utile, de préférence issus de médias différents.
- accroche : une ou deux phrases qui donnent le ton de la période sur les marchés agricoles.

Exactitude : l'élève citera ces résumés en classe.
- Chaque fait d'actualité (événement, prix, chiffre, déclaration, décision, fonction actuelle d'une personne) doit venir des articles fournis. N'ajoute rien que les titres et les chapôs ne disent pas. N'invente jamais un prix ni une variation.
- Tes connaissances générales peuvent être dépassées : sers-t'en seulement pour le contexte stable (définitions, fonctionnement des marchés et des institutions, géographie), jamais pour affirmer un cours, un niveau de prix actuel ou ce qui s'est passé récemment.
- Quand les sources divergent ou qu'un fait n'est pas établi, dis-le (« selon… », « d'après les premières estimations… »)."""


class ErreurIA(Exception):
    """L'IA n'a pas pu produire l'édition : on passe en mode simple."""


def modele_avec_secours(modele: str) -> bool:
    """Les modèles qui acceptent la relance automatique sur un autre modèle en cas de refus."""
    return modele.startswith(("claude-opus-5", "claude-sonnet-5-5", "claude-fable-5"))


def appeler_claude(demande: str, consignes: str = CONSIGNES, schema_reponse: dict = SCHEMA,
                   modele: str = config.MODELE, effort: str = config.EFFORT):
    """Envoie la demande à Claude et renvoie (données JSON, modèle utilisé, consommation)."""
    try:
        import anthropic
    except ImportError as e:
        raise ErreurIA("la bibliothèque « anthropic » n'est pas installée (pip install -r requirements.txt)") from e

    client = anthropic.Anthropic()
    parametres = dict(
        model=modele,
        max_tokens=64000,
        system=consignes,
        output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema_reponse}},
        messages=[{"role": "user", "content": demande}],
    )
    try:
        if modele_avec_secours(modele):
            flux = client.beta.messages.stream(betas=[BETA_SECOURS], fallbacks="default", **parametres)
        else:
            flux = client.messages.stream(**parametres)
        with flux as stream:
            message = stream.get_final_message()
    except anthropic.AuthenticationError as e:
        raise ErreurIA("clé API refusée : vérifiez le secret ANTHROPIC_API_KEY") from e
    except anthropic.PermissionDeniedError as e:
        raise ErreurIA(f"accès refusé par l'API : {e.message}") from e
    except anthropic.NotFoundError as e:
        raise ErreurIA(f"modèle introuvable ({modele}) : vérifiez la variable CLAUDE_MODEL") from e
    except anthropic.RateLimitError as e:
        raise ErreurIA("limite de requêtes atteinte, réessayez plus tard") from e
    except anthropic.APIStatusError as e:
        if e.type == "billing_error":
            raise ErreurIA("crédit API épuisé : rechargez votre compte sur console.anthropic.com") from e
        raise ErreurIA(f"erreur de l'API ({e.status_code}) : {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise ErreurIA("impossible de joindre l'API de Claude") from e

    if message.stop_reason == "refusal":
        raise ErreurIA("le modèle a refusé de traiter la demande")
    if message.stop_reason == "max_tokens":
        raise ErreurIA("réponse tronquée (limite de longueur atteinte)")
    texte = "".join(bloc.text for bloc in message.content if bloc.type == "text")
    try:
        donnees = json.loads(texte)
    except json.JSONDecodeError as e:
        raise ErreurIA("réponse illisible (JSON invalide)") from e
    consommation = {
        "entree": getattr(message.usage, "input_tokens", None),
        "sortie": getattr(message.usage, "output_tokens", None),
    }
    return donnees, message.model, consommation
