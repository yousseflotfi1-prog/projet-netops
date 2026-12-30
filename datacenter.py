import json
import sys

import requests

from commun import (
    DELAI,
    ETUDIANT,
    PLAN_B,
    VERIFIER_TLS,
    executer,
    numero_etudiant,
    param,
    planb,
)

LIBELLES_ACI = {
    "fvAEPg": "EPG",
    "fvBD": "Bridge domain",
    "fvCtx": "VRF",
    "vzBrCP": "Contrat",
}


def nom_tenant():
    """Renvoie le nom du tenant ACI de l'étudiant (ex: Atlas-E89)."""
    return f"Atlas-{ETUDIANT}"


def sous_reseau_bd():
    """Renvoie la passerelle du Bridge Domain (ex: E89 -> 10.189.1.1/24)."""
    return f"10.{100 + numero_etudiant()}.1.1/24"


def url_apic():
    """Renvoie l'URL de base de l'APIC nettoyée."""
    return param("APIC_URL").replace("https:https://", "https://").rstrip("/")


def connexion():
    """Ouvre une session authentifiée sur l'APIC (cookie APIC-cookie conservé)."""
    s = requests.Session()
    s.verify = VERIFIER_TLS
    if PLAN_B:
        planb("aci_login.json")
        return s

    corps = {
        "aaaUser": {
            "attributes": {
                "name": param("APIC_USER"),
                "pwd": param("APIC_PASSWORD"),
            }
        }
    }
    r = s.post(f"{url_apic()}/api/aaaLogin.json", json=corps, timeout=DELAI)
    r.raise_for_status()
    return s


def lister_tenants(s):
    """Retourne la liste des noms de tenants présents sur l'APIC."""
    if PLAN_B:
        texte = json.dumps(planb("aci_tenants.json")).replace("Atlas-E07", nom_tenant())
        donnees = json.loads(texte)
    else:
        r = s.get(f"{url_apic()}/api/class/fvTenant.json", timeout=DELAI)
        r.raise_for_status()
        donnees = r.json()

    return [
        item["fvTenant"]["attributes"]["name"]
        for item in donnees.get("imdata", [])
        if "fvTenant" in item
    ]


def afficher_tenants(s):
    """Affiche le nombre et un aperçu des tenants de l'APIC."""
    noms = lister_tenants(s)
    apercu = ", ".join(noms[:8]) + (", ..." if len(noms) > 8 else "")
    print(f"{len(noms)} tenants sur l'APIC : {apercu}")


def modele_tenant():
    """Construit l'arbre JSON complet du tenant ACI (VRF, BD, AP, EPG, filtre, contrat)."""
    return {
        "fvTenant": {
            "attributes": {
                "name": nom_tenant(),
                "descr": f"Projet NetOps, etudiant {ETUDIANT}",
            },
            "children": [
                {"fvCtx": {"attributes": {"name": "vrf-prod"}}},
                {
                    "fvBD": {
                        "attributes": {"name": "bd-boutique"},
                        "children": [
                            {"fvRsCtx": {"attributes": {"tnFvCtxName": "vrf-prod"}}},
                            {"fvSubnet": {"attributes": {"ip": sous_reseau_bd()}}},
                        ],
                    }
                },
                {
                    "vzFilter": {
                        "attributes": {"name": "postgresql"},
                        "children": [
                            {
                                "vzEntry": {
                                    "attributes": {
                                        "name": "tcp-5432",
                                        "etherT": "ip",
                                        "prot": "tcp",
                                        "dFromPort": "5432",
                                        "dToPort": "5432",
                                    }
                                }
                            }
                        ],
                    }
                },
                {
                    "vzBrCP": {
                        "attributes": {"name": "web-vers-db"},
                        "children": [
                            {
                                "vzSubj": {
                                    "attributes": {"name": "sql"},
                                    "children": [
                                        {
                                            "vzRsSubjFiltAtt": {
                                                "attributes": {
                                                    "tnVzFilterName": "postgresql"
                                                }
                                            }
                                        }
                                    ],
                                }
                            }
                        ],
                    }
                },
                {
                    "fvAp": {
                        "attributes": {"name": "boutique"},
                        "children": [
                            {
                                "fvAEPg": {
                                    "attributes": {"name": "web"},
                                    "children": [
                                        {
                                            "fvRsBd": {
                                                "attributes": {
                                                    "tnFvBDName": "bd-boutique"
                                                }
                                            }
                                        },
                                        {
                                            "fvRsCons": {
                                                "attributes": {
                                                    "tnVzBrCPName": "web-vers-db"
                                                }
                                            }
                                        },
                                    ],
                                }
                            },
                            {
                                "fvAEPg": {
                                    "attributes": {"name": "db"},
                                    "children": [
                                        {
                                            "fvRsBd": {
                                                "attributes": {
                                                    "tnFvBDName": "bd-boutique"
                                                }
                                            }
                                        },
                                        {
                                            "fvRsProv": {
                                                "attributes": {
                                                    "tnVzBrCPName": "web-vers-db"
                                                }
                                            }
                                        },
                                    ],
                                }
                            },
                        ],
                    }
                },
            ],
        }
    }


def deployer(s):
    """Déploie le tenant complet en un seul POST sur /api/mo/uni.json."""
    nom = nom_tenant()
    if PLAN_B:
        print(f"{nom} : déployé (mode plan B)")
        return 200

    r = s.post(f"{url_apic()}/api/mo/uni.json", json=modele_tenant(), timeout=DELAI)
    r.raise_for_status()
    print(f"{nom} : déployé (HTTP {r.status_code})")
    return r.status_code


def objets_tenant(s):
    """Relit les objets enfants du tenant (VRF, BD, EPG, Contrat)."""
    nom = nom_tenant()
    if PLAN_B:
        texte = json.dumps(planb("aci_tenant_contenu.json")).replace("Atlas-E07", nom)
        donnees = json.loads(texte)
    else:
        chemin = (
            f"{url_apic()}/api/mo/uni/tn-{nom}.json"
            "?query-target=subtree&target-subtree-class=fvCtx,fvBD,fvAEPg,vzBrCP"
        )
        r = s.get(chemin, timeout=DELAI)
        r.raise_for_status()
        donnees = r.json()

    objets = []
    for item in donnees.get("imdata", []):
        for classe, contenu in item.items():
            nom_obj = contenu.get("attributes", {}).get("name", "?")
            objets.append((classe, nom_obj))
    return objets


def verifier(s):
    """Vérifie et affiche les objets déployés dans le tenant de l'étudiant."""
    nom = nom_tenant()
    objets = objets_tenant(s)
    if not objets:
        raise SystemExit(f"Vérification échouée : aucun objet trouvé dans {nom}")

    objets.sort(key=lambda x: (LIBELLES_ACI.get(x[0], x[0]), x[1]))
    for classe, nom_obj in objets:
        libelle = LIBELLES_ACI.get(classe, classe)
        print(f"  {libelle:<14} {nom_obj}")
    return objets


def supprimer(s):
    """Supprime le tenant complet de l'étudiant."""
    nom = nom_tenant()
    if PLAN_B:
        print(f"{nom} : supprimé (mode plan B)")
        return 200

    r = s.delete(f"{url_apic()}/api/mo/uni/tn-{nom}.json", timeout=DELAI)
    if r.status_code == 404:
        print(f"{nom} : déjà absent")
        return 404
    r.raise_for_status()
    print(f"{nom} : supprimé (HTTP {r.status_code})")
    return r.status_code


def principal():
    s = connexion()
    ACTIONS = {
        "lister": lambda: afficher_tenants(s),
        "deployer": lambda: deployer(s),
        "verifier": lambda: verifier(s),
        "supprimer": lambda: supprimer(s),
    }
    if len(sys.argv) > 1:
        action = sys.argv[1].lower()
        if action not in ACTIONS:
            raise SystemExit(
                f"Action inconnue '{action}'. Choisissez parmi : {', '.join(ACTIONS)}"
            )
        ACTIONS[action]()
    else:
        afficher_tenants(s)
        deployer(s)
        verifier(s)


if __name__ == "__main__":
    executer(principal)