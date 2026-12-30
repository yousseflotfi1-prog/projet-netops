# Projet NetOps - Atlas Distribution (E89)

Nom : Youssef Lotfi  
Code étudiant : E89 (Loopback189 : 10.100.89.1/32, Tenant ACI : Atlas-E89, sous-réseau 10.189.1.1/24)

## Installation

Créer et activer l'environnement virtuel Python puis installer les dépendances :

```
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Fichier .env

Copier le fichier .env.exemple en .env puis renseigner :
- ETUDIANT=E89
- les accès Catalyst Center Always-On (DNAC_URL, DNAC_USER, DNAC_PASSWORD)
- les accès du routeur Catalyst 8000v (XE_HOST, XE_USER, XE_PASSWORD, ports 443 et 830)
- les accès de l'APIC ACI Simulator (APIC_URL, APIC_USER, APIC_PASSWORD)

Note : les 29 et 30/12/2026, la sandbox Catalyst 8000v Always-On (devnetsandboxiosxec8k.cisco.com) ne répondait pas (erreur : Pas de réponse en 15 s : sandbox lente ou en panne). J'ai donc utilisé la sandbox Catalyst 8000v On-Demand (10.10.20.48) via VPN DevNet pour faire les tests en réel.

## Commandes

Avec l'outil principal atlas.py :

```
python atlas.py -h
python atlas.py inventaire
python atlas.py sante
python atlas.py etat
python atlas.py deployer
python atlas.py nettoyer
```

Scripts par niveau :
- python inventaire.py
- python sante.py
- python routeur.py (actions : lire, creer, verifier, netconf, supprimer)
- python datacenter.py (actions : lister, deployer, verifier, supprimer)

## Mode plan B

Si une sandbox est inaccessible, passer PLAN_B=1 dans le fichier .env pour utiliser les fichiers enregistrés du dossier planb sans envoyer de requêtes réseau.

## Bonus : Tests automatiques (pytest)

Le fichier test_atlas.py teste automatiquement les modules des niveaux 1 à 5 hors-ligne en mode plan B :

```
pytest -v
```

## Bonus : Notification Webex par API

Le script webex.py génère le rapport de santé du campus et l'envoie mis en forme dans un espace Webex via son API REST (variable WEBEX_TOKEN dans .env) :

```
python webex.py
```

## Bonus : Playbook Ansible (cisco.aci)

Le fichier playbook_aci.yml déploie et supprime de manière idempotente le tenant Atlas-E89 et ses objets (VRF, BD, EPG web/db, filtre et contrat PostgreSQL) avec la collection officielle cisco.aci :

```
ansible-galaxy collection install cisco.aci
ansible-playbook playbook_aci.yml
ansible-playbook playbook_aci.yml -e etat=absent
```