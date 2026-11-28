"""Classement des articles : repère les sujets repris par plusieurs médias (y compris entre
français et anglais) et estime l'importance de chaque article et de chaque sujet."""
import math
import re
import unicodedata
from collections import Counter, defaultdict

SEUIL_SIMILARITE = 0.28   # deux articles au-dessus de ce score parlent probablement du même sujet
SEUIL_SUJET = 0.33        # seuil plus strict pour regrouper les articles en sujets (mode simple)

MOTS_VIDES = set("""
le la les un une des du de d l et ou en au aux a ce cet cette ces se sa son ses leur leurs lui elle ils elles
il on nous vous je tu me te qui que quoi dont ne pas plus moins tres par pour sur sous dans avec sans entre chez
vers apres avant depuis pendant contre selon comme mais donc car si est sont etre ont avoir fait faire ete sera
peut doit va vont deja encore aussi tout tous toute toutes autre autres meme ainsi alors quand lors notamment
fois ans jour jours annee semaine mois hier aujourd hui demain nouveau nouvelle nouveaux nouvelles premier
premiere grand grande petit petite cas face fin part partie suite cela ceci etc direct video videos images
photos infographie entretien analyse chronique editorial tribune podcast replay live reportage temoignage
quel quelle quels quelles pourquoi comment combien voici ceux celles celui celle chaque leurs nos vos notre votre
the an and or of to in on at for with without by from as is are was were be been being has have had do does did
will would can could should may might must not no it its this that these those there their they them he she his
her we our you your who whom which what when where why how than then so but if about into over after before
during between under against says said say amid up out more most also just year years week day days time first
last news latest update updates watch opinion explained know here now get gets got new how
""".split())

# Expressions de plusieurs mots ramenées à un seul mot commun aux deux langues.
EXPRESSIONS = [(re.compile(motif), remplacement) for motif, remplacement in [
    (r"\betats[ -]unis\b", " etatsunis "), (r"\bunited states\b", " etatsunis "), (r"\bu\.s\.(a\.)?", " etatsunis "),
    (r"\broyaume[ -]uni\b", " royaumeuni "), (r"\bunited kingdom\b", " royaumeuni "),
    (r"\bunion europeenne\b", " ue "), (r"\beuropean union\b", " ue "),
    (r"\bnations unies\b", " onu "), (r"\bunited nations\b", " onu "),
    (r"\bmaison blanche\b", " maisonblanche "), (r"\bwhite house\b", " maisonblanche "),
    (r"\bcessez[ -]le[ -]feu\b", " cessezlefeu "), (r"\bcease[ -]?fire\b", " cessezlefeu "),
    (r"\bpremiere? ministre\b", " premierministre "), (r"\bprime minister\b", " premierministre "),
    (r"\bdroits? de douane\b", " droitsdouane "), (r"\btariffs?\b", " droitsdouane "),
    (r"\bcoree du nord\b", " coreedunord "), (r"\bnorth korea\w*", " coreedunord "),
    (r"\bcoree du sud\b", " coreedusud "), (r"\bsouth korea\w*", " coreedusud "),
    (r"\barabie saoudite\b", " arabiesaoudite "), (r"\bsaudi arabia\b", " arabiesaoudite "),
    (r"\bmoyen[ -]orient\b", " moyenorient "), (r"\bmiddle east\b", " moyenorient "),
    (r"\btremblement de terre\b", " seisme "), (r"\bdetroit d.ormuz\b", " ormuz "), (r"\bstrait of hormuz\b", " ormuz "),
    (r"\bcour supreme\b", " coursupreme "), (r"\bsupreme court\b", " coursupreme "),
    (r"\bintelligence artificielle\b", " ia "), (r"\bartificial intelligence\b", " ia "),
    (r"\bvladimir poutine\b", " poutine "), (r"\bvladimir putin\b", " poutine "),
    (r"\bdonald trump\b", " trump "), (r"\bemmanuel macron\b", " macron "),
    (r"\bfar[ -]right\b", " extremedroite "), (r"\bextreme[ -]droite\b", " extremedroite "),
    (r"\bfar[ -]left\b", " extremegauche "), (r"\bextreme[ -]gauche\b", " extremegauche "),
    (r"\btop court\b", " coursupreme "), (r"\bhigh court\b", " coursupreme "),
    (r"\bcyber[ -]?(incident|attack|attacks)\b", " cyber "),
]]
SIGLES = [(re.compile(r"\bUS\b"), " etatsunis "), (re.compile(r"\bUK\b"), " royaumeuni "),
          (re.compile(r"\bEU\b"), " ue "), (re.compile(r"\bUN\b"), " onu "), (re.compile(r"\bAI\b"), " ia ")]

EQUIVALENTS: dict[str, str] = {}


def _equivalents(cible: str, *formes: str) -> None:
    for forme in formes:
        EQUIVALENTS[forme] = cible


for _ligne in """
russie: russia russian russians russe russes
ukraine: ukrainian ukrainians ukrainien ukrainienne ukrainiens ukrainiennes kyiv kiev
poutine: putin
zelensky: zelenskyy zelenski
chine: china chinese chinois chinoise chinoises
pekin: beijing
etatsunis: america american americans americain americaine americains americaines usa
royaumeuni: britain british britannique britanniques britons
londres: london
allemagne: germany german germans allemand allemande allemands allemandes
france: french francais francaise francaises
espagne: spain spanish espagnol espagnole espagnols espagnoles
italie: italy italian italien italienne italiens italiennes
israel: israeli israelis israelien israelienne israeliens israeliennes
palestine: palestinian palestinians palestinien palestinienne palestiniens palestiniennes
iran: iranian iranians iranien iranienne iraniens iraniennes
teheran: tehran
syrie: syria syrian syrians syrien syrienne syriens syriennes
liban: lebanon lebanese libanais libanaise libanaises
turquie: turkey turkish turc turque turcs turques turkiye
egypte: egypt egyptian egyptien egyptienne
inde: india indian indien indienne indiens
japon: japan japanese japonais japonaise
coree: korea korean coreen coreenne
taiwan: taiwanese taiwanais taiwanaise
afghanistan: afghan afghane afghans afghanes
soudan: sudan sudanese soudanais soudanaise
venezuela: venezuelan venezuelien venezuelienne
mexique: mexico mexican mexicain mexicaine
bresil: brazil brazilian bresilien bresilienne
canada: canadian canadien canadienne
pologne: poland polish polonais polonaise
groenland: greenland
danemark: denmark danish danois danoise
bruxelles: brussels
europe: european europeans europeen europeenne europeens europeennes
otan: nato
netanyahou: netanyahu
pentagone: pentagon
election: elections electoral electorale electorales
paix: peace
guerre: war wars
seisme: earthquake earthquakes quake
inondation: flood floods flooding inondations
ouragan: hurricane typhoon typhon cyclone
incendie: wildfire wildfires incendies
climat: climate climatique
retraite: pension pensions retraites
migration: migrants migrant immigration migratoire migratoires
parlement: parliament parliamentary parlementaire parlementaires
senat: senate senateur senateurs senator senators
explosion: blast explosions blasts
ecole: school schools ecoles
rougeole: measles
vaccin: vaccine vaccines vaccins vaccination
petrole: oil
ormuz: hormuz
gouvernement: government governments gouvernements
president: presidente presidential presidentielle
ministre: minister ministers ministres
manifestation: protest protests protesters manifestations manifestants
frappe: airstrike airstrikes frappes
otage: hostage hostages otages
attentat: attentats
attaque: attack attacks attaques
accord: deal agreement accords
sommet: summit
proces: trial
loi: law laws bill
cour: court courts
juge: judge judges juges
religieux: religious religieuse religieuses
symbole: symbol symbols symboles
laicite: secularism secular laique laiques
interdiction: ban bans banned barring interdit interdite interdire
mort: dead death deaths killed kills killing morts tue tues tuee tuees
blesse: injured wounded blesses blessees
drone: drones
armee: army armies armees
negociation: talks negotiations negociations pourparlers
dette: debt
recession: recessions
croissance: growth
chomage: unemployment
impot: tax taxes impots
violence: violences
femme: women woman femmes
enfant: children child enfants
eleve: students student pupils eleves etudiant etudiants etudiante etudiantes
hopital: hospital hospitals hopitaux
sante: health
tempete: storm storms tempetes
secheresse: drought
energie: energy
nucleaire: nuclear
maire: mayor mayors maires
depute: lawmaker lawmakers deputes deputee
conservateur: conservative conservatives conservateurs
refugie: refugee refugees refugies
frontiere: border borders frontieres
sanction: sanctions
espion: spy spies espionnage espionage
cyber: cyberattack cyberattacks cyberattaque cyberattaques
bombardement: bombing bombings bombardements
arrestation: arrested arrest arrests arrete arretee arrestations interpelle
condamne: sentenced convicted condamnee condamnes
enquete: investigation probe inquiry enquetes
scandale: scandal
demission: resign resigns resigned resignation demissionne
entreprise: company companies firm firms entreprises
usine: factory factories usines
emploi: jobs job emplois
""".strip().splitlines():
    _cible, _formes = _ligne.split(":")
    _equivalents(_cible.strip(), *_formes.split())

MOT = re.compile(r"[a-z0-9]+")


def sans_accents(texte: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texte) if not unicodedata.combining(c))


def mots(texte: str) -> list[str]:
    """Mots significatifs d'un texte, ramenés à une forme commune au français et à l'anglais."""
    if not texte:
        return []
    for motif, remplacement in SIGLES:
        texte = motif.sub(remplacement, texte)
    t = sans_accents(texte).lower().replace("’", "'")
    for motif, remplacement in EXPRESSIONS:
        t = motif.sub(remplacement, t)
    resultat = []
    for m in MOT.findall(t):
        if m in MOTS_VIDES or (len(m) < 3 and m not in ("ue", "ia")):
            continue
        forme = EQUIVALENTS.get(m)
        if forme is None and len(m) > 4 and m.endswith("s") and not m.endswith("ss"):
            forme = EQUIVALENTS.get(m[:-1], m[:-1])
        resultat.append(forme or m)
    return resultat


def _vecteurs(articles: list[dict]):
    """Vecteur TF-IDF de chaque article : les mots du titre comptent double."""
    docs = []
    for a in articles:
        du_titre = dict.fromkeys(mots(a["titre"]))
        du_chapo = dict.fromkeys(m for m in mots(a.get("chapo", "")) if m not in du_titre)
        docs.append((du_titre, du_chapo))
    df = Counter()
    for du_titre, du_chapo in docs:
        df.update(du_titre.keys())
        df.update(du_chapo.keys())
    n = len(articles)
    idf = {m: math.log((n + 1) / (c + 0.5)) for m, c in df.items()}
    vecteurs = []
    for du_titre, du_chapo in docs:
        v = {m: 2.0 * idf[m] for m in du_titre}
        v.update({m: idf[m] for m in du_chapo})
        norme = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecteurs.append((v, norme))
    return vecteurs, df


def voisins(articles: list[dict]) -> list[dict[int, float]]:
    """Pour chaque article, les autres articles qui traitent probablement du même sujet."""
    vecteurs, df = _vecteurs(articles)
    n = len(articles)
    df_max = max(25, int(0.04 * n))   # les mots trop fréquents ne servent pas à trouver des candidats
    index = defaultdict(list)
    for i, (v, _) in enumerate(vecteurs):
        for m in v:
            if df[m] <= df_max:
                index[m].append(i)
    resultat: list[dict[int, float]] = [{} for _ in range(n)]
    for i, (vi, ni) in enumerate(vecteurs):
        candidats = Counter()
        for m in vi:
            if df[m] <= df_max:
                candidats.update(index[m])
        for j, communs in candidats.items():
            if j <= i or communs < 2:
                continue
            vj, nj = vecteurs[j]
            petit, grand = (vi, vj) if len(vi) <= len(vj) else (vj, vi)
            score = sum(poids * grand[m] for m, poids in petit.items() if m in grand) / (ni * nj)
            if score >= SEUIL_SIMILARITE:
                resultat[i][j] = resultat[j][i] = score
    return resultat


def noter(articles: list[dict], liens: list[dict[int, float]]) -> None:
    """Ajoute à chaque article « _couverture » (autres médias sur le même sujet) et « _score »."""
    for i, a in enumerate(articles):
        autres_medias = {articles[j]["media"] for j in liens[i]} - {a["media"]}
        a["_couverture"] = len(autres_medias)
        a["_score"] = 1 + 1.5 * min(a.get("une", 0), 4) + 2.0 * min(len(autres_medias), 8)


def par_importance(articles: list[dict]) -> list[int]:
    return sorted(range(len(articles)),
                  key=lambda i: (-articles[i]["_score"], articles[i]["publie"], articles[i]["id"]))


def sujets(articles: list[dict], liens: list[dict[int, float]]) -> list[tuple[float, list[int]]]:
    """Regroupe les articles en sujets, du plus important au moins important.

    Chaque sujet part de l'article le mieux noté encore libre et réunit les articles très proches de lui.
    Score d'un sujet : nombre de médias différents, présence en une, puis nombre d'articles.
    """
    pris = [False] * len(articles)
    resultat = []
    for i in par_importance(articles):
        if pris[i]:
            continue
        membres = [i] + [j for j, s in sorted(liens[i].items(), key=lambda x: -x[1])
                         if not pris[j] and s >= SEUIL_SUJET]
        for j in membres:
            pris[j] = True
        # Deuxième passage : on ajoute les articles reliés à plusieurs membres du sujet
        # (utile pour rapprocher les articles français et anglais d'une même information).
        for _ in range(2):
            ajouts = []
            candidats = Counter(j for m in membres for j in liens[m] if not pris[j])
            for j, nb in candidats.items():
                if nb >= max(2, 0.4 * len(membres)):
                    ajouts.append(j)
            if not ajouts:
                break
            for j in sorted(ajouts):
                pris[j] = True
            membres += sorted(ajouts)
        une_par_media: dict[str, int] = {}
        for j in membres:
            media = articles[j]["media"]
            une_par_media[media] = max(une_par_media.get(media, 0), min(articles[j].get("une", 0), 4))
        score = 3 * len(une_par_media) + 0.75 * sum(une_par_media.values()) + 0.4 * min(len(membres), 10)
        resultat.append((score, membres))
    resultat.sort(key=lambda x: -x[0])
    return resultat
