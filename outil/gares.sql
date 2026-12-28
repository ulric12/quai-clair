-- Exemple SQLite : importer d'abord appareils.csv et gares_codes.csv comme deux
-- tables de même nom (sans extension), avec les colonnes d'identifiant en TEXTE.
-- Le code UIC sert à trouver les fiches d'une gare, pas à situer l'appareil en gare.

-- Une ligne par UUID, même quand aucun code n'est connu.
CREATE VIEW controle_equipements AS
WITH codes AS (
    SELECT gare_uuid, COUNT(DISTINCT code_uic) AS nombre_de_codes
    FROM gares_codes GROUP BY gare_uuid
)
SELECT a.uuid, a.genre, a.gare_uuid, COALESCE(c.nombre_de_codes, 0) AS nombre_de_codes
FROM appareils AS a
LEFT JOIN codes AS c ON c.gare_uuid = a.gare_uuid;

-- Vérifier d'abord que chaque équipement n'est présent qu'une seule fois.
SELECT COUNT(*) AS lignes, COUNT(DISTINCT uuid) AS equipements
FROM controle_equipements;

-- Exemple pour deux codes de Paris Montparnasse sur le lot du 28/12/2026.
-- EXISTS évite de compter deux fois le même équipement (on peut aussi chercher
-- sur un seul code). Si un code concerne plusieurs gares, les examiner séparément.
SELECT a.uuid, a.genre, a.gare_uuid
FROM appareils AS a
WHERE EXISTS (
    SELECT 1 FROM gares_codes AS g
    WHERE g.gare_uuid = a.gare_uuid
      AND g.code_uic IN ('87391102','87391011')
)
ORDER BY a.uuid;

-- Ne pas perdre de vue les appareils sans lien pour cette source.
SELECT uuid, genre FROM controle_equipements WHERE nombre_de_codes = 0;
