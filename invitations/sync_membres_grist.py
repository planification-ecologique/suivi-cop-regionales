#!/usr/bin/env python3
"""
Grist « Suivi des COP » : inscrit comme membres du document les personnes ajoutées dans la table Accès.

Lancé par la tâche GitHub Actions .github/workflows/invitations-grist.yml (voir invitations/README.md).

DÉPÔT PUBLIC : les comptes rendus des passages (onglet Actions) sont visibles par tous. Ils ne contiennent donc
aucune donnée personnelle (ni adresse ni nom), seulement des numéros de ligne de la table Accès, des régions et des
rôles. Le détail (adresses) est écrit dans la table Journal du Grist, qui n'est lisible que par ses utilisateurs.

Ce que fait chaque passage :
  1. lit la table Accès (adresse, rôle, région) et la liste des membres du document ;
  2. calcule les adresses de la table Accès qui ne sont pas encore membres ;
  3. en simulation (par défaut) : les affiche, sans rien envoyer ;
     en mode envoi (variable ENVOI_INVITATIONS = oui) : les invite UNE PAR UNE,
     en relisant les membres juste avant chaque invitation ;
  4. écrit une ligne dans la table Journal du Grist pour les invitations envoyées.

Garde-fous (après les e-mails d'invitation reçus en plusieurs exemplaires le 07/12/2026) :
  - jamais de relance d'une invitation : en cas d'erreur, le passage s'arrête et signale l'échec ;
  - au plus MAX_INVITATIONS invitations par passage (10 par défaut) : le reste au passage suivant ;
  - si plus de SEUIL_ALERTE personnes (30 par défaut) sont à inviter d'un coup, rien n'est envoyé ;
  - jamais de retrait de membre, jamais de changement de rôle d'un membre existant, jamais « owners » ;
  - un seul passage à la fois (concurrency dans la tâche GitHub) ;
  - n'écrit que dans ce document : jamais dans l'ancien Grist gelé ;
  - sans secret GRIST_API_KEY (tâche pas encore configurée), le passage ne fait rien et se termine sans erreur.

Aucune dépendance : bibliothèque standard de Python 3.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

INSTANCE = os.environ.get("GRIST_URL") or "https://grist.numerique.gouv.fr/api"
DOC = os.environ.get("GRIST_DOC_ID") or "9EvcSpXcEeZypDsknPP6Wc"      # « Suivi des COP » (espace SGPE)
DOCS_INTERDITS = {"5kMuo4Wwssbw424dtFAZv4"}                            # ancien Grist, gelé le 08/12/2026
CLE = (os.environ.get("GRIST_API_KEY") or "").strip()
ENVOI = (os.environ.get("ENVOI_INVITATIONS") or "").strip().lower() == "oui"
MAX_INVITATIONS = int(os.environ.get("MAX_INVITATIONS") or 10)
SEUIL_ALERTE = int(os.environ.get("SEUIL_ALERTE") or 30)
# Liste blanche facultative, séparée par des virgules : « gouv.fr, maregionsud.fr » (vide = tous les domaines)
DOMAINES = [d.strip().lower().lstrip("*.@") for d in (os.environ.get("DOMAINES_AUTORISES") or "").split(",") if d.strip()]

# Rôle de la table Accès -> rôle de membre du document (même correspondance qu'à la bascule du 08/12/2026).
# Les droits réels viennent toujours de la table Accès et des règles d'accès du document.
ROLES = {"SGCOP": "editors", "Éditeur": "editors", "SGPE éditeur": "editors",
         "Lecteur": "viewers", "SGPE lecteur": "viewers"}
LIBELLES = {"editors": "Éditeur", "viewers": "Lecteur"}
ADRESSE = re.compile(r"^[^@\s,;]+@[^@\s,;]+\.[a-z]{2,}$")
UA = "suivi-cop-sync-membres/1.0 (GitHub Actions; planification-ecologique/scheduled-tasks)"


class Arret(Exception):
    """Arrêt volontaire, avec un message pour l'utilisateur."""


# ---------- API Grist ----------

def requete(methode, chemin, corps=None, delai=60):
    donnees = None if corps is None else json.dumps(corps).encode()
    req = urllib.request.Request(INSTANCE + chemin, data=donnees, method=methode, headers={
        "Authorization": f"Bearer {CLE}", "Content-Type": "application/json",
        "Accept": "application/json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=delai) as r:
        texte = r.read().decode()
    if not texte.strip():
        return None
    try:
        return json.loads(texte)
    except json.JSONDecodeError:
        raise Arret(f"{methode} {chemin.split('?')[0]} : réponse qui n'est pas du JSON (pare-feu de "
                    f"grist.numerique.gouv.fr ou maintenance ?) : {texte[:120]!r}")


def lire(chemin):
    """Lecture : relancée jusqu'à 3 fois si le serveur ne répond pas (une lecture ne change rien)."""
    for essai in range(4):
        try:
            return requete("GET", chemin)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise Arret(f"Accès refusé par Grist (HTTP {e.code}) : clé API absente, fausse ou régénérée, "
                            "ou compte qui n'est pas propriétaire du document. Vérifier le secret GRIST_API_KEY.")
            if e.code < 500 or essai == 3:
                raise
        except (urllib.error.URLError, TimeoutError):
            if essai == 3:
                raise
        time.sleep(15 * (essai + 1))


def membres_directs():
    """Adresses qui ont un accès direct au document (le partage par lien ne compte pas)."""
    return {u["email"].strip().lower(): u.get("access")
            for u in lire(f"/docs/{DOC}/access")["users"] if u.get("access")}


def personnes_acces():
    """Une entrée par adresse de la table Accès (une adresse peut avoir plusieurs lignes)."""
    q = "select id, Email_cle, Role, Region, Prenom_NOM from Acces order by id"
    lignes = lire(f"/docs/{DOC}/sql?q={urllib.parse.quote(q)}")["records"]
    personnes, ecartees = {}, []
    for r in lignes:
        f = r["fields"]
        email = (f.get("Email_cle") or "").strip().lower()
        role = ROLES.get(f.get("Role") or "")
        motif = None
        if not email:
            motif = "adresse vide"
        elif not ADRESSE.match(email) or email.endswith(".invalid"):
            motif = "adresse invalide ou de test"
        elif DOMAINES and not any(email.endswith("@" + d) or email.endswith("." + d) for d in DOMAINES):
            motif = "domaine hors liste DOMAINES_AUTORISES"
        elif not role:
            motif = f"rôle « {f.get('Role') or ''} » sans correspondance"
        if motif:
            ecartees.append({"ligne": f["id"], "motif": motif})
            continue
        p = personnes.setdefault(email, {"email": email, "role": role, "regions": [], "nom": f.get("Prenom_NOM") or "",
                                         "ligne": f["id"]})
        if role == "editors":                        # plusieurs lignes : le rôle le plus large l'emporte
            p["role"] = "editors"
        if f.get("Region") and f["Region"] not in p["regions"]:
            p["regions"].append(f["Region"])
    return personnes, ecartees


def ecrire_journal(envoyees):
    regions = sorted({r for p in envoyees for r in p["regions"]})
    perimetre = regions[0] if len(regions) == 1 else "Toutes les régions"
    detail = " ; ".join(f"{p['email']} ({', '.join(p['regions']) or 'sans région'}, {LIBELLES[p['role']]})" for p in envoyees)
    description = (f"Membres du document, tâche automatique GitHub Actions « Synchronisation Accès → membres » "
                   f"(planification-ecologique/scheduled-tasks) : {len(envoyees)} personne(s) de la table Accès "
                   f"invitée(s) comme membres, une par requête, sans relance : {detail}.")
    requete("POST", f"/docs/{DOC}/tables/Journal/records",
            {"records": [{"fields": {"Date": time.time(), "Perimetre": perimetre, "Description": description}}]})


# ---------- Compte rendu ----------

RESUME = []


def dire(ligne=""):
    print(ligne)
    RESUME.append(ligne)


def tableau(personnes, avec_resultat=False):
    if not personnes:
        return
    # Pas d'adresse ni de nom : le compte rendu d'un dépôt public est visible par tous.
    dire("| Ligne de la table Accès | Région | Rôle de membre" + (" | Résultat |" if avec_resultat else " |"))
    dire("|---|---|---" + ("|---|" if avec_resultat else "|"))
    for p in personnes:
        dire(f"| n° {p['ligne']} | {', '.join(p['regions'])} | {LIBELLES[p['role']]}"
             + (f" | {p.get('resultat', '')} |" if avec_resultat else " |"))


def publier_resume():
    chemin = os.environ.get("GITHUB_STEP_SUMMARY")
    if chemin:
        with open(chemin, "a", encoding="utf-8") as f:
            f.write("\n".join(RESUME) + "\n")


# ---------- Passage ----------

def passage():
    if not CLE:
        dire("Tâche pas encore configurée : secret GRIST_API_KEY absent (Settings > Secrets and variables > Actions). "
             "Rien n'est fait.")
        return 0
    if DOC in DOCS_INTERDITS:
        raise Arret(f"Document {DOC} interdit (ancien Grist gelé).")

    personnes, ecartees = personnes_acces()
    membres = membres_directs()
    a_inviter = sorted((p for e, p in personnes.items() if e not in membres), key=lambda p: p["ligne"])

    dire(f"## Grist « Suivi des COP » : membres depuis la table Accès")
    dire()
    dire(f"- Mode : **{'envoi des invitations' if ENVOI else 'simulation, rien n’est envoyé'}**")
    dire(f"- Table Accès : {len(personnes)} adresses ; membres directs du document : {len(membres)}")
    dire(f"- Adresses de la table Accès qui ne sont pas membres : **{len(a_inviter)}**")
    if ecartees:
        dire(f"- Lignes écartées : {len(ecartees)} — " + " ; ".join(f"ligne n° {x['ligne']} ({x['motif']})" for x in ecartees))
    dire()

    if not a_inviter:
        dire("Rien à faire.")
        return 0
    if len(a_inviter) > SEUIL_ALERTE:
        tableau(a_inviter)
        raise Arret(f"{len(a_inviter)} personnes à inviter d'un coup, au-delà du seuil d'alerte ({SEUIL_ALERTE}) : "
                    "rien n'est envoyé. Vérifier la table Accès ; si c'est normal, augmenter la variable SEUIL_ALERTE.")
    if not ENVOI:
        dire("Personnes qui seraient invitées :")
        dire()
        tableau(a_inviter)
        dire()
        dire("Pour envoyer les invitations, créer la variable `ENVOI_INVITATIONS` = `oui` "
             "(Settings > Secrets and variables > Actions > Variables).")
        return 0

    lot, reste = a_inviter[:MAX_INVITATIONS], a_inviter[MAX_INVITATIONS:]
    envoyees, echec = [], None
    for p in lot:
        # Relecture juste avant l'envoi : la personne a pu être inscrite entre-temps (à la main, par exemple).
        if p["email"] in membres_directs():
            p["resultat"] = "déjà membre : rien envoyé"
            continue
        try:
            requete("PATCH", f"/docs/{DOC}/access", {"delta": {"users": {p["email"]: p["role"]}}}, delai=300)
        except Exception as e:                          # jamais de relance : l'envoi a pu passer malgré l'erreur
            p["resultat"] = f"ÉCHEC, non relancé : {type(e).__name__} {getattr(e, 'code', '')}".strip()
            echec = p
            break
        p["resultat"] = "invitée"
        envoyees.append(p)
        time.sleep(2)

    dire("Invitations :")
    dire()
    tableau([p for p in lot if p.get("resultat")], avec_resultat=True)
    if reste and not echec:
        dire()
        dire(f"{len(reste)} autre(s) personne(s) au prochain passage (au plus {MAX_INVITATIONS} par passage).")

    if envoyees:
        try:
            ecrire_journal(envoyees)
        except Exception as e:
            dire()
            dire(f"⚠️ Invitations envoyées, mais la ligne du Journal n'a pas pu être écrite ({type(e).__name__}).")
    if echec:
        raise Arret(f"Invitation de la ligne n° {echec['ligne']} au résultat incertain : passage arrêté, rien n'est relancé. "
                    "Le passage suivant relira les membres avant toute nouvelle invitation.")
    return 0


def main():
    try:
        code = passage()
    except Arret as e:
        dire()
        dire(f"❌ {e}")
        code = 1
    except Exception as e:
        dire()
        dire(f"❌ Erreur inattendue : {type(e).__name__} {getattr(e, 'code', '')}".strip())
        code = 1
    publier_resume()
    return code


if __name__ == "__main__":
    sys.exit(main())
