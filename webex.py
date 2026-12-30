import os

import requests

import sante
from commun import DELAI, DOSSIER, ETUDIANT, PLAN_B, executer, param

URL_WEBEX = "https://webexapis.com/v1"
TITRE_ESPACE = f"Projet NetOps Atlas - {ETUDIANT}"


def entetes_webex():
    """Construit les en-têtes d'authentification Bearer pour l'API Webex."""
    return {
        "Authorization": f"Bearer {param('WEBEX_TOKEN')}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def formater_pour_webex(texte_md):
    """Convertit les tableaux Markdown (non supportés par Webex) en listes à puces propres."""
    lignes_propres = []
    entete_tableau = False
    for ligne in texte_md.splitlines():
        s = ligne.strip()
        if s.startswith("|") and s.endswith("|"):
            cellules = [c.strip() for c in s.strip("|").split("|")]
            if all(set(c) <= {":", "-", " "} for c in cellules):
                continue
            if not entete_tableau:
                entete_tableau = True
                continue
            cle = cellules[0].strip("*")
            details = " - ".join(cellules[1:])
            lignes_propres.append(f"- **{cle}** : {details}")
        else:
            entete_tableau = False
            lignes_propres.append(ligne)
    return "\n".join(lignes_propres)


def trouver_ou_creer_espace():
    """Récupère WEBEX_ROOM_ID ou trouve/crée l'espace Webex de l'étudiant (idempotent)."""
    if PLAN_B:
        return "room-planb-e89"

    room_id = os.getenv("WEBEX_ROOM_ID", "").strip()
    if room_id:
        return room_id

    r = requests.get(
        f"{URL_WEBEX}/rooms",
        headers=entetes_webex(),
        params={"max": 100},
        timeout=DELAI,
    )
    r.raise_for_status()
    for salon in r.json().get("items", []):
        if salon.get("title") == TITRE_ESPACE:
            return salon["id"]

    r_creer = requests.post(
        f"{URL_WEBEX}/rooms",
        headers=entetes_webex(),
        json={"title": TITRE_ESPACE},
        timeout=DELAI,
    )
    r_creer.raise_for_status()
    return r_creer.json()["id"]


def envoyer_rapport():
    """Génère le rapport de santé du campus et l'envoie mis en forme dans Webex."""
    sante.sante()
    fichier = DOSSIER / "rapport_sante.md"
    contenu = formater_pour_webex(fichier.read_text(encoding="utf-8"))

    room_id = trouver_ou_creer_espace()
    if PLAN_B:
        print(f"Rapport envoyé dans Webex ({TITRE_ESPACE}) [mode plan B]")
        return {"id": "msg-planb-e89", "roomId": room_id}

    r = requests.post(
        f"{URL_WEBEX}/messages",
        headers=entetes_webex(),
        json={"roomId": room_id, "markdown": contenu},
        timeout=DELAI,
    )
    r.raise_for_status()
    msg = r.json()
    print(f"Rapport envoyé dans l'espace Webex « {TITRE_ESPACE} » (HTTP {r.status_code})")
    return msg


if __name__ == "__main__":
    executer(envoyer_rapport)