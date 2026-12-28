# QuaiClair — Où est passé le 3088 ?

[**Lire l’enquête**](https://ulric12.github.io/quai-clair/) · [Refaire le calcul](https://ulric12.github.io/quai-clair/comparer.html#dec) · [Étude en six pages](docs/quai-clair-01.pdf) · [English](README.en.md)

<img src="docs/3088.svg" alt="Dessin en coupe de l’ascenseur 3088. Illustration de principe." width="440">

Le dimanche 27 décembre 2026, l’ascenseur 3088 est signalé « KO » dans chacun des quatre extraits SNCF consultés. Chez Train Nomade, il n’a pas de ligne. Pas même une ligne marquée `ABSENT`.

**C’est sa gare qui manque à l’appel.** Pour publier une ligne, [Train Nomade exige une gare identifiée avec un code UIC](https://trainnomade.fr/donnees/ascenseurs-gares/). La clé de gare du 3088 ne figure pas dans l’annuaire archivé pour cette journée. La rubrique « Limites » du producteur documente désormais cette règle et le cas du 27 décembre.

### 35 jours, cinq ascenseurs, trois clés de gare

Du 22 novembre au 27 décembre, les cinq mêmes UUID figurent dans chacun des 135 extraits SNCF et dans aucun des 35 historiques disponibles. Chaque jour, la règle de gare, appliquée à nos archives, reproduit **exactement la liste** publiée par Train Nomade. Ces cinq ascenseurs renvoient à trois clés de gare introuvables. On ne sait pas pour autant quelle clé la SNCF recommande d’utiliser aujourd’hui.

| Comparaison | Avant filtrage | Retenus par la règle | Publiés | Écarts après filtre |
| --- | ---: | ---: | ---: | ---: |
| 27 décembre · équipements distincts | 2 583 | 2 578 | 2 578 | 0 |
| 35 jours · couples équipement-jour | 90 260 | 90 085 | 90 085 | 0 |

On compte chaque équipement une fois par jour. Les 175 exclusions sont cinq appareils répétés, pas 175 incidents. Le 6 décembre n’est pas observé. Les heures d’archivage diffèrent de celles du service. L’accord porte sur les identifiants, pas sur l’état physique des appareils ni sur une information affichée aux voyageurs.

[Les cinq UUID](docs/preuves/anciens_liens.csv) · [Contrôle par jour](docs/preuves/perimetre.csv) · [Entrées et sorties](docs/preuves/mouvements.csv) · [Méthode et limites](METHODE.md)

## Essayer sans installer de logiciel

Le [comparateur](https://ulric12.github.io/quai-clair/comparer.html) et l’[atelier de vérification](https://ulric12.github.io/quai-clair/atelier.html#fiche-b059d023-ffea-4458-b909-289119e0c349) traitent les fichiers dans l’onglet, sans les envoyer. Pour les utiliser **hors ligne**, [télécharger l’édition de lecture](https://github.com/ulric12/quai-clair/releases/download/v1.0.0/QuaiClair-lecture.zip), décompresser le dossier puis ouvrir `index.html`. Les liens vers les sources demandent Internet.

- [27 décembre](https://ulric12.github.io/quai-clair/comparer.html#dec) : le comparateur montre les cinq différences brutes. Le rapprochement avec l’annuaire est un calcul séparé.
- [15 juin](https://ulric12.github.io/quai-clair/comparer.html#juin) : les mêmes 2 648 équipements de part et d’autre, mais 16 valeurs de gare changent.
- [7 août](https://ulric12.github.io/quai-clair/comparer.html#midi) : le refus est attendu. Cinq *autres* UUID portent simultanément deux états opposés dans un même fichier.
- Dans l’atelier, chercher **3088** et ouvrir la fiche historique. L’ancienne gare n’est jamais recopiée dans un champ actuel. Pour conserver ses notes, exporter le suivi avant de fermer l’onglet.

Pour d’autres fichiers, consulter le [guide des formats et commandes](outil/LISEZMOI.md). Les outils ciblent les formats observés en 2026 et ne remplacent ni un validateur de normes ni un service d’information voyageurs.

## Reproduire sur les archives fournies

Depuis la racine du dépôt ou de la [distribution complète](https://github.com/ulric12/quai-clair/releases/download/v1.0.0/QuaiClair-1.0.0.zip), avec Python 3.11+ et SQLite, sans paquet supplémentaire ni réseau :

```sh
python -B verifier.py
python -B -m unittest
python -B reconstruire.py
```

- `verifier.py` contrôle les empreintes des données, recalcule les listes dans les deux sens, rejoue le filtre UIC, relit les 31 inventaires XML et vérifie les contre-exemples. Pour le filtre seul : `python -B perimetre.py`.
- `reconstruire.py` vérifie les deux outils HTML ; `--ecrire` les remplace. `article.py` régénère les pages française et anglaise de l’enquête. [Source du PDF](publication/README.md) (facultative).
- [Journal brut](docs/preuves/jours.csv) · [Écarts par équipement](docs/preuves/cas.csv) · [Manifeste](docs/preuves/sources.csv) · [Relecture SQLite](docs/preuves/controle_sql.csv) · [Inventaires historiques](docs/preuves/archives.csv).

## Signaler un contre-exemple

Indiquer la date, le format, la règle attendue et, si possible, les identifiants et une source publique dans une [discussion de suivi](https://github.com/ulric12/quai-clair/issues). Ne pas déposer de fichiers confidentiels ni de données personnelles.

**Étude indépendante.** Sources : [SNCF Gares & Connexions](https://ressources.data.sncf.com/explore/dataset/accessibilite_gares/), [Point d’accès national](https://transport.data.gouv.fr/datasets/1358/resources_history_csv) ; Ascenseurs des gares : [Train Nomade](https://trainnomade.fr/donnees/ascenseurs-gares/), d’après l’état de fonctionnement des équipements publié par la SNCF ; [© les contributeurs d’OpenStreetMap](https://www.openstreetmap.org/copyright).

[Crédits et conditions par composant](NOTICE.md) · Code MIT · Texte et dessin CC BY 4.0 · Données ODbL 1.0 · Polices SIL OFL 1.1 · [Citer le logiciel](CITATION.cff).
