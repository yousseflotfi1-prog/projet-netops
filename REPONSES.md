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

### Preuve : description partie par partie d'une requête réussie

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

---

## Niveau 2 · Superviser le campus

1. **Les trois ressources renvoient-elles la même structure JSON ? Laquelle est la plus difficile à lire, et pourquoi ?**
   - Bien que les trois réponses partagent la même enveloppe racine (`{"version": "1.0", "response": [...]}`), l'intérieur de `"response"` est très différent :
     - `/issues` renvoie directement une liste plate d'objets incidents ;
     - `/network-health` renvoie une liste contenant un unique dictionnaire de synthèse globale ;
     - **`/client-health` est la plus difficile à lire** car elle comporte **plusieurs niveaux d'imbrication** (`response[0]` → liste `scoreDetail` → sous-objet `scoreCategory.value` pour distinguer `ALL`, `WIRED`, `WIRELESS`, ainsi qu'une sous-liste `scoreList` par tranche de qualité), avec en plus la convention spéciale `scoreValue = -1` lorsqu'aucun client n'est présent.

2. **Votre rapport compte combien de requêtes ? Comment le rendre plus rapide s'il fallait le lancer toutes les 5 minutes ?**
   - Le script envoie **5 requêtes HTTP** : `1 POST` d'authentification (`jeton()`) suivi de `4 GET` (`network-device`, `network-health`, `client-health`, `issues`).
   - Pour l'accélérer lors d'une exécution toutes les 5 minutes :
     1. **Mettre le jeton en cache** : le jeton étant valide environ 1 heure, on peut le réutiliser sur ~12 exécutions sans refaire `POST /auth/token` (en ne le renouvelant qu'en cas de `401`).
     2. **Utiliser `requests.Session()`** pour conserver la connexion TCP/TLS ouverte (*Keep-Alive*) entre les 4 requêtes `GET`.
     3. **Lancer les 4 `GET` en parallèle** (par exemple avec `concurrent.futures.ThreadPoolExecutor`), puisqu'ils sont indépendants une fois le jeton obtenu.

3. **Comparez avec la supervision SNMP : qu'apporte un contrôleur comme Catalyst Center ?**
   - En **SNMP traditionnel**, l'outil de supervision doit interroger équipement par équipement des OID bas niveau (compteurs d'interfaces, CPU, mémoire) sans vision globale.
   - Un **contrôleur SDN comme Catalyst Center** centralise toute la topologie derrière **une seule API REST/JSON**, calcule automatiquement des **scores de santé agrégés** (équipements + expérience des clients filaires et Wi-Fi) et corrèle les pannes en **incidents qualifiés et priorisés de P1 à P4**.

---

## Niveau 3 · Configurer un routeur IOS XE par API

1. **Lancez `creer` deux fois. Quels codes HTTP obtenez-vous, et pourquoi sont-ils différents ?**
   - Au **premier appel** (l'interface `Loopback189` n'existe pas encore sur le routeur), RESTCONF renvoie **`201 Created`** pour indiquer qu'une nouvelle ressource vient d'être créée.
   - Au **second appel** (l'interface existe déjà), RESTCONF renvoie **`204 No Content`** : la ressource existante est remplacée/mise à jour avec succès sans corps de réponse (propriété d'**idempotence** de `PUT`).

2. **`PUT`, `PATCH` ou `POST` pour créer une interface : quelle différence ?**
   - **`PUT`** (sur l'URL cible `.../interface=Loopback189`) **crée ou remplace entièrement** l'interface : il est **idempotent** (le relancer plusieurs fois donne exactement le même état final sans erreur).
   - **`PATCH`** réalise une **modification partielle** : il fusionne uniquement les champs envoyés sans écraser les autres paramètres existants de l'interface.
   - **`POST`** (sur la collection parente `.../interfaces`) sert uniquement à **créer** un nouvel élément : si `Loopback189` existe déjà, un second `POST` échoue avec **`409 Conflict`** (non idempotent).

3. **Comparez la Loopback lue en RESTCONF (JSON) et en NETCONF (XML) : est-ce le même modèle YANG ?**
   - **Oui, c'est exactement le même modèle YANG standardisé `ietf-interfaces`** (augmenté par `ietf-ip` pour l'adressage IPv4 et `iana-if-type` pour le type `softwareLoopback`), avec exactement les mêmes feuilles (`name`, `description`, `type`, `enabled`, `ipv4/address/ip`, `netmask`).
   - Seuls **l'encodage et le transport** diffèrent : **JSON sur HTTPS (port 443)** avec préfixes de modules (`ietf-interfaces:interface`) pour RESTCONF, contre **XML sur SSH (port 830)** avec espaces de noms `xmlns="urn:ietf:params:xml:ns:yang:..."` dans `<rpc-reply>` pour NETCONF.

4. **Connectez-vous en SSH au routeur et tapez `show running-config interface Loopback1xx` : que voyez-vous ?**
   - Sur le routeur Catalyst 8000v (`10.10.20.48`), la configuration envoyée par modèle YANG via RESTCONF est immédiatement traduite dans la `running-config` native IOS XE :
     ```text
     interface Loopback189
      description Projet Atlas - etudiant E89
      ip address 10.100.89.1 255.255.255.255
     end
     ```
     
---

## Niveau 4 · Datacenter SDN avec ACI

1. **Lancez `deployer` deux fois : que se passe-t-il ? Pourquoi est-ce une qualité ?**
   - L'APIC répond **`HTTP 200`** aux deux appels sans générer d'erreur ni créer de doublon : l'état du tenant `Atlas-E89` reste strictement identique.
   - Cette propriété d'**idempotence** est essentielle en automatisation NetOps : un opérateur ou un pipeline CI/CD peut relancer un déploiement sans crainte après un doute ou une coupure réseau, avec la garantie d'obtenir exactement l'architecture cible sans effet de bord.

2. **Quel EPG fournit le contrat, lequel le consomme ? Que se passe-t-il pour un flux HTTP de `web` vers `db` ?**
   - L'EPG **`db`** **fournit** le contrat `web-vers-db` (`fvRsProv`, car PostgreSQL expose le service sur le port `TCP 5432`), et l'EPG **`web`** le **consomme** (`fvRsCons`).
   - Par défaut, Cisco ACI applique un modèle **liste blanche (*Zero-Trust*)** qui bloque tout flux non autorisé explicitement entre deux EPG. Le contrat `web-vers-db` n'autorisant que le filtre `postgresql` (`TCP 5432`), un flux **HTTP (`TCP 80` / `443`)** de `web` vers `db` est **bloqué par la fabrique ACI**.

3. **Ouvrez l'interface web de l'APIC et retrouvez votre tenant : quel lien voyez-vous entre l'objet de l'interface et votre JSON ?**
   - L'arborescence graphique dans le menu gauche du tenant `Atlas-E89` correspond **exactement à l'arbre hiérarchique `"children"` du JSON envoyé** (*Management Information Tree* d'ACI) : `fvTenant` (`Atlas-E89`) contient `fvAp` (`boutique`) → `fvAEPg` (`web`, `db`), `fvCtx` (`vrf-prod`), `fvBD` (`bd-boutique` → `fvSubnet` `10.189.1.1/24`), `vzBrCP` (`web-vers-db`) et `vzFilter` (`postgresql`). L'interface web de l'APIC consomme elle-même exactement cette API REST.

4. **Comparez avec le niveau 3 : ici, on décrit une intention ou on configure des équipements ?**
   - Au **Niveau 3**, on configurait directement **un équipement individuel** (une interface IP précise sur un routeur IOS XE donné).
   - Au **Niveau 4** avec ACI, **on décrit une intention applicative** (*approche déclarative / Intent-Based Networking*) : on indique au contrôleur central que les serveurs `web` ne doivent communiquer avec `db` qu'en `TCP 5432` sur le réseau `10.189.1.1/24`, sans jamais désigner de switch physique, de numéro de port, de VLAN ni d'ACL. C'est l'APIC qui traduit cette politique et configure automatiquement tous les switches du datacenter.