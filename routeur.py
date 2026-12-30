import json
import sys
from xml.dom import minidom

import requests
from ncclient import manager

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

ENTETES = {
    "Accept": "application/yang-data+json",
    "Content-Type": "application/yang-data+json",
}


def nom_loopback():
    """Renvoie le nom de la Loopback de l'étudiant (ex: E89 -> Loopback189)."""
    return f"Loopback{100 + numero_etudiant()}"


def adresse_loopback():
    """Renvoie l'adresse IPv4 de la Loopback (ex: E89 -> 10.100.89.1)."""
    return f"10.100.{numero_etudiant()}.1"


def description_loopback():
    """Renvoie la description normalisée de l'interface étudiant."""
    return f"Projet Atlas - etudiant {ETUDIANT}"


def hote_xe():
    """Lit XE_HOST en retirant un éventuel préfixe https:// accidentel."""
    return param("XE_HOST").replace("https://", "").replace("http://", "").rstrip("/")


def url_restconf(chemin):
    """Construit l'URL RESTCONF complète sur le routeur IOS XE."""
    port = param("XE_RESTCONF_PORT", "443")
    return f"https://{hote_xe()}:{port}/restconf/data/{chemin}"


def auth_xe():
    """Identifiants HTTP Basic du routeur IOS XE."""
    return (param("XE_USER"), param("XE_PASSWORD"))


def charger_interfaces():
    """Retourne la liste des interfaces YANG ietf-interfaces."""
    if PLAN_B:
        texte = json.dumps(planb("restconf_interfaces.json"))
        texte = (
            texte.replace("Loopback107", nom_loopback())
            .replace("10.100.7.1", adresse_loopback())
            .replace("E07", ETUDIANT)
        )
        donnees = json.loads(texte)
    else:
        r = requests.get(
            url_restconf("ietf-interfaces:interfaces"),
            headers=ENTETES,
            auth=auth_xe(),
            verify=VERIFIER_TLS,
            timeout=DELAI,
        )
        r.raise_for_status()
        donnees = r.json()
    return donnees.get("ietf-interfaces:interfaces", {}).get("interface", [])


def trouver_loopback():
    """Cherche la Loopback de l'étudiant dans les interfaces ; renvoie le dict ou None."""
    cible = nom_loopback()
    for intf in charger_interfaces():
        if intf.get("name") == cible:
            return intf
    return None


def lire():
    """Affiche le nom du routeur et le tableau de ses interfaces (RESTCONF GET)."""
    if PLAN_B:
        nom_routeur = planb("restconf_hostname.json").get(
            "Cisco-IOS-XE-native:hostname", "?"
        )
    else:
        r = requests.get(
            url_restconf("Cisco-IOS-XE-native:native/hostname"),
            headers=ENTETES,
            auth=auth_xe(),
            verify=VERIFIER_TLS,
            timeout=DELAI,
        )
        r.raise_for_status()
        nom_routeur = r.json().get("Cisco-IOS-XE-native:hostname", "?")

    interfaces = charger_interfaces()
    print(f"Routeur : {nom_routeur}")
    print(f"{'Interface':<20} {'Adresse':<30} {'Active':<7} {'Description'}")
    for intf in interfaces:
        nom = intf.get("name", "-")
        adresses = intf.get("ietf-ip:ipv4", {}).get("address", [])
        if adresses:
            adr = f"{adresses[0].get('ip', '')}/{adresses[0].get('netmask', '')}"
        else:
            adr = "-"
        active = str(intf.get("enabled", False))
        desc = intf.get("description", "")
        print(f"{nom:<20} {adr:<30} {active:<7} {desc}")


def creer():
    """Crée ou met à jour la Loopback de l'étudiant (RESTCONF PUT)."""
    nom = nom_loopback()
    ip = adresse_loopback()
    if PLAN_B:
        print(f"{nom} : créée (mode plan B)")
        return 201

    corps = {
        "ietf-interfaces:interface": {
            "name": nom,
            "description": description_loopback(),
            "type": "iana-if-type:softwareLoopback",
            "enabled": True,
            "ietf-ip:ipv4": {
                "address": [{"ip": ip, "netmask": "255.255.255.255"}]
            },
        }
    }
    r = requests.put(
        url_restconf(f"ietf-interfaces:interfaces/interface={nom}"),
        headers=ENTETES,
        auth=auth_xe(),
        json=corps,
        verify=VERIFIER_TLS,
        timeout=DELAI,
    )
    r.raise_for_status()
    etat = "créée" if r.status_code == 201 else "déjà là / mise à jour"
    print(f"{nom} : {etat} (HTTP {r.status_code})")
    return r.status_code


def verifier():
    """Relit les interfaces et confirme que la Loopback existe avec la bonne IP."""
    nom = nom_loopback()
    ip_attendue = adresse_loopback()
    intf = trouver_loopback()
    if not intf:
        raise SystemExit(f"Vérification échouée : {nom} est absente du routeur")

    adresses = intf.get("ietf-ip:ipv4", {}).get("address", [])
    ip_lue = adresses[0].get("ip") if adresses else None
    masque = adresses[0].get("netmask", "") if adresses else ""
    if ip_lue != ip_attendue:
        raise SystemExit(
            f"Vérification échouée : adresse lue {ip_lue} != attendue {ip_attendue}"
        )

    desc = intf.get("description", "")
    print(f"Vérification : {nom} {ip_lue}/{masque} « {desc} »")
    return True


def netconf():
    """Lit la configuration de la Loopback en NETCONF (SSH port 830) et affiche le XML."""
    nom = nom_loopback()
    if PLAN_B:
        xml_brut = (
            planb("netconf_loopback.xml")
            .replace("Loopback107", nom)
            .replace("10.100.7.1", adresse_loopback())
            .replace("E07", ETUDIANT)
        )
    else:
        filtre = f"""
        <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
          <interface>
            <name>{nom}</name>
          </interface>
        </interfaces>
        """
        try:
            with manager.connect(
                host=hote_xe(),
                port=int(param("XE_NETCONF_PORT", "830")),
                username=param("XE_USER"),
                password=param("XE_PASSWORD"),
                hostkey_verify=False,
                device_params={"name": "iosxe"},
                look_for_keys=False,
                allow_agent=False,
                timeout=DELAI,
            ) as m:
                xml_brut = m.get_config(
                    source="running", filter=("subtree", filtre)
                ).xml
        except Exception as e:
            raise SystemExit(
                f"Connexion NETCONF (port {param('XE_NETCONF_PORT', '830')}) impossible : {e}\n"
                "Astuce : si le port 830 est bloqué par votre réseau, testez avec PLAN_B=1."
            )

    joli_xml = minidom.parseString(xml_brut).toprettyxml(indent="  ")
    lignes = [ligne for ligne in joli_xml.splitlines() if ligne.strip()]
    print("\n".join(lignes))


def supprimer():
    """Supprime la Loopback de l'étudiant ; sans erreur si déjà absente (RESTCONF DELETE)."""
    nom = nom_loopback()
    if PLAN_B:
        print(f"{nom} : supprimée (mode plan B)")
        return 204

    r = requests.delete(
        url_restconf(f"ietf-interfaces:interfaces/interface={nom}"),
        headers=ENTETES,
        auth=auth_xe(),
        verify=VERIFIER_TLS,
        timeout=DELAI,
    )
    if r.status_code == 404:
        print(f"{nom} : déjà absente (HTTP 404 ignoré)")
        return 404
    r.raise_for_status()
    print(f"{nom} : supprimée (HTTP {r.status_code})")
    return r.status_code


ACTIONS = {
    "lire": lire,
    "creer": creer,
    "verifier": verifier,
    "netconf": netconf,
    "supprimer": supprimer,
}


def principal():
    if len(sys.argv) > 1:
        action = sys.argv[1].lower()
        if action not in ACTIONS:
            raise SystemExit(
                f"Action inconnue '{action}'. Choisissez parmi : {', '.join(ACTIONS)}"
            )
        ACTIONS[action]()
    else:
        lire()
        creer()
        verifier()
        netconf()


if __name__ == "__main__":
    executer(principal)