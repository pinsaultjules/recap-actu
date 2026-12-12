"""Point d'entrée : « python -m recap collecte » ou « python -m recap edition »."""
import argparse
import sys


def main() -> None:
    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8", errors="replace")

    parseur = argparse.ArgumentParser(prog="python -m recap", description="Récap Actu")
    commandes = parseur.add_subparsers(dest="commande", required=True)
    co = commandes.add_parser("collecte", help="relève les flux RSS et enregistre les titres dans data/")
    co.add_argument("--rubrique", choices=["actu", "agri"], help="une seule rubrique (par défaut : toutes)")
    ed = commandes.add_parser("edition", help="prépare l'édition (10 infos) à partir des titres collectés")
    ed.add_argument("--rubrique", choices=["actu", "agri"], default="actu",
                    help="actu = actualité générale, agri = marchés agricoles et alimentaires")
    ed.add_argument("--sans-ia", action="store_true", help="forcer le mode simple, sans Claude")
    ed.add_argument("--prompt", metavar="FICHIER", help="écrire la demande destinée à Claude dans FICHIER, sans l'envoyer")
    ed.add_argument("--reponse", metavar="FICHIER", help="utiliser une réponse JSON de Claude déjà obtenue (tests)")
    ed.add_argument("--maintenant", metavar="DATE_ISO",
                    help="date de génération imposée, ex. 2026-12-01T04:30:00Z (pour refaire une édition passée)")
    ed.add_argument("--rattrapage", action="store_true",
                    help="ne rien faire si l'édition du jour a déjà été rédigée par l'IA")
    args = parseur.parse_args()

    if args.commande == "collecte":
        from .collecte import collecter
        collecter([args.rubrique] if args.rubrique else None)
    else:
        from .edition import generer
        generer(args)


if __name__ == "__main__":
    main()
