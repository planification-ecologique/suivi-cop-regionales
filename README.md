# suivi-cop-regionales

Outils du Grist « Suivi des COP » (SGPE).

| Dossier | Contenu |
|---|---|
| [`plugin-grist/`](plugin-grist/) | **Plugin Grist** : la page qu'affichent les widgets « Bilan » et « Fiches en Word » du Grist. Publiée par GitHub Pages : https://planification-ecologique.github.io/suivi-cop-regionales/ |
| [`invitations/`](invitations/) | **Invitations** : tâche planifiée qui inscrit comme membres du Grist les personnes ajoutées dans la table Accès. Mode d'emploi : [`invitations/README.md`](invitations/README.md) |
| `.github/workflows/` | Tâches GitHub Actions. GitHub exige qu'elles soient dans ce dossier, à la racine du dépôt |

Ce dépôt est **public**. Il ne doit contenir ni données, ni adresse e-mail, ni clé. La clé API Grist est rangée dans un secret GitHub (Settings → Secrets and variables → Actions), jamais dans un fichier.
