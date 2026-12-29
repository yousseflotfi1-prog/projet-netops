"""Outils communs du projet Atlas : configuration, plan B, gestion des erreurs.

Fourni par le formateur. Les scripts des niveaux 1 à 5 l'importent.
"""
import json
import os
from pathlib import Path

import requests
import urllib3
from dotenv import load_dotenv

DOSSIER = Path(__file__).resolve().parent
load_dotenv(DOSSIER / ".env")

PLAN_B = os.getenv("PLAN_B", "0") == "1"
VERIFIER_TLS = os.getenv("VERIFIER_TLS", "0") == "1"
ETUDIANT = os.getenv("ETUDIANT", "E00")  # code de l'étudiant : E01, E02…
DELAI = 15  # secondes avant d'abandonner une requête

if not VERIFIER_TLS:
    # Les sandboxes présentent des certificats que le poste ne reconnaît pas :
    # on désactive la vérification, et l'alerte qui l'accompagne. Jamais en production.
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def param(nom, defaut=None):
    """Lit une variable du fichier .env ; arrête le script si elle manque."""
    valeur = os.getenv(nom, defaut)
    if not valeur and not PLAN_B:
        raise SystemExit(f"Variable {nom} absente du fichier .env")
    return valeur or ""


def numero_etudiant():
    """'E07' -> 7"""
    return int(ETUDIANT[1:])


def planb(nom):
    """Renvoie une réponse enregistrée du dossier planb : JSON décodé, ou texte."""
    fichier = DOSSIER / "planb" / nom
    texte = fichier.read_text(encoding="utf-8")
    return json.loads(texte) if fichier.suffix == ".json" else texte


def executer(fonction, *args):
    """Lance une fonction et traduit les erreurs réseau en messages clairs."""
    try:
        return fonction(*args)
    except requests.exceptions.HTTPError as e:
        r = e.response
        if r.status_code == 401:
            raise SystemExit("401 : identifiants refusés, vérifiez le fichier .env")
        raise SystemExit(f"Erreur HTTP {r.status_code} sur {r.request.method} {r.url}\n{r.text[:300]}")
    except requests.exceptions.Timeout:
        raise SystemExit(f"Pas de réponse en {DELAI} s : sandbox lente ou en panne, passez en plan B")
    except requests.exceptions.ConnectionError:
        raise SystemExit("Sandbox injoignable : vérifiez l'adresse dans .env, ou passez en plan B (PLAN_B=1)")
