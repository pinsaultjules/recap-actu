/* Récap Actu et Récap Agri — applications web installables, sans framework.
   Le même code sert aux deux : la page indique laquelle avec <html data-rubrique="agri">. */
"use strict";

const CLE_LUES = "recap.lues";

const PARIS = "Europe/Paris";

/* Les deux applis : l'actualité générale et les marchés agricoles et alimentaires.
   Elles partagent le même site, donc le même stockage : les clés de l'appli Agri ont un suffixe. */
const RUBRIQUES = {
  actu: { nom: "Récap Actu", cleVue: "recap.derniere-vue", cleAstuce: "recap.astuce-masquee", suffixe: "" },
  agri: { nom: "Récap Agri", cleVue: "recap.derniere-vue.agri", cleAstuce: "recap.astuce-masquee.agri", suffixe: "|agri" },
};
const RUB = document.documentElement.dataset.rubrique === "agri" ? "agri" : "actu";
const NOM = RUBRIQUES[RUB].nom;
const CLE_ASTUCE = RUBRIQUES[RUB].cleAstuce;
const lienRubrique = (_rub, chemin = "") => `#/${chemin}`;

const etat = {
  indexes: { [RUB]: null },
  indexCharge: { [RUB]: 0 },
  rubrique: RUB,
  depuisCache: false,
  editions: new Map(),
  filtre: "tout",
  installation: null,
  barre: null,
  navigation: 0,
};

const vue = document.getElementById("vue");
const barreEtat = document.getElementById("barre-etat");
const progression = document.getElementById("progression");

/* ---------- Outils ---------- */

function h(balise, attributs, ...enfants) {
  const el = document.createElement(balise);
  for (const [cle, valeur] of Object.entries(attributs || {})) {
    if (valeur === null || valeur === undefined || valeur === false) continue;
    if (cle === "class") el.className = valeur;
    else if (cle.startsWith("on") && typeof valeur === "function") el.addEventListener(cle.slice(2), valeur);
    else el.setAttribute(cle, valeur === true ? "" : String(valeur));
  }
  for (const enfant of enfants.flat(Infinity)) {
    if (enfant === null || enfant === undefined || enfant === false || enfant === "") continue;
    el.append(enfant instanceof Node ? enfant : document.createTextNode(typo(String(enfant))));
  }
  return el;
}

const ICONES = {
  coche: '<path d="M5 12.5l4.2 4.2L19 7"/>',
  partager: '<path d="M12 3v12"/><path d="M7.5 7.5 12 3l4.5 4.5"/><path d="M5 13v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/>',
  fermer: '<path d="M6 6l12 12M18 6 6 18"/>',
};

function icone(nom) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.innerHTML = ICONES[nom];
  return svg;
}

function lireStockage(cle, defaut) {
  try {
    const valeur = localStorage.getItem(cle);
    return valeur === null ? defaut : JSON.parse(valeur);
  } catch {
    return defaut;
  }
}

function ecrireStockage(cle, valeur) {
  try {
    localStorage.setItem(cle, JSON.stringify(valeur));
  } catch {
    /* stockage désactivé ou plein : l'appli fonctionne quand même */
  }
}

function lienSur(url) {
  try {
    const u = new URL(url);
    return u.protocol === "https:" || u.protocol === "http:" ? u.href : "#";
  } catch {
    return "#";
  }
}

const majuscule = (texte) => texte.charAt(0).toUpperCase() + texte.slice(1);

/* Typographie française : espaces insécables avant « : ; ! ? % » et dans les nombres (1 246, 5 h). */
function typo(texte) {
  if (typeof texte !== "string") return texte;
  return texte
    .replace(/(\d) (?=\d{3}(?!\d))/g, "$1 ")
    .replace(/(\d) (h|%|€|km|ans?)(?![\p{L}\d])/gu, "$1 $2")
    .replace(/« /g, "« ")
    .replace(/ ([:;!?»%])/g, " $1");
}

/* ---------- Dates (toujours à l'heure de Paris) ---------- */

function dateEdition(chaine) {
  return new Date(`${chaine}T12:00:00Z`); // midi UTC : c'est le même jour à Paris
}

function parties(date, options) {
  const resultat = {};
  for (const p of new Intl.DateTimeFormat("fr-FR", { timeZone: PARIS, ...options }).formatToParts(date)) {
    resultat[p.type] = p.value;
  }
  return resultat;
}

function jourComplet(date, { annee = false } = {}) {
  const p = parties(date, { weekday: "long", day: "numeric", month: "long", year: "numeric" });
  const jour = p.day === "1" ? "1er" : p.day;
  return `${p.weekday} ${jour} ${p.month}${annee ? ` ${p.year}` : ""}`;
}

function heure(date) {
  const p = parties(date, { hour: "numeric", minute: "2-digit", hourCycle: "h23" });
  return p.minute === "00" ? `${Number(p.hour)} h` : `${Number(p.hour)} h ${p.minute}`;
}

function prochaineEdition(maintenant = new Date()) {
  for (let i = 0; i < 8; i += 1) {
    const creneau = new Date(Date.UTC(maintenant.getUTCFullYear(), maintenant.getUTCMonth(), maintenant.getUTCDate() + i, 4, 30));
    const jour = creneau.getUTCDay();
    if ((jour === 2 || jour === 4) && creneau > maintenant) return creneau;
  }
  return null;
}

/* ---------- Infos lues ---------- */

/* Les infos lues sont rangées par édition : « 2026-12-01 » (actu) ou « 2026-12-01|agri ». */
const cleLecture = (date, rub) => `${date}${RUBRIQUES[rub].suffixe}`;

function infosLues(date, rub) {
  return new Set(lireStockage(CLE_LUES, {})[cleLecture(date, rub)] || []);
}

function enregistrerLues(date, rub, ensemble) {
  const toutes = lireStockage(CLE_LUES, {});
  const cle = cleLecture(date, rub);
  if (ensemble.size) toutes[cle] = [...ensemble].sort((a, b) => a - b);
  else delete toutes[cle];
  for (const ancienne of Object.keys(toutes).sort().reverse().slice(240)) delete toutes[ancienne];
  ecrireStockage(CLE_LUES, toutes);
}

const derniereEdition = (rub) => etat.indexes[rub]?.editions?.[0];

/* ---------- Données ---------- */

async function chargerJSON(url) {
  const reponse = await fetch(url, { cache: "no-cache" });
  if (!reponse.ok) throw Object.assign(new Error(`HTTP ${reponse.status}`), { statut: reponse.status });
  return { donnees: await reponse.json(), depuisCache: reponse.headers.get("X-Depuis-Cache") === "1" };
}

async function chargerIndex(rub, { forcer = false } = {}) {
  if (etat.indexes[rub] && !forcer && Date.now() - etat.indexCharge[rub] < 5 * 60 * 1000) return etat.indexes[rub];
  try {
    const { donnees, depuisCache } = await chargerJSON("editions/index.json");
    etat.indexes[rub] = donnees;
    etat.indexCharge[rub] = Date.now();
    etat.depuisCache = depuisCache;
  } catch (erreur) {
    if (erreur.statut === 404) {
      etat.indexes[rub] = { editions: [], medias: [] }; // pas encore d'édition publiée
      etat.indexCharge[rub] = Date.now();
    } else {
      etat.depuisCache = true;
    }
  }
  majPastilleNouveau();
  return etat.indexes[rub];
}

async function chargerEdition(entree, rub) {
  const cle = `${rub}|${entree.date}|${entree.generee_le || ""}`;
  if (etat.editions.has(cle)) return etat.editions.get(cle);
  const { donnees, depuisCache } = await chargerJSON(`editions/${encodeURIComponent(entree.fichier)}`);
  if (depuisCache) etat.depuisCache = true;
  donnees.rubrique = rub;
  etat.editions.set(cle, donnees);
  return donnees;
}

/* ---------- Navigation ---------- */

function afficher(noeuds) {
  vue.replaceChildren(...noeuds.filter(Boolean));
  vue.classList.remove("vue-entree");
  void vue.offsetWidth; // relance l'animation d'apparition
  vue.classList.add("vue-entree");
}

function majOnglets(actif) {
  for (const lien of document.querySelectorAll(".onglets a")) {
    if (lien.dataset.onglet === actif) lien.setAttribute("aria-current", "page");
    else lien.removeAttribute("aria-current");
  }
}

function majBarre(barre) {
  if (barre && barre.total) {
    barreEtat.textContent = `${barre.lues}/${barre.total} lues`;
    progression.style.width = `${(100 * barre.lues) / barre.total}%`;
  } else {
    barreEtat.textContent = "";
    progression.style.width = "0";
  }
}

const estNouvelle = (rub) => {
  const derniere = derniereEdition(rub)?.date;
  return Boolean(derniere && derniere > lireStockage(RUBRIQUES[rub].cleVue, ""));
};

function majPastilleNouveau() {
  const pastille = document.querySelector(".pastille-nouveau");
  if (pastille) pastille.hidden = !estNouvelle(RUB);
}

/* Adresses : #/, #/edition/DATE, #/archives, #/infos. */
async function router() {
  const jeton = ++etat.navigation;
  const segments = (location.hash || "#/").replace(/^#\/?/, "").split("/");
  const rub = RUB;
  const [page = "", ...reste] = segments;
  const parametre = reste.join("/");
  const onglet = page === "archives" || page === "infos" ? page : "edition";
  etat.barre = null;

  let noeuds;
  if (page === "archives") noeuds = await vueArchives(rub);
  else if (page === "infos") noeuds = await vueInfos();
  else noeuds = await vueEdition(rub, page === "edition" ? decodeURIComponent(parametre) : null);
  if (jeton !== etat.navigation) return; // l'utilisateur a déjà changé de page

  majOnglets(onglet);
  majBarre(etat.barre);
  afficher(noeuds);
  const cible = page === "infos" && parametre ? document.getElementById(parametre) : null;
  if (cible) cible.scrollIntoView();
  else window.scrollTo(0, 0);
  vue.focus({ preventScroll: true });
}

/* ---------- Vue : édition ---------- */

function messageVide(titre, texte, ...actions) {
  return [h("section", { class: "vide" },
    h("h1", { class: "page-titre" }, titre),
    h("p", { class: "page-intro" }, texte),
    actions.length ? h("p", null, actions) : null)];
}

const lienDerniere = (rub) => h("a", { class: "lien-retour", href: lienRubrique(rub) }, "← Dernière édition");

async function vueEdition(rub, date) {
  const index = await chargerIndex(rub);
  if (!index) {
    return messageVide("Pas de connexion",
      `${NOM} n'a pas encore pu télécharger d'édition. Vérifie ta connexion internet, puis réessaie.`,
      h("button", { class: "bouton", type: "button", onclick: () => location.reload() }, "Réessayer"));
  }
  const liste = index.editions || [];
  if (!liste.length) {
    return messageVide(rub === "agri" ? "Marchés agricoles" : "Aucune édition pour l'instant",
      rub === "agri"
        ? "La première édition des marchés agricoles et alimentaires arrivera mardi ou jeudi matin. Reviens à ce moment-là !"
        : "La première édition arrivera mardi ou jeudi matin. Reviens à ce moment-là !");
  }
  const entree = date ? liste.find((e) => e.date === date) : liste[0];
  if (!entree) return messageVide("Édition introuvable", "Cette édition n'existe pas ou a été retirée.", lienDerniere(rub));

  let edition;
  try {
    edition = await chargerEdition(entree, rub);
  } catch {
    return messageVide("Édition indisponible",
      "Cette édition n'est pas enregistrée sur ton téléphone et tu sembles hors connexion.", lienDerniere(rub));
  }
  const estDerniere = entree === liste[0];
  if (estDerniere) {
    ecrireStockage(RUBRIQUES[rub].cleVue, entree.date);
    majPastilleNouveau();
  }
  return construireEdition(edition, estDerniere);
}

function minutesLecture(infos) {
  const texte = infos
    .map((i) => [i.titre, i.resume, i.pourquoi, ...(i.a_retenir || []), i.notion?.definition].filter(Boolean).join(" "))
    .join(" ");
  return Math.max(1, Math.round(texte.split(/\s+/).filter(Boolean).length / 200));
}

function construireEdition(ed, estDerniere) {
  const infos = ed.infos || [];
  const nbFrance = infos.filter((i) => i.categorie === "France").length;
  etat.barre = { date: ed.date, rub: ed.rubrique, total: infos.length, lues: infosLues(ed.date, ed.rubrique).size };

  const une = h("header", { class: "une" },
    h("p", { class: "surtitre" }, ed.rubrique === "agri" ? "Marchés agricoles · " : "",
      ed.speciale ? "Édition spéciale" : `Édition du ${ed.jour}`),
    h("h1", null, majuscule(jourComplet(dateEdition(ed.date)))),
    ed.periode?.texte ? h("p", { class: "periode" }, majuscule(ed.periode.texte)) : null,
    ed.accroche ? h("p", { class: "accroche" }, ed.accroche) : null,
    h("p", { class: "chiffres" },
      h("span", null, `${infos.length} infos`),
      h("span", null, `${minutesLecture(infos)} min de lecture`),
      ed.stats?.articles ? h("span", null, `d'après ${ed.stats.articles} articles de ${ed.stats.medias} médias`) : null));

  const encarts = [];
  if (ed.mode === "simple") {
    encarts.push(h("div", { class: "encart", role: "note" },
      h("strong", null, "Édition simplifiée"),
      h("p", null, ed.avertissement ? `${ed.avertissement} ` : "",
        "Voici une sélection automatique des sujets les plus repris par les médias, avec le titre et le chapô d'un article.")));
  }
  if (etat.depuisCache) {
    encarts.push(h("div", { class: "encart", role: "status" },
      h("strong", null, "Hors connexion"),
      h("p", null, "Tu lis la dernière version enregistrée sur ton téléphone.")));
  }
  if (estDerniere && !estInstallee() && !lireStockage(CLE_ASTUCE, false)) {
    const astuce = h("aside", { class: "astuce" },
      h("p", null, `Installe ${NOM} sur ton écran d'accueil pour l'ouvrir comme une appli. `,
        h("a", { href: "#/infos/installer" }, "Comment faire ?")),
      h("button", {
        class: "bouton-icone", type: "button", "aria-label": "Masquer ce conseil",
        onclick: () => { ecrireStockage(CLE_ASTUCE, true); astuce.remove(); },
      }, icone("fermer")));
    encarts.push(astuce);
  }

  const liste = h("ol", { class: "infos", "data-filtre": etat.filtre }, infos.map((info) => carteInfo(info, ed)));
  const choix = [["tout", "Tout", infos.length], ["france", "France", nbFrance], ["monde", "Monde", infos.length - nbFrance]];
  const filtres = h("div", { class: "filtres", role: "group", "aria-label": "Filtrer les infos" },
    choix.map(([cle, libelle, nombre]) => h("button", {
      type: "button",
      "aria-pressed": String(etat.filtre === cle),
      onclick: (evenement) => {
        etat.filtre = cle;
        liste.dataset.filtre = cle;
        for (const bouton of filtres.children) bouton.setAttribute("aria-pressed", String(bouton === evenement.currentTarget));
      },
    }, libelle, h("span", { class: "compte" }, nombre))));

  const fin = h("footer", { class: "fin" });
  remplirFin(fin, ed, estDerniere);
  return [une, ...encarts, filtres, liste, fin];
}

function remplirFin(fin, ed, estDerniere) {
  const total = (ed.infos || []).length;
  const lues = infosLues(ed.date, ed.rubrique).size;
  const prochaine = estDerniere ? prochaineEdition() : null;
  const generee = new Date(ed.generee_le);
  const quand = Number.isNaN(generee.getTime()) ? "" : ` le ${jourComplet(generee)} à ${heure(generee)}`;
  fin.replaceChildren(...[
    total && lues >= total ? h("p", { class: "bravo" }, `Bravo, tu as lu les ${total} infos de cette édition !`) : null,
    prochaine ? h("p", null, `Prochaine édition : ${jourComplet(prochaine)}, avant 7 h.`) : lienDerniere(ed.rubrique),
    h("p", { class: "credits" }, ed.mode === "ia"
      ? `Synthèse rédigée par une IA${ed.modele ? ` (${ed.modele})` : ""}${quand}, à partir des titres et chapôs des articles. Pour un devoir, vérifie les faits dans les sources.`
      : `Sélection automatique réalisée${quand}, sans IA.`),
  ].filter(Boolean));
}

function carteInfo(info, ed) {
  const categorie = info.categorie === "France" ? "france" : "monde";
  const estLue = infosLues(ed.date, ed.rubrique).has(info.rang);
  const idTitre = `titre-${info.rang}`;
  const li = h("li", { class: `info${estLue ? " est-lue" : ""}`, "data-cat": categorie, id: `info-${info.rang}` });

  const boutonLu = h("button", {
    type: "button", class: "bouton-lu", "aria-pressed": String(estLue), "aria-describedby": idTitre,
    onclick: () => basculerLue(ed, info.rang, li, boutonLu),
  }, icone("coche"), h("span", null, "J'ai lu"));

  li.append(h("article", { "aria-labelledby": idTitre },
    h("div", { class: "info-tete" },
      h("span", { class: "rang", "aria-hidden": "true" }, info.rang),
      h("p", { class: "rubrique" },
        h("span", { class: `pastille ${categorie}` }),
        categorie === "france" ? "France" : "Monde",
        info.theme ? ` · ${info.theme}` : "")),
    h("h2", { id: idTitre }, h("span", { class: "sr" }, `Info ${info.rang} : `), info.titre),
    info.resume ? h("p", { class: "resume" }, info.resume) : null,
    info.pourquoi ? h("div", { class: "pourquoi" }, h("h3", null, "Pourquoi c'est important"), h("p", null, info.pourquoi)) : null,
    info.a_retenir?.length
      ? h("div", { class: "retenir" }, h("h3", null, "À retenir"), h("ul", null, info.a_retenir.map((point) => h("li", null, point))))
      : null,
    info.notion?.terme
      ? h("dl", { class: "notion" },
        h("dt", null, h("span", { class: "notion-label" }, "Notion"), info.notion.terme),
        h("dd", null, info.notion.definition))
      : null,
    h("div", { class: "info-pied" }, blocSources(info), h("div", { class: "actions" }, boutonPartager(info), boutonLu))));
  return li;
}

function blocSources(info) {
  const sources = info.sources || [];
  if (!sources.length) return null;
  return h("details", { class: "sources" },
    h("summary", null, `${sources.length} source${sources.length > 1 ? "s" : ""}`),
    info.nb_medias > sources.length ? h("p", { class: "nb-medias" }, `Sujet repris par ${info.nb_medias} médias, dont :`) : null,
    h("ul", null, sources.map((s) => h("li", null,
      h("a", { href: lienSur(s.url), target: "_blank", rel: "noopener noreferrer" },
        h("span", { class: "media" }, s.media),
        s.langue === "en" ? h("abbr", { class: "langue", title: "Article en anglais" }, "EN") : null,
        h("span", { class: "titre-source", lang: s.langue || "fr" }, s.titre))))));
}

function boutonPartager(info) {
  if (!navigator.share) return null;
  return h("button", {
    type: "button", class: "bouton-icone", "aria-label": `Partager : ${info.titre}`,
    onclick: async () => {
      const lien = info.sources?.[0]?.url;
      try {
        await navigator.share({ title: info.titre, text: `${info.titre}\n\n${info.resume || ""}`, url: lien ? lienSur(lien) : location.href });
      } catch {
        /* partage annulé */
      }
    },
  }, icone("partager"));
}

function basculerLue(ed, rang, li, bouton) {
  const lues = infosLues(ed.date, ed.rubrique);
  const lue = !lues.has(rang);
  if (lue) lues.add(rang);
  else lues.delete(rang);
  enregistrerLues(ed.date, ed.rubrique, lues);
  li.classList.toggle("est-lue", lue);
  bouton.setAttribute("aria-pressed", String(lue));
  if (etat.barre?.date === ed.date && etat.barre?.rub === ed.rubrique) {
    etat.barre.lues = lues.size;
    majBarre(etat.barre);
  }
  const fin = vue.querySelector(".fin");
  if (fin) remplirFin(fin, ed, derniereEdition(ed.rubrique)?.date === ed.date);
}

/* ---------- Vue : archives ---------- */

async function vueArchives(rub) {
  const index = await chargerIndex(rub);
  const liste = index?.editions || [];
  const derniereVue = lireStockage(RUBRIQUES[rub].cleVue, "");
  const parMois = new Map();
  for (const entree of liste) {
    const p = parties(dateEdition(entree.date), { month: "long", year: "numeric" });
    const mois = `${p.month} ${p.year}`;
    if (!parMois.has(mois)) parMois.set(mois, []);
    parMois.get(mois).push(entree);
  }
  return [
    h("h1", { class: "page-titre" }, "Archives"),
    h("p", { class: "page-intro" }, liste.length
      ? `${liste.length} édition${liste.length > 1 ? "s" : ""}, de la plus récente à la plus ancienne.`
      : "Les éditions apparaîtront ici au fil des semaines."),
    ...[...parMois].map(([mois, entrees]) => h("section", null,
      h("h2", { class: "mois" }, mois),
      h("ul", { class: "liste-editions" }, entrees.map((e) => ligneArchive(e, rub, e === liste[0] && e.date > derniereVue))))),
  ];
}

function ligneArchive(entree, rub, nouvelle) {
  const p = parties(dateEdition(entree.date), { weekday: "short", day: "numeric" });
  const total = entree.nb_infos || 10;
  const lues = infosLues(entree.date, rub).size;
  const etatLecture = nouvelle ? "Nouveau" : lues >= total ? "Tout lu" : lues ? `${lues}/${total} lues` : "";
  const titre = majuscule(jourComplet(dateEdition(entree.date)))
    + (entree.speciale ? " · spéciale" : "") + (entree.mode === "simple" ? " · simplifiée" : "");
  return h("li", null, h("a", { href: lienRubrique(rub, `edition/${entree.date}`) },
    h("span", { class: "ed-date", "aria-hidden": "true" },
      h("span", { class: "ed-jour" }, p.day),
      h("span", { class: "ed-nom" }, p.weekday.replace(".", ""))),
    h("span", null,
      h("span", { class: "ed-titre" }, titre),
      entree.accroche ? h("span", { class: "ed-accroche" }, entree.accroche) : null),
    h("span", { class: `ed-etat${nouvelle ? " nouveau" : ""}` }, etatLecture)));
}

/* ---------- Vue : infos ---------- */

function estInstallee() {
  return window.matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
}

async function installer() {
  const invite = etat.installation;
  if (!invite) return;
  invite.prompt();
  try {
    await invite.userChoice;
  } finally {
    etat.installation = null;
    router();
  }
}

function blocInstallation() {
  const bloc = h("section", { class: "bloc", id: "installer" }, h("h2", null, "Installer l'application"));
  if (estInstallee()) {
    bloc.append(h("p", { class: "installee" }, icone("coche"), `${NOM} est installée sur cet appareil.`));
    return bloc;
  }
  if (etat.installation) {
    bloc.append(h("p", null, h("button", { class: "bouton", type: "button", onclick: installer }, `Installer ${NOM}`)));
  }
  bloc.append(
    h("div", { class: "plateforme" },
      h("h3", null, "Sur iPhone (Safari)"),
      h("ol", { class: "etapes" },
        h("li", null, "Ouvre ce site dans Safari."),
        h("li", null, "Touche le bouton ", h("strong", null, "Partager"), " (le carré avec une flèche vers le haut)."),
        h("li", null, "Choisis ", h("strong", null, "« Sur l'écran d'accueil »"), ", puis ", h("strong", null, "« Ajouter »"), "."))),
    h("div", { class: "plateforme" },
      h("h3", null, "Sur Android (Chrome)"),
      h("ol", { class: "etapes" },
        h("li", null, "Ouvre ce site dans Chrome."),
        h("li", null, "Touche le menu ", h("strong", null, "⋮"), " en haut à droite."),
        h("li", null, "Choisis ", h("strong", null, "« Installer l'application »"), " ou ", h("strong", null, "« Ajouter à l'écran d'accueil »"), "."))));
  return bloc;
}

function blocMedias(titre, medias) {
  const francais = medias.filter((m) => m.langue === "fr");
  const etrangers = medias.filter((m) => m.langue !== "fr");
  if (!medias.length) return null;
  return h("section", { class: "bloc" },
    h("h2", null, titre),
    francais.length ? h("div", { class: "plateforme" }, h("h3", null, "En français"),
      h("ul", { class: "medias" }, francais.map((m) => h("li", null, m.nom)))) : null,
    etrangers.length ? h("div", { class: "plateforme" }, h("h3", null, "En anglais (résumés traduits)"),
      h("ul", { class: "medias" }, etrangers.map((m) => h("li", { lang: "en" }, m.nom)))) : null);
}

async function vueInfos() {
  const index = await chargerIndex(RUB);
  const medias = index?.medias || [];
  const prochaine = prochaineEdition();
  const maj = index?.maj ? new Date(index.maj) : null;
  const agri = RUB === "agri";

  const boutonMaj = h("button", {
    class: "bouton secondaire", type: "button",
    onclick: async () => {
      boutonMaj.disabled = true;
      boutonMaj.textContent = "Vérification…";
      await chargerIndex(RUB, { forcer: true });
      location.hash = "#/";
      router();
    },
  }, "Vérifier les nouvelles éditions");

  return [
    h("h1", { class: "page-titre" }, "Infos"),
    h("p", { class: "page-intro" }, agri
      ? "Récap Agri résume deux fois par semaine l'actualité des marchés agricoles et alimentaires : prix des matières premières, récoltes, PAC, commerce mondial, agroalimentaire et prix de l'alimentation."
      : "Récap Actu résume l'actualité deux fois par semaine : de quoi suivre ce qui se passe en France et dans le monde, en cours comme ailleurs."),

    h("section", { class: "bloc" },
      h("h2", null, "Comment ça marche"),
      h("ol", { class: "etapes" },
        h("li", null, h("strong", null, "Toutes les 4 heures, "),
          agri
            ? `les titres de ${medias.length || "nombreux"} médias (presse agricole, FAO et grands médias) sont relevés automatiquement.`
            : `les titres de ${medias.length ? `${medias.length} grands médias` : "grands médias"} sont relevés automatiquement.`),
        h("li", null, h("strong", null, "Le mardi et le jeudi, vers 6 h, "),
          "une IA repère les sujets les plus importants depuis l'édition précédente et les résume en français."),
        h("li", null, h("strong", null, "Tu lis les 10 infos "),
          "avec leur contexte, les points à retenir, une notion clé et les liens vers les articles d'origine.")),
      prochaine ? h("p", null, `Prochaine édition : ${jourComplet(prochaine)}, avant 7 h.`) : null),

    blocInstallation(),

    blocMedias("Médias surveillés", medias),
    h("section", { class: "bloc" },
      h("h2", null, agri ? "L'autre appli : Récap Actu" : "L'autre appli : Récap Agri"),
      h("p", null, agri
        ? "Les 10 infos nationales et internationales à connaître, chaque mardi et jeudi. "
        : "Les 10 infos des marchés agricoles et alimentaires, chaque mardi et jeudi. ",
        h("a", { href: agri ? "../" : "agri/" }, agri ? "Ouvrir Récap Actu" : "Ouvrir Récap Agri"),
        " (puis installe-la de la même façon).")),

    h("section", { class: "bloc" },
      h("h2", null, "Fiabilité"),
      h("p", null, "Les résumés sont rédigés par une intelligence artificielle à partir des titres et des chapôs publiés par ces médias. Elle peut se tromper ou simplifier : pour un exposé ou un devoir, vérifie toujours les faits dans les articles cités en source."),
      h("p", null, "Quand l'IA n'est pas disponible, l'édition est « simplifiée » : elle reprend tels quels le titre et le chapô d'un article de presse.")),

    h("section", { class: "bloc" },
      h("h2", null, "Mise à jour"),
      h("p", null, maj ? `Dernière édition publiée le ${jourComplet(maj)} à ${heure(maj)}.` : "Aucune édition téléchargée pour l'instant."),
      boutonMaj),
  ];
}

/* ---------- Démarrage ---------- */

window.addEventListener("hashchange", router);

window.addEventListener("beforeinstallprompt", (evenement) => {
  evenement.preventDefault();
  etat.installation = evenement;
  if (location.hash.startsWith("#/infos")) router();
});

window.addEventListener("appinstalled", () => {
  etat.installation = null;
  ecrireStockage(CLE_ASTUCE, true);
  if (location.hash.startsWith("#/infos")) router();
});

document.addEventListener("visibilitychange", async () => {
  if (document.visibilityState !== "visible") return;
  const rub = etat.rubrique;
  const signature = () => `${derniereEdition(rub)?.date}|${derniereEdition(rub)?.generee_le}`;
  const avant = signature();
  await chargerIndex(rub, { forcer: Date.now() - etat.indexCharge[rub] > 10 * 60 * 1000 });
  const surDerniere = ["", "#/"].includes(location.hash);
  if (signature() !== avant && surDerniere) router();
});

window.addEventListener("beforeprint", () => {
  for (const details of document.querySelectorAll("details.sources")) details.open = true;
});

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("sw.js").catch(() => { /* l'appli marche aussi sans */ });
  });
}

router();
