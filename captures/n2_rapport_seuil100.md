# État du campus Atlas · 29/12/2026 19:38

## Alertes

- Santé du réseau à 75, sous le seuil de 100
- Équipements injoignables : atlas-acc-02
- 2 incident(s) actif(s) de priorité P1 ou P2

## Équipements

Score global : **75/100** (3/5 en bonne santé, 1 en mauvaise santé)

| Nom | Adresse IP | Modèle | État |
| :--- | :--- | :--- | :--- |
| atlas-core-01 | 10.10.20.80 | C9300-24U | Reachable |
| atlas-acc-01 | 10.10.20.81 | C9300-24U | Reachable |
| atlas-acc-02 | 10.10.20.82 | C9300-24U | Unreachable |
| atlas-wlc-01 | 10.10.20.51 | C9800-CL-K9 | Reachable |
| atlas-ap-01 | 10.10.20.243 | C9120AXE-E | Reachable |

## Clients

| Catégorie | Nombre de clients | Score de santé |
| :--- | :--- | :--- |
| Tous (ALL) | 57 | 86/100 |
| Filaires (WIRED) | 18 | 100/100 |
| Sans fil (WIRELESS) | 39 | 79/100 |

## Incidents ouverts

| Priorité | Catégorie | Description |
| :--- | :--- | :--- |
| **P1** | Availability | Network Device 10.10.20.82 Is Unreachable From Controller |
| **P2** | Connectivity | Interface GigabitEthernet1/0/24 is down on atlas-acc-01 |
| **P3** | Device | High CPU utilization on atlas-wlc-01 |
