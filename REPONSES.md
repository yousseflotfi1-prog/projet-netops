# Réponses — Projet NetOps Atlas (Étudiant E89)

## Niveau 0 · Découverte avec Postman


1. **Quelle méthode HTTP sert à obtenir le jeton ? Pourquoi pas GET ?**
   - On utilise la méthode **`POST`** sur `/dna/system/api/v1/auth/token` (avec authentification HTTP Basic).
   - On n'utilise pas `GET` car, en architecture REST, `GET` sert uniquement à lire une ressource existante sans modifier l'état du serveur, alors que la demande de jeton **crée** une nouvelle session d'authentification temporaire côté contrôleur. De plus, `POST` (en HTTPS) évite que la requête d'authentification soit mise en cache ou exposée dans des historiques.

2. **Dans quel en-tête le jeton est-il ensuite envoyé ? Que se passe-t-il quand il expire ?**
   - Le jeton est envoyé dans l'en-tête HTTP **`X-Auth-Token`** pour toutes les requêtes suivantes.
   - Lorsqu'il expire (au bout d'environ 1 heure sur Catalyst Center), le contrôleur refuse les requêtes avec le code **`401 Unauthorized`**. Il faut alors relancer la requête `POST /dna/system/api/v1/auth/token` pour générer un nouveau jeton.

3. **Combien d'équipements compte le campus ? Lesquels sont injoignables ?**
   - Sur la sandbox Catalyst Center en direct (`https://sandboxdnac.cisco.com`), le campus compte **4 équipements** : `sw1` (`10.10.20.175`), `sw2` (`10.10.20.176`), `sw3` (`10.10.20.177`) et `sw4` (`10.10.20.178`).
   - Les 4 équipements ont l'état `"reachabilityStatus": "Reachable"` : **aucun équipement n'est injoignable** lors du relevé. *(Note : dans les données enregistrées du dossier `planb`, on compte 5 équipements dont `atlas-acc-02` est `"Unreachable"`.)*

---

## Niveau 1 · Premier script Python : l'inventaire

1. **À quoi sert le paramètre `timeout` ? Que se passe-t-il sans lui si la sandbox ne répond plus ?**
   - Le paramètre `timeout=DELAI` (ici `15` secondes) fixe la durée maximale d'attente d'une réponse du serveur HTTP avant d'abandonner la requête et de lever l'exception `requests.exceptions.Timeout`.
   - Par défaut dans `requests`, il n'y a **aucune limite de temps** (`timeout=None`) : sans lui, si la sandbox plante ou qu'un pare-feu bloque les paquets sans répondre, le script Python resterait **bloqué indéfiniment**.

2. **Que fait `raise_for_status()` ?**
   - Elle vérifie le code de retour HTTP de la réponse : si c'est un succès (`2xx`), le programme continue ; si c'est une erreur client (`4xx`, comme `401`) ou serveur (`5xx`), elle lève immédiatement une exception `HTTPError`, que `executer()` intercepte pour afficher un message clair sans trace Python.

3. **Pourquoi ranger les mots de passe dans `.env` plutôt que dans le code ?**
   - **Sécurité** : le code Python est enregistré dans Git ; séparer les secrets dans `.env` (exclu par `.gitignore`) évite de publier des mots de passe dans l'historique du dépôt.
   - **Maintenabilité** : on peut changer de serveur ou de mot de passe (par exemple quand une session sandbox est relancée) sans toucher au code Python.

4. **`verify=False` désactive la vérification du certificat : quel risque en production ?**
   - Désactiver la vérification du certificat TLS empêche Python de vérifier l'identité réelle du serveur distant.
   - En production, cela ouvre la porte à une attaque de **l'homme du milieu (*Man-in-the-Middle*)** : un attaquant sur le réseau pourrait présenter un faux certificat, intercepter la connexion HTTPS et **voler en clair les mots de passe / jetons API** ou falsifier les réponses.
---

## Niveau 1 · Premier script Python : l'inventaire

1. **À quoi sert le paramètre `timeout` ? Que se passe-t-il sans lui si la sandbox ne répond plus ?**
   - Le paramètre `timeout=DELAI` (ici `15` secondes) fixe la durée maximale d'attente d'une réponse du serveur HTTP avant d'abandonner la requête et de lever l'exception `requests.exceptions.Timeout`.
   - Par défaut dans `requests`, il n'y a **aucune limite de temps** (`timeout=None`) : sans lui, si la sandbox plante ou qu'un pare-feu bloque les paquets sans répondre, le script Python resterait **bloqué indéfiniment**.

2. **Que fait `raise_for_status()` ?**
   - Elle vérifie le code de retour HTTP de la réponse : si c'est un succès (`2xx`), le programme continue ; si c'est une erreur client (`4xx`, comme `401`) ou serveur (`5xx`), elle lève immédiatement une exception `HTTPError`, que `executer()` intercepte pour afficher un message clair sans trace Python.

3. **Pourquoi ranger les mots de passe dans `.env` plutôt que dans le code ?**
   - **Sécurité** : le code Python est enregistré dans Git ; séparer les secrets dans `.env` (exclu par `.gitignore`) évite de publier des mots de passe dans l'historique du dépôt.
   - **Maintenabilité** : on peut changer de serveur ou de mot de passe (par exemple quand une session sandbox est relancée) sans toucher au code Python.

4. **`verify=False` désactive la vérification du certificat : quel risque en production ?**
   - Désactiver la vérification du certificat TLS empêche Python de vérifier l'identité réelle du serveur distant.
   - En production, cela ouvre la porte à une attaque de **l'homme du milieu (*Man-in-the-Middle*)** : un attaquant sur le réseau pourrait présenter un faux certificat, intercepter la connexion HTTPS et **voler en clair les mots de passe / jetons API** ou falsifier les réponses.
---

## Niveau 1 · Premier script Python : l'inventaire

1. **À quoi sert le paramètre `timeout` ? Que se passe-t-il sans lui si la sandbox ne répond plus ?**
   - Le paramètre `timeout=DELAI` (ici `15` secondes) fixe la durée maximale d'attente d'une réponse du serveur HTTP avant d'abandonner la requête et de lever l'exception `requests.exceptions.Timeout`.
   - Par défaut dans `requests`, il n'y a **aucune limite de temps** (`timeout=None`) : sans lui, si la sandbox plante ou qu'un pare-feu bloque les paquets sans répondre, le script Python resterait **bloqué indéfiniment**.

2. **Que fait `raise_for_status()` ?**
   - Elle vérifie le code de retour HTTP de la réponse : si c'est un succès (`2xx`), le programme continue ; si c'est une erreur client (`4xx`, comme `401`) ou serveur (`5xx`), elle lève immédiatement une exception `HTTPError`, que `executer()` intercepte pour afficher un message clair sans trace Python.

3. **Pourquoi ranger les mots de passe dans `.env` plutôt que dans le code ?**
   - **Sécurité** : le code Python est enregistré dans Git ; séparer les secrets dans `.env` (exclu par `.gitignore`) évite de publier des mots de passe dans l'historique du dépôt.
   - **Maintenabilité** : on peut changer de serveur ou de mot de passe (par exemple quand une session sandbox est relancée) sans toucher au code Python.

4. **`verify=False` désactive la vérification du certificat : quel risque en production ?**
   - Désactiver la vérification du certificat TLS empêche Python de vérifier l'identité réelle du serveur distant.
   - En production, cela ouvre la porte à une attaque de **l'homme du milieu (*Man-in-the-Middle*)** : un attaquant sur le réseau pourrait présenter un faux certificat, intercepter la connexion HTTPS et **voler en clair les mots de passe / jetons API** ou falsifier les réponses.
---

## Niveau 1 · Premier script Python : l'inventaire

1. **À quoi sert le paramètre `timeout` ? Que se passe-t-il sans lui si la sandbox ne répond plus ?**
   - Le paramètre `timeout=DELAI` (ici `15` secondes) fixe la durée maximale d'attente d'une réponse du serveur HTTP avant d'abandonner la requête et de lever l'exception `requests.exceptions.Timeout`.
   - Par défaut dans `requests`, il n'y a **aucune limite de temps** (`timeout=None`) : sans lui, si la sandbox plante ou qu'un pare-feu bloque les paquets sans répondre, le script Python resterait **bloqué indéfiniment**.

2. **Que fait `raise_for_status()` ?**
   - Elle vérifie le code de retour HTTP de la réponse : si c'est un succès (`2xx`), le programme continue ; si c'est une erreur client (`4xx`, comme `401`) ou serveur (`5xx`), elle lève immédiatement une exception `HTTPError`, que `executer()` intercepte pour afficher un message clair sans trace Python.

3. **Pourquoi ranger les mots de passe dans `.env` plutôt que dans le code ?**
   - **Sécurité** : le code Python est enregistré dans Git ; séparer les secrets dans `.env` (exclu par `.gitignore`) évite de publier des mots de passe dans l'historique du dépôt.
   - **Maintenabilité** : on peut changer de serveur ou de mot de passe (par exemple quand une session sandbox est relancée) sans toucher au code Python.

4. **`verify=False` désactive la vérification du certificat : quel risque en production ?**
   - Désactiver la vérification du certificat TLS empêche Python de vérifier l'identité réelle du serveur distant.
   - En production, cela ouvre la porte à une attaque de **l'homme du milieu (*Man-in-the-Middle*)** : un attaquant sur le réseau pourrait présenter un faux certificat, intercepter la connexion HTTPS et **voler en clair les mots de passe / jetons API** ou falsifier les réponses.
---

## Niveau 1 · Premier script Python : l'inventaire

1. **À quoi sert le paramètre `timeout` ? Que se passe-t-il sans lui si la sandbox ne répond plus ?**
   - Le paramètre `timeout=DELAI` (ici `15` secondes) fixe la durée maximale d'attente d'une réponse du serveur HTTP avant d'abandonner la requête et de lever l'exception `requests.exceptions.Timeout`.
   - Par défaut dans `requests`, il n'y a **aucune limite de temps** (`timeout=None`) : sans lui, si la sandbox plante ou qu'un pare-feu bloque les paquets sans répondre, le script Python resterait **bloqué indéfiniment**.

2. **Que fait `raise_for_status()` ?**
   - Elle vérifie le code de retour HTTP de la réponse : si c'est un succès (`2xx`), le programme continue ; si c'est une erreur client (`4xx`, comme `401`) ou serveur (`5xx`), elle lève immédiatement une exception `HTTPError`, que `executer()` intercepte pour afficher un message clair sans trace Python.

3. **Pourquoi ranger les mots de passe dans `.env` plutôt que dans le code ?**
   - **Sécurité** : le code Python est enregistré dans Git ; séparer les secrets dans `.env` (exclu par `.gitignore`) évite de publier des mots de passe dans l'historique du dépôt.
   - **Maintenabilité** : on peut changer de serveur ou de mot de passe (par exemple quand une session sandbox est relancée) sans toucher au code Python.

4. **`verify=False` désactive la vérification du certificat : quel risque en production ?**
   - Désactiver la vérification du certificat TLS empêche Python de vérifier l'identité réelle du serveur distant.
   - En production, cela ouvre la porte à une attaque de **l'homme du milieu (*Man-in-the-Middle*)** : un attaquant sur le réseau pourrait présenter un faux certificat, intercepter la connexion HTTPS et **voler en clair les mots de passe / jetons API** ou falsifier les réponses.
4. **Quel code renvoie la requête sans jeton, et que signifie-t-il ?**
   - Elle renvoie le code **`401 Unauthorized`**, qui signifie que l'accès à la ressource nécessite une authentification valide et qu'aucun jeton (ou un jeton invalide) n'a été fourni.

5. **Que signifient les codes 200, 201, 204, 401 et 404 ?**
   - **`200 OK`** : Requête traitée avec succès ; le corps de la réponse contient la ressource demandée.
   - **`201 Created`** : Requête réussie ayant abouti à la **création** d'une nouvelle ressource.
   - **`204 No Content`** : Requête réussie (souvent une modification `PUT` ou suppression `DELETE`), sans contenu renvoyé dans le corps de la réponse.
   - **`401 Unauthorized`** : Authentification manquante, erronée ou jeton expiré.
   - **`404 Not Found`** : La ressource ou l'URL demandée n'existe pas sur le serveur.

6. **Dans le JSON de la requête 2, quelle clé contient la liste des équipements ? Citez trois champs d'un équipement.**
   - La liste des équipements se trouve dans la clé **`"response"`** (qui contient un tableau JSON `[...]`).
   - Trois champs d'un équipement :
     - `"hostname"` (nom de l'équipement, ex. `"sw1"`)
     - `"managementIpAddress"` (adresse IP d'administration, ex. `"10.10.20.175"`)
     - `"reachabilityStatus"` (état de joignabilité, ex. `"Reachable"`), ainsi que `"platformId"` ou `"softwareVersion"`.

---

### description partie par partie d'une requête réussie

Exemple avec la requête **« 3. Un équipement par son nom »** pour `sw1` :
- **Méthode HTTP** : `GET`
- **URL** : `https://sandboxdnac.cisco.com/dna/intent/api/v1/network-device?hostname=sw1`
- **En-têtes envoyés (Headers)** :
  - `X-Auth-Token: <jeton_JWT_obtenu_a_la_requete_1>`
  - `Accept: application/json`
- **Code de retour** : `200 OK`
- **Corps de la réponse (JSON, extrait des champs principaux)** :
  ```json
  {
    "response": [
      {
        "hostname": "sw1",
        "managementIpAddress": "10.10.20.175",
        "macAddress": "52:54:00:02:19:54",
        "platformId": "C9KV-UADP-8P",
        "softwareVersion": "17.12.1prd9",
        "role": "ACCESS",
        "reachabilityStatus": "Reachable"
      }
    ],
    "version": "1.0"
  }
  ```
  
---

## Niveau 1 · Premier script Python : l'inventaire

1. **À quoi sert le paramètre `timeout` ? Que se passe-t-il sans lui si la sandbox ne répond plus ?**
   - Le paramètre `timeout=DELAI` (ici `15` secondes) fixe la durée maximale d'attente d'une réponse du serveur HTTP avant d'abandonner la requête et de lever l'exception `requests.exceptions.Timeout`.
   - Par défaut dans `requests`, il n'y a **aucune limite de temps** (`timeout=None`) : sans lui, si la sandbox plante ou qu'un pare-feu bloque les paquets sans répondre, le script Python resterait **bloqué indéfiniment**.

2. **Que fait `raise_for_status()` ?**
   - Elle vérifie le code de retour HTTP de la réponse : si c'est un succès (`2xx`), le programme continue ; si c'est une erreur client (`4xx`, comme `401`) ou serveur (`5xx`), elle lève immédiatement une exception `HTTPError`, que `executer()` intercepte pour afficher un message clair sans trace Python.

3. **Pourquoi ranger les mots de passe dans `.env` plutôt que dans le code ?**
   - **Sécurité** : le code Python est enregistré dans Git ; séparer les secrets dans `.env` (exclu par `.gitignore`) évite de publier des mots de passe dans l'historique du dépôt.
   - **Maintenabilité** : on peut changer de serveur ou de mot de passe (par exemple quand une session sandbox est relancée) sans toucher au code Python.

4. **`verify=False` désactive la vérification du certificat : quel risque en production ?**
   - Désactiver la vérification du certificat TLS empêche Python de vérifier l'identité réelle du serveur distant.
   - En production, cela ouvre la porte à une attaque de **l'homme du milieu (*Man-in-the-Middle*)** : un attaquant sur le réseau pourrait présenter un faux certificat, intercepter la connexion HTTPS et **voler en clair les mots de passe / jetons API** ou falsifier les réponses.