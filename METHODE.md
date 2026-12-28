# Méthode et preuves / Feuille de contrôle nº 01

**Question.** Les mêmes identifiants d’équipement se retrouvent-ils dans les versions archivées de l’état horaire de SNCF Gares & Connexions et dans les historiques quotidiens de Train Nomade ? Pour suivre un ascenseur d’un fichier à l’autre, on compare son identifiant unique (UUID). À ne pas confondre avec son numéro local (3088), l’identifiant de sa gare ou le code ferroviaire de la gare (UIC).

## 1. Vérifier le cas du 3088

Le 27 décembre 2026 à 12 h 11 UTC, rechercher `b059d023-ffea-4458-b909-289119e0c349` dans le [fichier SNCF A, au format JSON](https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/83655/83655.20261227.121133.161608.json) et dans le [fichier quotidien B de Train Nomade, au format CSV](https://api.trainnomade.fr/donnees/v1/ascenseurs/2026-12-27.csv). Ce sont les entrées `d1` et `d2` de [cas.json](donnees/cas.json). Les liens publics peuvent évoluer. Les versions utilisées sont dans la distribution complète.

Dans A, le libellé contient « ASC.PMR 3088 Voie 2 » et l’état vaut « KO ». Dans B, aucun enregistrement pour cet UUID. B compte 3 047 lignes d’événements pour 2 578 UUID contre 2 583 UUID dans A. Cinq UUID propres à A, aucun propre à B. Le JSON quotidien produit le même ensemble que le CSV. Cette comparaison ponctuelle ne remplace pas l’analyse de la journée entière.

## 2. Sélection et différence des listes

- [Catalogue conservé](donnees/catalogue.json.gz) le 28 décembre 2026 à 12 h 09 UTC, [origine et empreinte](donnees/catalogue.source.json). 35 dates du 22 novembre au 27 décembre inclus. Aucune entrée le 6 décembre : aucune comparaison ce jour-là. Cela n’établit pas à soi seul pourquoi la date manque.
- Journée civile de Paris, UTC+1 durant la période. Extraits SNCF archivés : 85 CSV de la ressource 83654 jusqu’au 14 décembre inclus et 50 JSON de la 83655 à partir du 15. 31 jours avec quatre extraits, trois avec trois, un avec deux. « Horaire » décrit la source et non la fréquence de l’archive. Annexes : [205 entrées datées](docs/preuves/sources.csv), dont 35 annuaires et 35 fichiers quotidiens.
- Pour chaque date d, A(d) est l’union des UUID présents dans les extraits SNCF de ce jour. B(d) est l’ensemble des clés de `debut.equipements` et des UUID désignés par `changements[*][1]` dans le JSON du jour, sorties comprises. Chercher les identifiants présents **dans A seulement** (A sauf B), puis **dans B seulement** (B sauf A). Le décompte des lignes ou la seule différence des totaux ne suffit pas.
- Selon la journée, A(d) contient de 2 550 à 2 583 identifiants. Les cinq de [la liste complète](docs/preuves/anciens_liens.csv) constituent A sauf B chaque jour ; B sauf A est vide. En outre, chaque extrait SNCF contient les cinq. Seuls 23 fichiers quotidiens déclarent 24 relevés. Une apparente concordance des listes ne garantit pas la capture d’un événement entre deux lectures.
- Il s’agit d’une étude rétrospective. Trois journées (15, 24 et 27 décembre) et les cinq appareils étaient connus ; la confrontation a été étendue aux 32 autres contenus quotidiens. Les tailles de fichiers publiées étaient connues. Pas de préenregistrement externe, de test sur une nouvelle période ou d’observation en gare.

## 3. La règle documentée et son contrôle

### La règle de Train Nomade

La [rubrique « Limites » de Train Nomade](https://trainnomade.fr/donnees/ascenseurs-gares/), vérifiée le 28 décembre 2026, explique pourquoi 5 des 2 583 équipements du fichier du 27 décembre à 12 h 11 UTC sont exclus. Train Nomade ne retient un équipement que si sa gare figure dans l’annuaire SNCF avec un code UIC. Si le lien manque toute la journée, l’équipement n’a aucune ligne ce jour-là. Une entrée ou une sortie en cours de journée peut en revanche laisser une transition depuis ou vers `ABSENT`. Une identification ultérieure ne réécrit pas les journées antérieures.

C’est cette source publique qui établit la règle. La comparaison brute, à elle seule, ne permettait pas de l’inférer avec certitude. La documentation ne résout pas la question de la clé de gare à employer aujourd’hui dans le référentiel SNCF.

### Relecture après confirmation · tous les appareils

[perimetre.py](perimetre.py) lit les 348 032 lignes des 135 extraits SNCF du lot. Pour chacun des 35 jours disponibles à Paris :

1. Utiliser le dernier annuaire archivé retenu avant le début de la journée. Il est fixe pour le calcul de ce jour. La date de sa capture est enregistrée dans [perimetre.csv](docs/preuves/perimetre.csv). Ce n’est pas nécessairement la version que Train Nomade a consultée.
2. Pour **chaque extrait**, retenir un UUID d’équipement si sa clé `Id_Gare` (CSV) ou `gareid` (JSON) figure dans cet annuaire avec au moins un UIC. Dans les fichiers examinés, un code est une chaîne de huit chiffres. Un code mal formé fait échouer la relecture. Ne pas multiplier les lignes lorsqu’il existe plusieurs codes pour une gare.
3. Faire l’union des identifiants retenus au moins une fois. En face, prendre **tous** les UUID du journal, sorties comprises. Calculer les deux différences sur les ensembles, pas seulement la différence des tailles.
4. À part, isoler les transitions depuis et vers `ABSENT`. Comparer les UUID concernés à ceux qui sont présents dans une partie seulement des extraits SNCF du jour. Cette comparaison ne reconstitue pas chaque heure ni l’origine d’une transition.

| Unité | Avant filtre | Après filtre | Historique | Écarts après filtre, dans chaque sens |
| --- | ---: | ---: | ---: | ---: |
| Équipements du 27 décembre | 2 583 | 2 578 | 2 578 | 0 |
| Couples équipement-jour sur 35 dates | 90 260 | 90 085 | 90 085 | 0 |

Les cinq UUID écartés chaque jour sont associés à **trois clés non retrouvées** dans les annuaires retenus. Aucun équipement n’a été écarté pour une gare trouvée mais sans code. Cette seconde branche de la règle n’est donc testée que sur des [exemples fictifs](test_perimetre.py). Aucun équipement n’est alternativement retenu et écarté par le filtre dans les extraits d’un même jour. Les cinq appareils ne sont pas codés en dur dans le filtrage : la confrontation avec leurs identifiants intervient après le calcul.

Les [39 mouvements](docs/preuves/mouvements.csv) se répartissent en 36 entrées et 3 sorties sur 9 dates. Chacun concerne un UUID différent. Par exemple, le 3 décembre à 15 h 30 UTC, l’identifiant `4a2e4224-93b5-47a7-ba07-71ca962b2b80` passe de `OK` à `ABSENT`. Cette sortie laisse une ligne dans le journal, à la différence des cinq exclusions. Les listes de variations concordent à l’échelle de la journée. Il ne faut pas attribuer pour autant ces 39 mouvements à des modifications d’annuaire : une entrée ou une sortie de l’export lui-même laisse aussi une trace.

Dans [perimetre.csv](docs/preuves/perimetre.csv), `cles_absentes` et `cles_sans_uic` comptent des **clés de gare**, `ecartes` des **équipements** qui ne sont retenus à aucun relevé de la journée et `uuid_mixtes` des équipements alternativement retenus et écartés. Les champs `attendus_non_publies` et `publies_non_attendus` donnent les deux différences **après** filtrage. `ecarts_mouvements` compte les UUID appartenant à une seule des deux listes de variations.

### Test exploratoire initial · clés de gare stables seulement

Avant la clarification, nous avons testé une règle plus simple : signaler une clé de gare non trouvée dans le dernier annuaire 81691 archivé **avant** le début du jour. On se restreint aux UUID présents dans tous les extraits SNCF du jour avec une clé explicite, constante et distincte de `HORS_GARE`. L’âge de l’archive de l’annuaire atteint 148,71 h. Les neuf journées avec variation retirent 39 couples appareil-jour de cette règle seulement, jamais du calcul A sauf B.

| Règle sur 90 221 couples comparables | Absents signalés | Absents non signalés | Présents signalés | Présents non signalés |
| --- | ---: | ---: | ---: | ---: |
| Clé de gare absente de l’annuaire | 175 | 0 | 0 | 90 046 |
| Liste figée des cinq identifiants | 175 | 0 | 0 | 90 046 |
| Aucune alerte | 0 | 175 | 0 | 90 046 |

Sur 2 586 appareils distincts comparables, seuls **cinq** fournissent les 175 couples avec absence. Les alertes ne sont pas indépendantes. Les deux premières règles sont ici indiscernables. Ce test ne validait pas une prédiction sur un sixième cas. La relecture ci-dessus, effectuée après la clarification publique, traite en plus les 39 couples écartés ici. Les deux côtés s’appuient sur les données SNCF.

## 4. Anciens rattachements

Lire les [31 XML datés](docs/preuves/archives.csv), du 24 mars au 11 octobre 2026 par date de production. Il s’agit des versions sélectionnées, pas d’un relevé journalier. Le premier document a été archivé le 3 avril. Pour chacun des cinq UUID, lire l’attribut `id` de `LiftEquipment` et remonter au `StopPlace` parent. Les anciens formats de référence peuvent ne contenir que l’UUID. Ne pas rapprocher par nom, UIC ou distance. [155 vérifications](docs/preuves/plans.csv).

Le 3088 a 30 fiches, le 3089 en a 20, les deux appareils de Cagnes-sur-Mer en ont 11 chacun et celui de Nice Pont Michel une seule, avec le statut XML `other`. Le 3089 manque dans une version de juillet puis revient. Il ne faut ni déduire une date physique de retrait, ni restaurer automatiquement le dernier rattachement connu.

## 5. Deux cas choisis, pas des taux d’incident

- [15 juin](docs/preuves/changements_juin.csv) : 2 648 UUID identiques à 00 h 12 et 06 h 12 UTC. Parmi les 16 valeurs de gare modifiées, 14 passent de `HORS_GARE` à un UUID. Les deux autres changent d’UUID de gare ; il s’agit des deux ascenseurs de Cagnes.
- [7 août](docs/preuves/ecarts_aout.csv) : exemple choisi après repérage d’un fichier de taille inhabituelle. Même liste de 2 645 équipements à 06 h 14 et 18 h 15 UTC. À 12 h 14, 1 508 lignes pour 1 503 UUID, 1 142 manquants et cinq états contradictoires. Ces cinq identifiants diffèrent de ceux de décembre. Le comparateur refuse cet instantané. Le contrôle rétrospectif compte les clés **sans choisir un état**.

## Codes

Le flux d’états SIRI-FM et l’inventaire NeTEx collectés le 28 décembre sont datés respectivement du 24 et du 27. Sur ces fichiers, cinq UUID de SIRI-FM n’ont pas de fiche NeTEx, exactement les cinq de la série. Ce n’est pas une observation simultanée. Associer chaque équipement à sa gare puis à chacun des codes UIC de celle-ci produirait **2 962 paires pour 2 578 des 2 583 UUID** : 245 équipements répétés, 384 lignes supplémentaires, cinq perdus. C’est une simulation locale, non une description du fonctionnement d’un tiers. [SQL à une ligne par équipement](outil/gares.sql).

## Relire le dossier

Les CSV utilisent le point-virgule et UTF-8. Les `sha256` portent sur les **octets décompressés** : un fichier de la série, du manifeste des exemples ou des 31 archives se trouve sous `donnees/<sha256>.gz`. Plusieurs entrées datées peuvent désigner les mêmes octets. Les instantanés complémentaires sont sous `donnees/atelier/`, avec [métadonnées SNCF](donnees/atelier/sources.json) et [provenance OSM](donnees/atelier/source.json).

- `python -B preuve.py` : relecture SQLite de la série, contrôle des ensembles, des effectifs et des clés de gare sur le manifeste commun. Les valeurs sont comparées aux tables préparées par le premier calcul. Il ne s’agit pas d’une deuxième source, ni d’un audit indépendant de la sélection.
- `python -B verifier.py` : même lecture, plus le contrôle du périmètre et des mouvements, le catalogue, les quatre valeurs du 3088 le 27, les deux cas de juin et août, la simulation UIC et les historiques XML. Le résultat attendu est le succès du **contrôle de l’étude**, pas l’absence d’écarts dans les fichiers.
- `python -B perimetre.py` : vérification ciblée de la règle et des deux tableaux. Ajouter `--ecrire` pour les régénérer.
- [Guide des outils](outil/LISEZMOI.md) : les commandes de comparaison peuvent au contraire retourner un code non nul à cause des écarts. Pour les essais navigateur, créer deux pages temporaires avec `python -B test_integrite.py --page test-compare.html` et `python -B test_atelier.py --page test-atelier.html`, puis les ouvrir dans un navigateur récent.

Les CSV d’enrichissement de l’atelier (comparaison de septembre, chemins incidents, cas de positions et d’états) sont des **résultats annexes figés**. Les archives intermédiaires de tous ces travaux exploratoires ne font pas partie de cette distribution. Ces données ne déterminent pas le résultat principal. Aucun contrôle ne constitue une consigne de trajet.

## Antériorités et portée

Les [tests de tables](https://github.com/dbt-labs/dbt-utils#equality), les [validateurs NeTEx et SIRI](https://data4pt-project.eu/validation-tools-for-netex-and-siri-datasets/) et les [conventions de cartographie des équipements](https://wiki.openstreetmap.org/wiki/France/Transilien#Correspondance_des_%C3%A9quipements) existent. L’apport proposé est le dossier daté, les cas où un contrôle sommaire réussit à tort, et des lecteurs adaptés aux formats observés. L’utilité pour une équipe en production n’a pas été mesurée.

Voir les [attributions et licences](NOTICE.md).
