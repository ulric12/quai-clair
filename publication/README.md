# Composer la feuille de contrôle

Le rapport de six pages est déjà fourni dans [docs/quai-clair-01.pdf](../docs/quai-clair-01.pdf). Les deux dépendances ci-dessous ne sont pas nécessaires pour relire les preuves ni utiliser les outils.

Pour reconstruire le document dans un environnement Python séparé, depuis la racine du dépôt :

```sh
python -m pip install reportlab==4.4.9 pypdf==6.21.4
python -B publication/rapport.py
```

Le script remplace le PDF dans le dossier docs. Vérifier les résultats avec le vérificateur de l’étude avant de recomposer le rapport : tableaux, prose et commentaires contiennent des résultats propres à ce corpus figé. La couverture reprend une version PNG du [dessin original](../docs/3088.svg) en 1 920 × 1 596 pixels. Toutes les polices nécessaires sont fournies. Une variation du moteur de rendu peut modifier les césures ou les octets du PDF.

[Crédits et conditions](../NOTICE.md) · [Méthode](../METHODE.md)
