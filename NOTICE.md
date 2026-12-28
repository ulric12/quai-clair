# QuaiClair · crédits et conditions par composant

Ce dossier réunit du code, une étude et des bases de données. La licence du code ne couvre pas l’ensemble de la distribution. Les noms des sources n’impliquent aucune approbation.

| Composant | Attribution et conditions |
| --- | --- |
| Code original, gabarits, tests, scripts et styles | © 2026 Les contributeurs de QuaiClair · [MIT](LICENSE). Dans les deux outils HTML autonomes, cette licence s’applique au code, pas aux extraits embarqués. |
| Rédaction originale (étude, notices, article), dessin de principe et signe graphique | QuaiClair, 2026 · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Indiquer la source, la licence et les modifications. |
| Entrées du corpus, extraits inclus dans les outils et tables dérivées | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Conserver les crédits ci-dessous et les notices des producteurs. La distribution complète inclut les données de l’étude et leurs versions modifiées sous cette licence. |
| Barlow et Barlow Condensed | Copyright 2017 The Barlow Project Authors. [SIL Open Font License 1.1](docs/polices/barlow-OFL.txt) · [Barlow Condensed](docs/polices/barlowcondensed-OFL.txt). Fichiers issus de [Google Fonts](https://github.com/google/fonts/tree/main/ofl/barlow) et [Google Fonts, variante condensée](https://github.com/google/fonts/tree/main/ofl/barlowcondensed). |

## Origine et transformations

- **SNCF Gares & Connexions, SNCF Open Data** ([licence du producteur](https://data.sncf.com/pages/licence)) : [état de fonctionnement des équipements d’élévatique en gare](https://ressources.data.sncf.com/explore/dataset/etat-fonctionnement-elevatique-gare/), [accessibilité des gares](https://ressources.data.sncf.com/explore/dataset/accessibilite_gares/), [gares de voyageurs](https://ressources.data.sncf.com/explore/dataset/gares-de-voyageurs/). Versions conservées notamment grâce au [Point d’accès national](https://transport.data.gouv.fr/datasets/1358/resources_history_csv). Identifiants, lieux et métadonnées extraits, rapprochés et agrégés par QuaiClair.
- **Ascenseurs des gares : [Train Nomade](https://trainnomade.fr/donnees/ascenseurs-gares/), d’après l’état de fonctionnement des équipements publié par la SNCF.** Fichiers quotidiens, [index](https://api.trainnomade.fr/donnees/v1/ascenseurs/index.json) et exemple CSV. Comptage des UUID, sans reconstitution de l’état courant.
- **[© les contributeurs d’OpenStreetMap](https://www.openstreetmap.org/copyright)**, ODbL 1.0. Extrait régional via Overpass, réduit aux éléments et attributs de la revue. Requête, emprise et date de base dans [source.json](donnees/atelier/source.json). Des indicateurs de voisinage et de comparaison historique sont fournis séparément. Pas de modification des bases amont.
- Les quatre mini-tableaux de `outil/exemple/` sont fictifs. Le dessin ne représente ni l’apparence ni la position réelle d’un équipement.

Les comparaisons, sélections et interprétations sont celles de QuaiClair. Les liens externes peuvent changer ; la [méthode](METHODE.md) indique ce qui se vérifie hors ligne.
