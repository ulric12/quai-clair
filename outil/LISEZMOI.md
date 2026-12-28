# QuaiClair · outils de contrôle de données ferroviaires

**Deux fichiers à ouvrir directement**, même hors ligne, sans compte ni installation. Double-cliquer sur le fichier **après extraction du ZIP**, pas sur l'aperçu du gestionnaire d'archives. Un navigateur récent avec JavaScript est nécessaire. Seuls les liens vers les sources ouvrent des pages externes.

- [**comparer.html**](../docs/comparer.html) — Est-ce que des équipements ont disparu entre deux fichiers ? Commencer par l’exemple du 27 décembre 2026 ; déposer ensuite deux fichiers complets. La liste de A est la référence. Vérification des identifiants, pas des états. Le téléchargement CSV suit le filtre ; le bilan JSON contient tous les écarts. L'impression ne porte que sur la vue affichée.
- [**atelier.html**](../docs/atelier.html) — Quelle fiche faut-il vérifier ? Essayer `5204`, `Uzerche` ou `3088`. Le lot est daté et non actualisé. On peut préparer une question et annoter la fiche. **Exporter le suivi en JSON avant de fermer l'onglet**, puis rouvrir ce suivi dans le même lot. La liste CSV sert à lire les notes, pas à les réimporter. Rien n'est envoyé automatiquement.

Ne pas publier une localisation sur la seule foi d'un numéro ou de la proximité. L'outil ne fournit **ni trajet accessible ni état en direct**. Dans le journal de Train Nomade, une ligne qui passe à `ABSENT` signale une sortie de la liste. Ne pas la confondre avec une absence totale de ligne. `INCONNU` et `KO` désignent respectivement un état inconnu et un appareil signalé hors service. Les mots « absent », « différent » et « identique » concernent exclusivement les fichiers fournis.

## 1. Essai en une minute, avec des données fictives

**Pour des cas réels sans aucune préparation**, ouvrir [le comparateur](../docs/comparer.html) puis « Essayer avec de vrais fichiers ». Quatre comparaisons sont proposées à partir de sept archives publiques intégrées. Ils ne consultent pas les sites web. Le résultat initial du 27 décembre est déjà calculé ; son bouton refait le calcul. Un navigateur avec décompression Gzip est requis pour ces essais.

Dans le comparateur, sélectionner [avant.csv](exemple/avant.csv) en A et [remplacement.csv](exemple/remplacement.csv) en B. Chacun a trois lignes de données. Le tableau indique **un absent et un nouvel identifiant**, invisibles si l'on compare seulement les nombres de lignes. Les libellés fictifs et les UUID n'ont aucun rapport avec une gare réelle.

Pour une reproduction sur des données publiées, choisir l'[export SNCF du 27 décembre à 12 h 11 UTC](https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/83655/83655.20261227.121133.161608.json) en A et le [CSV de Train Nomade du même jour](https://api.trainnomade.fr/donnees/v1/ascenseurs/2026-12-27.csv) en B. Le résultat attendu pour les versions datées est de **2 583 UUID contre 2 578, cinq absents, zéro nouveau**. [Vérifications et limites](../METHODE.md).

### Interpréter le cas du 27 décembre

La comparaison brute de deux fichiers ne lit aucun annuaire. Les cinq lignes restent visibles, même lorsque leur exclusion est justifiée. L’explication affichée est propre à l’exemple intégré ; elle ne s’applique jamais automatiquement à vos fichiers. Pour vérifier séparément la règle publiée, lancer « python -B perimetre.py » à la racine du dépôt. [Distinguer exclusion, sortie et état inconnu](../METHODE.md).

### Formats

- CSV UTF-8 (virgule, tabulation ou point-virgule) avec en-tête ou JSON UTF-8 contenant un tableau d'objets aux mêmes colonnes. Export complet, pas une page de résultats. Noms de clé acceptés, sans distinction de casse : `id_equipement`, `equipement_id`, `uuid`, `id`, `FacilityRef`, `reference_siri`. En présence de plusieurs clés, choisir la colonne explicitement. Les UUID doivent comporter les tirets ; les références SNCF-GC complètes sont aussi reconnues. Le numéro affiché sur un ascenseur ne suffit pas.
- Les champs facultatifs de type (`genre` ou `type`) et de gare (`id_gare`, `gareid`, `gare_uuid`) permettent un second contrôle sur les UUID communs si les deux sources les fournissent. Les codes UIC ne sont pas assimilés aux UUID de gare. Types : `ascenseur`, `escalier_mecanique`, `trottoir_roulant` ou leur équivalent XML. Une catégorie `autre` ou vide n'est pas considérée comparable.
- Un historique regroupe les lignes répétées par identifiant, **même les sorties**. Le CSV et le JSON des historiques quotidiens Train Nomade au format constaté sont reconnus. Autrement, cocher l'option « historique » uniquement s'il s'agit bien d'événements. Un instantané avec doublons ou un historique contenant des types ou UUID de gare contradictoires pour un même identifiant est refusé.
- XML SIRI-FM et NeTEx SNCF Gares & Connexions aux formats **de décembre 2026**, non les anciennes variantes ou les profils d'autres pays. Les fichiers XML doivent comporter des ascenseurs. Ce sont des contrôles ciblés, pas des validateurs complets de la norme. Le lecteur Python est à privilégier pour des traitements réguliers ; il vérifie aussi le contenu descriptif et les coordonnées de l'inventaire.
- Fichiers bruts ou gzip (y compris `.gz` dans les navigateurs récents). Maximum 36 Mio par fichier décompressé et 200 000 lignes pour les tableaux ; utiliser de petits fichiers de provenance connue. Aucun tableur n'est requis. S'il faut en ouvrir un, importer les colonnes d'identifiants comme du texte.

### Archives horaires : deux pièges supplémentaires

Pour les schémas horaires SNCF à colonnes d’origine (CSV ou JSON, position facultative), la mention littérale `HORS_GARE` est distinguée d’un identifiant de gare. Un passage entre cette mention et un UUID crée un écart `rattachement_modifie`, distinct de `gare_differente` entre deux UUID. Dans le CSV des écarts, la clé du côté `HORS_GARE` est laissée vide. Une colonne manquante ou vide n'est pas assimilée à cette mention.

Ces schémas sont traités comme des **instantanés**, pas comme des historiques. Les répétitions font échouer la lecture même si l’option historique a été cochée ; le diagnostic compte notamment les UUID qui ont à la fois la valeur OK et la valeur KO dans un même fichier. Les états ne sont pas comparés entre les fichiers et aucune valeur n’est sélectionnée pour un appareil en conflit.

Les essais suivants utilisent les originaux intégrés à la distribution complète. Pour retrouver le fichier associé à chaque identifiant court, voir [le manifeste des exemples](../donnees/cas.json).

```powershell
python -B outil/integrite.py donnees/c007147578e12f484f1da37f9b4c96edd3d9497f7be0caf22258f828becd26a8.gz donnees/292e2844959a77b61e64768834637628026eae934ab6bec5723a70901760cdb4.gz
python -B outil/integrite.py donnees/db4a5156d66704625d939f585491a8fec8893781d6c5f695423bf2b6e14c03f5.gz donnees/3d4e280466d463145330c93bd9f426d9306dbfaaef594c7e1528de5c0b11b20e.gz
python -B outil/integrite.py donnees/db4a5156d66704625d939f585491a8fec8893781d6c5f695423bf2b6e14c03f5.gz donnees/1779f39b87369cd43d5b938cb6a3286014731043a577bf2be04d270c1b159611.gz
```

Codes attendus : 1 (deux changements d’UUID de gare et quatorze changements de mention), 2 (instantané en conflit), 0 (même périmètre et mêmes rattachements, aucune déduction sur les états).

## 2. Contrôle de reprise en ligne de commande

**Python 3.11+**, bibliothèque standard uniquement. Depuis la racine du dossier QuaiClair, utiliser `python` (ou `py -3` sous Windows). Toujours choisir un **nouveau dossier** de sortie. Ces commandes n'utilisent pas le réseau.

```powershell
python -B outil/integrite.py outil/exemple/avant.csv outil/exemple/remplacement.csv --sortie essai-1
python -B outil/integrite.py outil/exemple/avant.csv outil/exemple/apres.csv --sortie essai-2
python -B outil/integrite.py outil/exemple/avant.csv outil/exemple/apres.csv --rejets outil/exemple/rejets.csv --sortie essai-3
```

- **Sortie 1** pour les deux premières commandes : un écart demande une vérification. La première contient une entrée et une sortie. La deuxième, une sortie seule. **Sortie 0** pour la troisième : l'exclusion est documentée et l'identifiant ne figure pas parmi les publiés. Le motif reste à valider humainement. Une erreur de lecture, un dossier existant ou une comparaison impossible donne **2**. Sous PowerShell, voir `$LASTEXITCODE`.
- Par défaut, le bilan JSON est affiché. Avec `--sortie`, récupérer `bilan.json` et `ecarts.csv`. Les motifs s'additionnent, mais un équipement n'est compté qu'une fois. L'empreinte SHA-256 est calculée sur le contenu décompressé. Options pour les tableaux : `--cle-a`, `--cle-b`, `--historique-a`, `--historique-b`.
- Pour un export filtré, préparer **séparément** un CSV UTF-8 avec l'en-tête exact `uuid;motif` et une ligne par décision d'exclusion. Avec `--rejets`, le test exige que B et les rejets soient disjoints et que leur réunion soit A, sans changement de type ou de gare connu. L'outil conserve les écarts bruts et ajoute `suivi.csv`. Ce test ne vérifie pas le bien-fondé des motifs. Ne pas fabriquer les rejets à partir des écarts pour forcer un succès. L'exemple de rejets est fictif ; aucune décision n'est attribuée à un éditeur.

## 3. Contrôler les deux fichiers SNCF

L'instantané fourni permet de refaire le contrôle **à l'heure de sa réception** :

```powershell
python -B outil/quai.py --siri donnees/atelier/siri.gz --netex donnees/atelier/netex.gz --recu 2026-12-28T10:32:14.972375Z --sortie controle-1 --strict
python -B outil/integrite.py donnees/atelier/siri.gz donnees/atelier/netex.gz --sortie controle-2
```

Les deux commandes doivent retourner **1** avec ce lot. La première relève entre autres une publication ancienne ; la seconde, cinq identifiants présents dans le flux d'états mais absents de l'inventaire. `quai.py` accepte aussi un document isolé et produit `bilan.json`, `LIRE.txt` et `a_examiner.csv`. Sans `--strict`, un bilan réussi donne 0 même en présence d'écarts. Avec `--strict`, un état INCONNU seul est signalé sans déclencher le code 1. Aucun code n'atteste une disponibilité réelle.

**Lecture en ligne facultative** : `python -B outil/quai.py --en-ligne --sortie lecture-1 --strict`. Lit une fois le NeTEx puis le SIRI officiels et enregistre aussi `netex.xml.gz` et `siri.xml.gz`. Aucun envoi de fichiers locaux ni programmation de collectes.

- Pour une relecture locale, spécifier `--recu` avec fuseau ; par défaut le contrôle se fait à l'heure d'exécution. Une date future est une anomalie, jamais une date fraîche. L'âge est celui de la publication, pas de l'observation de l'équipement. Le seuil de dix minutes est un choix expérimental.
- Pour deux SIRI : ajouter `--precedent ancien.xml --recu-avant 2026-12-28T04:32:00Z`, en remplaçant l'heure par celle effectivement consignée. Comparaison des contenus seulement si les deux dates sont récentes à réception, strictement croissantes et les réceptions espacées de 5 h 30 à 6 h 30. L'égalité des états à deux instants ne prouve pas l'absence de changement intermédiaire ou une interruption de service.

## 4. Une ligne par équipement, même si sa gare a plusieurs codes

Voir le [test des codes UIC](../METHODE.md#codes) et la [requête SQLite](gares.sql). Les sources attendues sont l’annuaire SNCF « Gares de voyageurs » (CSV ou JSON, champ de codes séparés par des points-virgules) et un SIRI avec son NeTEx, ou l'ancien export horaire SNCF muni de ses UUID de gare.

```powershell
python -B outil/raccord.py --annuaire donnees/atelier/liste.gz --siri donnees/atelier/siri.gz --netex donnees/atelier/netex.gz --sortie codes-1 --strict
```

Résultat attendu : code 1, **2 583 appareils distincts conservés**, dont cinq sans correspondance. Les 2 805 associations gare–code sont dans une seconde table ; aucune attribution arbitraire à une partie de gare. Sans `--strict`, les cas à relire n’entraînent pas d’échec. Erreur de traitement : code 2.

## 5. Cartographie et nouvel atelier

Ajouter `--annuaire donnees/atelier/liste.gz` à la commande `atelier.py` ci-dessous pour activer la recherche par code UIC de huit chiffres. Utiliser un annuaire de la bonne période si les données changent.

```powershell
python -B outil/liaisons.py --netex donnees/atelier/netex.gz --osm donnees/atelier/ascenseurs.json.gz --sortie liens-1
python -B outil/atelier.py --netex donnees/atelier/netex.gz --siri donnees/atelier/siri.gz --recu 2026-12-28T10:32:14.972375Z --osm donnees/atelier/ascenseurs.json.gz --sortie ma-revue.html
```

Le premier programme produit deux CSV distincts et une synthèse : **497 candidats et 26 abstentions**, aucun import automatique. Le second fabrique un HTML local avec les données fournies ; le fichier OSM est facultatif. Les compléments de septembre et les exemples historiques du lot de démonstration **ne sont pas ajoutés** à de nouveaux lots.

L'étude est limitée aux gares de l'emprise 48,20–49,20° N et 1,50–3,20° E ; filtre de nom `ASC.PMR` et numéro de quatre chiffres. Accepter le JSON Overpass complet et daté des ascenseurs (ou l'extrait compact accompagné de `source.json`). Requête de référence pour une extraction autorisée :

```text
[out:json][timeout:60];
nwr["highway"="elevator"](48.20,1.50,49.20,3.20);
out center;
```

L'unicité d'un numéro dans un extrait tronqué ne vaut rien. Vérifier l'étendue et la date réelle des données. Si l'horodatage de la base manque, utiliser `--date-osm` uniquement si la date est connue. Pas d'attribution automatique si le numéro se répète, si la gare est éloignée, si les points ne concordent pas, si l'opérateur ou l'accès sont incompatibles ou si un autre appareil est presque confondu. Même un candidat à distance nulle reste à vérifier.

**Données des exemples** : SNCF Gares & Connexions ; Ascenseurs des gares : [Train Nomade](https://trainnomade.fr/donnees/ascenseurs-gares/), d'après l'état de fonctionnement des équipements publié par la SNCF ; [© les contributeurs d’OpenStreetMap](https://www.openstreetmap.org/copyright). [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Les notes ajoutées localement sont de votre responsabilité.
