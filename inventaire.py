import csv
import requests
from commun import DELAI, DOSSIER, PLAN_B, VERIFIER_TLS, executer, param, planb


def jeton():
    """Demande un jeton d'authentification à Catalyst Center et le renvoie."""
    if PLAN_B:
        return planb("dnac_token.json")["Token"]
    r = requests.post(
        f"{param('DNAC_URL')}/dna/system/api/v1/auth/token",
        auth=(param("DNAC_USER"), param("DNAC_PASSWORD")),
        verify=VERIFIER_TLS,
        timeout=DELAI,
    )
    r.raise_for_status()
    return r.json()["Token"]


def lire(chemin, token, fichier_planb):
    """Envoie un GET avec X-Auth-Token et renvoie la liste contenue dans response."""
    if PLAN_B:
        donnees = planb(fichier_planb)
    else:
        r = requests.get(
            f"{param('DNAC_URL')}{chemin}",
            headers={"X-Auth-Token": token, "Accept": "application/json"},
            verify=VERIFIER_TLS,
            timeout=DELAI,
        )
        r.raise_for_status()
        donnees = r.json()
    return donnees.get("response") or []


def equipements(token):
    """Récupère la liste des équipements du campus."""
    return lire(
        "/dna/intent/api/v1/network-device",
        token,
        "dnac_network_device.json",
    )


def inventaire():
    """Affiche le tableau des équipements et exporte inventaire.csv."""
    token = jeton()
    liste = equipements(token)

    print(f"{'Nom':<18} {'Adresse IP':<15} {'Modèle':<16} {'Version':<14} {'État'}")
    lignes = []
    for eq in liste:
        nom = eq.get("hostname") or "-"
        ip = eq.get("managementIpAddress") or "-"
        modele = eq.get("platformId") or "-"
        version = eq.get("softwareVersion") or "-"
        etat = eq.get("reachabilityStatus") or "-"
        print(f"{nom:<18} {ip:<15} {modele:<16} {version:<14} {etat}")
        lignes.append([nom, ip, modele, version, etat])

    fichier_csv = DOSSIER / "inventaire.csv"
    with fichier_csv.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["Nom", "Adresse IP", "Modèle", "Version", "État"])
        writer.writerows(lignes)

    print(f"{len(liste)} équipements · fichier : {fichier_csv.name}")


if __name__ == "__main__":
    executer(inventaire)