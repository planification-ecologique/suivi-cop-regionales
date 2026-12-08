# suivi-cop-regionales

## Chargeur du widget « Suivi des COP » (`index.html`)

Page affichée par les widgets personnalisés « Bilan » des Grist « Suivi des COP » (pastilles 📈 Bilan des pages régions
et du national). Elle ne contient ni données ni contenu du site : elle lit, dans le document Grist qui l'affiche, une table
`Site_bilan…` (site compressé en gzip + base64, en morceaux triés par `Ordre`) et l'affiche dans un cadre.
Sans accès au document Grist, elle n'affiche rien.

Paramètres de l'adresse :
- `?region=<Région>` : présélectionne la région et limite le menu à cette région et au National ;
- `?site=<table>` : table qui contient le site (`Site_bilan…`, par défaut `Site_bilan`).

Doit être publiée par GitHub Pages, en accès public : les personnes qui ouvrent le Grist chargent cette page.
