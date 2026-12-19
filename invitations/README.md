# Invitations : membres du Grist depuis la table Accès

Tâche planifiée qui inscrit comme **membres du document** Grist « Suivi des COP » (espace SGPE, `9EvcSpXcEeZypDsknPP6Wc`) les personnes ajoutées dans la table **Accès**.

Une personne inscrite reçoit l'e-mail d'invitation de Grist et voit le document dans son espace Grist.

Ce qu'elle peut voir ou modifier dans le document dépend toujours de sa ligne dans la table Accès et des règles d'accès du document.

## Fichiers

| Fichier | Rôle |
|---|---|
| `.github/workflows/invitations-grist.yml` (racine du dépôt) | La tâche GitHub Actions : quand elle tourne, avec quels réglages |
| `invitations/sync_membres_grist.py` | Le programme lancé à chaque passage (Python 3, sans dépendance) |

## Déroulement d'un passage

**Fréquence.** Un passage a lieu toutes les 30 minutes, du lundi au vendredi, de 7 h à 20 h (heure de Paris en hiver ; en été, de 8 h à 21 h). Les passages peuvent avoir quelques minutes de retard. On peut aussi lancer un passage à la main : onglet **Actions**, tâche « Invitations Grist : membres depuis la table Accès », bouton **Run workflow**. Le formulaire propose une case **Simulation seulement**, cochée par défaut : un lancement manuel reste alors une simulation, même si la variable `ENVOI_INVITATIONS` vaut `oui`. Pour qu'un lancement manuel puisse envoyer, décocher cette case (l'envoi exige toujours `ENVOI_INVITATIONS` = `oui`).

**Étapes.** À chaque passage :
1. GitHub démarre une machine Ubuntu temporaire, y copie ce dépôt et donne au programme la clé API, lue dans le secret `GRIST_API_KEY`.
2. Le programme lit deux choses dans le Grist :
   - la table Accès : adresse (colonne `Email_cle`), rôle et région ;
   - la liste des membres du document.
3. Il calcule les adresses de la table Accès qui ne sont **pas encore membres**.
4. **Simulation** (par défaut, et à chaque lancement manuel tant que la case **Simulation seulement** est cochée) : il les compte dans le compte rendu du passage, sans rien envoyer.
5. **Envoi** (variable `ENVOI_INVITATIONS` = `oui`, et, en lancement manuel, case **Simulation seulement** décochée) :
   - il invite ces personnes **une par une** ;
   - juste avant chaque invitation, il relit les membres, et n'envoie rien si la personne est devenue membre entre-temps ;
   - il écrit ensuite une ligne dans la table **Journal** du Grist, avec les adresses invitées.
6. **Fin.** La machine est détruite.

**Rôle de membre attribué** :
- SGCOP, Éditeur et SGPE éditeur deviennent « Éditeur » ;
- Lecteur et SGPE lecteur deviennent « Lecteur ».

Si une même adresse a plusieurs lignes dans la table Accès, le rôle le plus large l'emporte (Éditeur plutôt que Lecteur).

## Dépôt public : comptes rendus sans données personnelles

**Les comptes rendus sont publics.** Comme le dépôt est public, les comptes rendus des passages (onglet Actions) sont visibles par tous. Ils ne citent donc que des **numéros de ligne** de la table Accès, des régions et des rôles, jamais une adresse ni un nom. Les adresses invitées sont dans le Journal du Grist.

**Activité du dépôt.** GitHub désactive les tâches planifiées d'un dépôt public après 60 jours sans activité. Si la tâche est désactivée, GitHub prévient par e-mail : la réactiver dans l'onglet Actions (« Enable workflow »).

## Garde-fous

Ces garde-fous ont été ajoutés après des e-mails d'invitation reçus en plusieurs exemplaires le 07/12/2026.

**Envois limités**
- **Jamais de relance.** Si une invitation échoue ou ne répond pas, le passage s'arrête et GitHub signale l'échec par e-mail. Le passage suivant relit les membres avant toute nouvelle invitation.
- **Au plus 10 invitations par passage.** Les suivantes partent au passage suivant (variable `MAX_INVITATIONS`).
- **Seuil d'alerte.** Si plus de 30 personnes sont à inviter d'un coup, **rien n'est envoyé** et le passage est marqué en échec (variable `SEUIL_ALERTE`). C'est le signe d'une anomalie : table Accès vidée puis recollée, liste des membres illisible…
- **Un seul passage à la fois** (réglage `concurrency`).

**Ce que le programme ne fait jamais**
- retirer un membre ;
- changer le rôle d'un membre existant ;
- inscrire un propriétaire ;
- écrire dans l'ancien Grist gelé.

**Lignes ignorées.** Les lignes de la table Accès sans adresse, avec une adresse invalide ou de test (`…@exemple.invalid`), avec un domaine hors de `DOMAINES_AUTORISES` (si cette variable est renseignée), ou avec un rôle inconnu sont ignorées et comptées dans le compte rendu.

**Avant configuration.** Tant que le secret `GRIST_API_KEY` n'existe pas, chaque passage se termine sans rien faire et sans erreur.

## Réglages

Les réglages se trouvent dans **Settings → Secrets and variables → Actions**. Il faut être administrateur du dépôt.

| Nom | Type | Obligatoire | Valeur |
|---|---|---|---|
| `GRIST_API_KEY` | **Secret** | Oui | Clé API Grist d'un **propriétaire** du document. Seul un propriétaire peut inscrire des membres |
| `ENVOI_INVITATIONS` | Variable | Pour envoyer | `oui` pour envoyer les invitations lors d'un passage planifié. Absente ou autre valeur : simulation. Un lancement manuel n'envoie que si cette variable vaut `oui` **et** que la case **Simulation seulement** est décochée |
| `MAX_INVITATIONS` | Variable | Non | Nombre d'invitations par passage (10 par défaut) |
| `SEUIL_ALERTE` | Variable | Non | Au-delà de ce nombre de personnes à inviter, rien n'est envoyé (30 par défaut) |
| `DOMAINES_AUTORISES` | Variable | Non | Liste blanche, par exemple `gouv.fr, maregionsud.fr`. Vide : tous les domaines |

**Arrêter la tâche** : onglet Actions → la tâche → menu « ··· » → **Disable workflow**. Pour revenir à la simulation sans l'arrêter, supprimer la variable `ENVOI_INVITATIONS`. Un lancement manuel avec la case **Simulation seulement** cochée reste une simulation.

## Sécurité de la clé

- **Où est la clé.** Elle n'est écrite dans aucun fichier du dépôt, seulement dans le secret GitHub. Il est chiffré, et personne ne peut le relire, même les administrateurs. Il est masqué (`***`) s'il apparaissait dans un compte rendu. Les tâches lancées depuis une copie (« fork ») du dépôt n'y ont pas accès.
- **Ce qu'elle permet.** C'est une clé de propriétaire : elle donne accès à tous les Grist de son titulaire.
  - **Toute personne qui peut modifier ce dépôt peut aussi modifier la tâche et utiliser la clé.** Limiter l'accès en écriture au dépôt aux personnes de confiance.
  - Si la clé fuit, la régénérer dans Grist (menu du profil → Paramètres du profil → API), puis mettre à jour le secret.
- **Au nom de qui partent les invitations.** Elles sont envoyées au nom du titulaire de la clé. Pour qu'elles ne dépendent pas d'une personne (départ, clé régénérée), on peut utiliser la clé d'un compte dédié, propriétaire du document.
