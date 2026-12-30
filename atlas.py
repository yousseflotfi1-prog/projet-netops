import argparse
import io
from contextlib import redirect_stdout

import datacenter
import inventaire
import routeur
import sante
from commun import ETUDIANT, PLAN_B, executer


def cmd_inventaire():
    """Exécute l'inventaire du campus (Niveau 1)."""
    inventaire.inventaire()


def cmd_sante():
    """Génère le rapport de santé du campus (Niveau 2)."""
    sante.sante()


def cmd_deployer():
    """Crée la Loopback routeur et le tenant ACI (idempotent), puis vérifie les deux."""
    nom_lo = routeur.nom_loopback()
    nom_tn = datacenter.nom_tenant()

    print(f"Déploiement de l'application de l'étudiant {ETUDIANT}")

    with redirect_stdout(io.StringIO()):
        code_r = routeur.creer()
    etat_r = "créée" if code_r == 201 else "déjà là"
    print(f"1/3 Routeur    : {nom_lo} {etat_r}")

    s = datacenter.connexion()
    deja_aci = (not PLAN_B) and (nom_tn in datacenter.lister_tenants(s))
    with redirect_stdout(io.StringIO()):
        datacenter.deployer(s)
    etat_dc = "déjà là" if deja_aci else "créé"
    print(f"2/3 Datacenter : {nom_tn} {etat_dc}")

    with redirect_stdout(io.StringIO()):
        routeur.verifier()
        objets = datacenter.verifier(s)
    print(f"3/3 Vérification : conforme ({len(objets)} objets ACI relus)")


def cmd_etat():
    """Indique si la Loopback du routeur et le tenant ACI sont présents."""
    nom_lo = routeur.nom_loopback()
    nom_tn = datacenter.nom_tenant()

    print(f"État de l'application de l'étudiant {ETUDIANT}")

    intf = routeur.trouver_loopback()
    if intf:
        adresses = intf.get("ietf-ip:ipv4", {}).get("address", [])
        ip = adresses[0].get("ip", "?") if adresses else "?"
        print(f"- Routeur    : {nom_lo} présente ({ip})")
    else:
        print(f"- Routeur    : {nom_lo} absente")

    s = datacenter.connexion()
    if nom_tn in datacenter.lister_tenants(s):
        nb = len(datacenter.objets_tenant(s))
        print(f"- Datacenter : {nom_tn} présent ({nb} objets ACI)")
    else:
        print(f"- Datacenter : {nom_tn} absent")


def cmd_nettoyer():
    """Supprime la Loopback du routeur et le tenant ACI (idempotent)."""
    nom_lo = routeur.nom_loopback()
    nom_tn = datacenter.nom_tenant()

    print(f"Nettoyage de l'application de l'étudiant {ETUDIANT}")

    with redirect_stdout(io.StringIO()):
        code_r = routeur.supprimer()
    etat_r = "déjà absente" if code_r == 404 else "supprimée"
    print(f"- Routeur    : {nom_lo} {etat_r}")

    s = datacenter.connexion()
    deja_absent = (not PLAN_B) and (nom_tn not in datacenter.lister_tenants(s))
    with redirect_stdout(io.StringIO()):
        datacenter.supprimer(s)
    etat_dc = "déjà absent" if deja_absent else "supprimé"
    print(f"- Datacenter : {nom_tn} {etat_dc}")


def construire_parseur():
    parseur = argparse.ArgumentParser(
        prog="atlas.py",
        description="Outil NetOps unifié d'Atlas Distribution (campus, routeur IOS XE, datacenter ACI).",
    )
    sous = parseur.add_subparsers(dest="commande", required=True, metavar="COMMANDE")

    sous.add_parser(
        "inventaire",
        help="Inventorie les équipements du campus et exporte inventaire.csv (Niveau 1)",
    )
    sous.add_parser(
        "sante",
        help="Supervise la santé du campus et produit rapport_sante.md (Niveau 2)",
    )
    sous.add_parser(
        "deployer",
        help="Crée la Loopback de l'étudiant et son tenant ACI, puis vérifie les deux",
    )
    sous.add_parser(
        "etat",
        help="Indique si la Loopback et le tenant ACI sont présents",
    )
    sous.add_parser(
        "nettoyer",
        help="Supprime la Loopback et le tenant ACI sans erreur s'ils sont déjà absents",
    )
    return parseur


COMMANDES = {
    "inventaire": cmd_inventaire,
    "sante": cmd_sante,
    "deployer": cmd_deployer,
    "etat": cmd_etat,
    "nettoyer": cmd_nettoyer,
}


def principal():
    args = construire_parseur().parse_args()
    COMMANDES[args.commande]()


if __name__ == "__main__":
    executer(principal)