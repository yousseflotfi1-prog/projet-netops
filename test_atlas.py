import csv
import os

# Force le mode Plan B avant l'import des modules (aucune requête réseau envoyée,
# fonctionne même sur un poste sans fichier .env)
os.environ["PLAN_B"] = "1"
os.environ.setdefault("ETUDIANT", "E89")

import atlas
import commun
import datacenter
import inventaire
import pytest
import routeur
import sante
import webex

def test_mode_planb_actif():
    """Vérifie que les tests tournent bien hors-ligne en mode Plan B."""
    assert commun.PLAN_B is True


def test_jeton_planb():
    """Niveau 1 : jeton() lit le jeton fictif du dossier planb."""
    token = inventaire.jeton()
    assert isinstance(token, str)
    assert "PLAN-B" in token


def test_equipements_planb():
    """Niveau 1 : equipements() renvoie les 5 équipements enregistrés."""
    liste = inventaire.equipements("faux-token")
    assert len(liste) == 5
    noms = [eq["hostname"] for eq in liste]
    assert "atlas-core-01" in noms
    injoignables = [
        eq["hostname"] for eq in liste if eq["reachabilityStatus"] != "Reachable"
    ]
    assert injoignables == ["atlas-acc-02"]


def test_inventaire_export_csv(tmp_path, monkeypatch, capsys):
    """Niveau 1 : inventaire() affiche le tableau et exporte un CSV séparé par ';'."""
    monkeypatch.setattr(inventaire, "DOSSIER", tmp_path)
    inventaire.inventaire()

    fichier_csv = tmp_path / "inventaire.csv"
    assert fichier_csv.exists()

    with fichier_csv.open(encoding="utf-8-sig") as f:
        lignes = list(csv.reader(f, delimiter=";"))
    assert lignes[0] == ["Nom", "Adresse IP", "Modèle", "Version", "État"]
    assert len(lignes) == 6  # 1 en-tête + 5 équipements

    sortie = capsys.readouterr().out
    assert "5 équipements" in sortie


def test_sante_extraction_planb():
    """Niveau 2 : vérifie le score réseau, les clients et le tri/filtrage des incidents."""
    reseau = sante.sante_reseau("token")
    assert reseau["healthScore"] == 75

    clients = sante.sante_clients("token")
    assert clients["ALL"]["clients"] == 57
    assert clients["WIRED"]["score"] == 100
    assert clients["WIRELESS"]["clients"] == 39

    # L'incident 'resolved' doit être filtré, seuls les 3 'active' restent triés P1 -> P3
    incidents = sante.incidents_ouverts("token")
    assert [inc["priority"] for inc in incidents] == ["P1", "P2", "P3"]


def test_sante_rapport_et_alertes(tmp_path):
    """Niveau 2 : vérifie les 4 sections du rapport et le déclenchement des 3 alertes."""
    rapport_80 = tmp_path / "rapport_80.md"
    sante.sante(seuil=80, fichier_sortie=rapport_80)
    texte = rapport_80.read_text(encoding="utf-8")

    for section in ("## Alertes", "## Équipements", "## Clients", "## Incidents ouverts"):
        assert section in texte
    assert "Santé du réseau à 75, sous le seuil de 80" in texte
    assert "Équipements injoignables : atlas-acc-02" in texte
    assert "2 incident(s) actif(s) de priorité P1 ou P2" in texte

    # Avec un seuil à 70, l'alerte de score ne doit plus apparaître
    rapport_70 = tmp_path / "rapport_70.md"
    sante.sante(seuil=70, fichier_sortie=rapport_70)
    assert "sous le seuil" not in rapport_70.read_text(encoding="utf-8")


def test_routeur_adressage_etudiant():
    """Niveau 3 : vérifie le calcul dynamique de la Loopback à partir du code étudiant."""
    num = commun.numero_etudiant()
    assert routeur.nom_loopback() == f"Loopback{100 + num}"
    assert routeur.adresse_loopback() == f"10.100.{num}.1"


def test_routeur_actions_planb(capsys):
    """Niveau 3 : vérifie lire, creer, verifier, netconf (XML) et supprimer en Plan B."""
    routeur.lire()
    assert routeur.creer() == 201
    assert routeur.verifier() is True
    routeur.netconf()
    assert routeur.supprimer() == 204

    sortie = capsys.readouterr().out
    assert "Cat8000V" in sortie
    assert routeur.nom_loopback() in sortie
    assert "<interfaces" in sortie


def test_datacenter_modele_et_actions_planb():
    """Niveau 4 : vérifie l'arbre JSON du tenant ACI et les 5 objets relus."""
    modele = datacenter.modele_tenant()
    tn = modele["fvTenant"]
    assert tn["attributes"]["name"] == datacenter.nom_tenant()

    classes_enfants = {list(c.keys())[0] for c in tn["children"]}
    assert classes_enfants == {"fvCtx", "fvBD", "vzFilter", "vzBrCP", "fvAp"}

    s = datacenter.connexion()
    tenants = datacenter.lister_tenants(s)
    assert datacenter.nom_tenant() in tenants
    assert datacenter.deployer(s) == 200
    objets = datacenter.verifier(s)
    assert len(objets) == 5
    assert datacenter.supprimer(s) == 200


@pytest.mark.parametrize(
    "cmd", ["inventaire", "sante", "deployer", "etat", "nettoyer"]
)
def test_atlas_argparse_et_commandes(cmd, capsys):
    """Niveau 5 : vérifie le parseur argparse et l'exécution des commandes d'atlas.py."""
    args = atlas.construire_parseur().parse_args([cmd])
    assert args.commande == cmd

    if cmd in ("etat", "deployer", "nettoyer"):
        atlas.COMMANDES[cmd]()
        sortie = capsys.readouterr().out
        assert commun.ETUDIANT in sortie
def test_webex_planb():
    """Bonus Webex : vérifie l'envoi simulé du rapport en mode Plan B."""
    msg = webex.envoyer_rapport()
    assert msg["roomId"] == "room-planb-e89"
   