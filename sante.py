from datetime import datetime
from commun import DOSSIER, executer
from inventaire import equipements, jeton, lire

SEUIL_SANTE = 80
FICHIER_RAPPORT = DOSSIER / "rapport_sante.md"
ORDRE_PRIORITE = {"P1": 1, "P2": 2, "P3": 3, "P4": 4}


def sante_reseau(token):
    """Lit le score global et le résumé de santé des équipements."""
    reponse = lire(
        "/dna/intent/api/v1/network-health",
        token,
        "dnac_network_health.json",
    )
    return reponse[0] if reponse else {}


def sante_clients(token):
    """Lit le nombre et le score des clients par type (ALL, WIRED, WIRELESS)."""
    reponse = lire(
        "/dna/intent/api/v1/client-health",
        token,
        "dnac_client_health.json",
    )
    details = reponse[0].get("scoreDetail", []) if reponse else []
    resultat = {}
    for bloc in details:
        categorie = bloc.get("scoreCategory", {}).get("value")
        if categorie:
            resultat[categorie] = {
                "clients": bloc.get("clientCount", 0),
                "score": bloc.get("scoreValue", -1),
            }
    return resultat


def incidents_ouverts(token):
    """Lit les incidents actifs et les trie par priorité (P1 à P4)."""
    reponse = lire("/dna/intent/api/v1/issues", token, "dnac_issues.json")
    actifs = [
        inc for inc in reponse
        if str(inc.get("status", "")).lower() == "active"
    ]
    actifs.sort(key=lambda inc: ORDRE_PRIORITE.get(inc.get("priority"), 99))
    return actifs


def sante(seuil=SEUIL_SANTE, fichier_sortie=FICHIER_RAPPORT):
    """Génère le rapport Markdown de santé du campus."""
    token = jeton()
    liste_eq = equipements(token)
    reseau = sante_reseau(token)
    clients = sante_clients(token)
    incidents = incidents_ouverts(token)

    # 1. Calcul des 3 règles d'alerte
    alertes = []
    score = reseau.get("healthScore")
    if score is not None and 0 <= score < seuil:
        alertes.append(f"Santé du réseau à {score}, sous le seuil de {seuil}")

    injoignables = [
        eq.get("hostname", "?")
        for eq in liste_eq
        if eq.get("reachabilityStatus") != "Reachable"
    ]
    if injoignables:
        alertes.append(f"Équipements injoignables : {', '.join(injoignables)}")

    critiques = [inc for inc in incidents if inc.get("priority") in ("P1", "P2")]
    if critiques:
        alertes.append(f"{len(critiques)} incident(s) actif(s) de priorité P1 ou P2")

    # 2. Construction des 4 parties du rapport Markdown
    maintenant = datetime.now().strftime("%d/%m/%Y %H:%M")
    lignes = [f"# État du campus Atlas · {maintenant}", "", "## Alertes", ""]

    if alertes:
        for alerte in alertes:
            lignes.append(f"- {alerte}")
    else:
        lignes.append("- Aucune alerte.")

    bons = reseau.get("goodCount", 0)
    mauvais = reseau.get("badCount", 0)
    total = reseau.get("totalCount", len(liste_eq))
    score_txt = f"{score}/100" if score is not None and score >= 0 else "N/A"
    lignes += [
        "",
        "## Équipements",
        "",
        f"Score global : **{score_txt}** ({bons}/{total} en bonne santé, {mauvais} en mauvaise santé)",
        "",
        "| Nom | Adresse IP | Modèle | État |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for eq in liste_eq:
        lignes.append(
            f"| {eq.get('hostname') or '-'} | {eq.get('managementIpAddress') or '-'} "
            f"| {eq.get('platformId') or '-'} | {eq.get('reachabilityStatus') or '-'} |"
        )

    lignes += [
        "",
        "## Clients",
        "",
        "| Catégorie | Nombre de clients | Score de santé |",
        "| :--- | :--- | :--- |",
    ]
    libelles = {"ALL": "Tous (ALL)", "WIRED": "Filaires (WIRED)", "WIRELESS": "Sans fil (WIRELESS)"}
    for cle, libelle in libelles.items():
        info = clients.get(cle, {"clients": 0, "score": -1})
        sc = "Aucun client" if info["score"] == -1 else f"{info['score']}/100"
        lignes.append(f"| {libelle} | {info['clients']} | {sc} |")

    lignes += ["", "## Incidents ouverts", ""]
    if incidents:
        lignes += [
            "| Priorité | Catégorie | Description |",
            "| :--- | :--- | :--- |",
        ]
        for inc in incidents:
            lignes.append(
                f"| **{inc.get('priority', '?')}** | {inc.get('category', '-')} | {inc.get('name', '-')} |"
            )
    else:
        lignes.append("Aucun incident ouvert.")

    fichier_sortie.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print(f"Rapport généré : {fichier_sortie.name} ({len(alertes)} alerte(s))")


if __name__ == "__main__":
    executer(sante)