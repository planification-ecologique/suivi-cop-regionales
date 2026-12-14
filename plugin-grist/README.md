# Plugin Grist : chargeur des widgets « Suivi des COP »

`index.html` est la page affichée par les widgets personnalisés du Grist « Suivi des COP » :
- les pastilles 📈 Bilan des pages régions et de la page nationale ;
- les pastilles 📄 Fiches en Word.

**Ce qu'elle fait.** Elle ne contient ni données ni contenu du site. Elle lit, dans le document Grist qui l'affiche, une table `Site_bilan…` : le site, compressé en gzip puis encodé en base64, en morceaux triés par `Ordre`. Elle l'affiche ensuite dans un cadre. Sans accès au document Grist, elle n'affiche rien.

**Paramètres de l'adresse** :
- `?region=<Région>` : présélectionne la région et limite le menu à cette région et au National ;
- `?site=<table>` : table qui contient le site (`Site_bilan…`, par défaut `Site_bilan`).

## Publication (GitHub Pages)

**Adresse publique** : https://planification-ecologique.github.io/suivi-cop-regionales/. Tous les widgets du Grist utilisent cette adresse.

**Ce qui est publié.** GitHub Pages publie la branche **`gh-pages`**, où la page est à la racine (`index.html`). La branche `main` en garde la source, dans ce dossier.

**Ne jamais déplacer ni renommer `index.html` dans `gh-pages`.** L'adresse changerait et tous les widgets du Grist seraient cassés.

**Publier une modification** (rare : la page est volontairement minimale) :
1. Modifier `plugin-grist/index.html` sur `main`, et garder la compatibilité des paramètres `region` et `site`.
2. Le recopier à la racine de `gh-pages` :
   ```bash
   git checkout gh-pages
   git show main:plugin-grist/index.html > index.html
   git commit -am "Plugin Grist : <modification>" && git push origin gh-pages
   git checkout main
   ```
3. Vérifier l'adresse publique (1 à 10 minutes), puis ouvrir une pastille Bilan dans le Grist.
