"""Seconde lecture des fichiers de la série : SQLite, sans importer les modules de QuaiClair.

Le choix des fichiers reste commun aux deux calculs. Ce n'est pas une seconde source de données.
"""
from collections import defaultdict
from contextlib import closing
import csv
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sqlite3

T=Path(__file__).resolve().parent
R=T/"docs"/"preuves"


def csv_lire(b):
    return list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""),delimiter=";",strict=True))


def fichiers():
    liens=defaultdict(list)
    for x in csv_lire((R/"sources.csv").read_bytes()):
        liens[x["date"]].append(x)
    return liens


def lecture(x):
    empreinte=x["sha256"]
    if not re.fullmatch("[a-f0-9]{64}",empreinte):
        raise ValueError("Empreinte invalide")
    f=T/"donnees"/(empreinte+".gz")
    with gzip.open(f,"rb") as src:
        b=src.read(4*1024**2+1)
    if len(b)>4*1024**2 or sha256(b).hexdigest()!=empreinte:
        raise ValueError("Vérifier la source "+str(f))
    return b


def calcul(db,n):
    db.execute("""CREATE TEMP VIEW par_id AS
      SELECT id,min(gare) gare,COUNT(*) n,COUNT(DISTINCT gare) g FROM h GROUP BY id""")
    db.execute("CREATE TEMP TABLE stables AS SELECT id,gare FROM par_id WHERE n=? AND g=1 AND gare NOT IN ('','HORS_GARE')",(n,))
    def ids(sql):
        return [r[0] for r in db.execute(sql+" ORDER BY 1")]
    return dict(officiels=ids("SELECT id FROM par_id"),communs=ids(f"SELECT id FROM par_id WHERE n={int(n)}"),
                absents=ids("SELECT id FROM par_id EXCEPT SELECT id FROM tiers"),
                en_plus=ids("SELECT id FROM tiers EXCEPT SELECT id FROM par_id"),
                stables=ids("SELECT id FROM stables"),
                alertes=ids("SELECT id FROM stables WHERE gare NOT IN (SELECT gare FROM gares)"),
                quotidien=ids("SELECT id FROM tiers"),
                intersection=ids("SELECT id FROM tiers INTERSECT SELECT id FROM par_id"))


def verifier(fichiers_j):
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""CREATE TABLE h(v INTEGER, id TEXT NOT NULL, gare TEXT NOT NULL, PRIMARY KEY(v,id));
                            CREATE TABLE tiers(id TEXT PRIMARY KEY NOT NULL);
                            CREATE TABLE gares(gare TEXT PRIMARY KEY NOT NULL);""")
        n=ng=nt=0
        for x in fichiers_j:
            b=lecture(x)
            typ=x["jeu"]
            if typ=="annuaire":
                db.executemany("INSERT INTO gares VALUES(?)",((r["Id_Gare"],) for r in csv_lire(b)))
                ng+=1
            elif typ=="quotidien":
                j=json.loads(b)
                db.executemany("INSERT INTO tiers VALUES(?)",((i,) for i in j["debut"]["equipements"]))
                db.executemany("INSERT OR IGNORE INTO tiers VALUES(?)",((ligne[1],) for ligne in j["changements"]))
                nt+=1
            else:
                h=[(n,r["Id_equipement"],r["Id_Gare"]) for r in csv_lire(b)] if typ=="horaire_csv" else [
                   (n,r["id"],r["gareid"]) for r in json.loads(b)]
                db.executemany("INSERT INTO h VALUES(?,?,?)",h)
                n+=1
        if not n or ng!=1 or nt!=1:
            raise ValueError("Fichiers incomplets")
        return calcul(db,n),n


def empreinte(ordre):
    return sha256(("\n".join(ordre)+"\n").encode("ascii")).hexdigest()


def produire():
    refs={r["date"]:r for r in csv_lire((R/"jours.csv").read_bytes())}
    details=csv_lire((R/"cas.csv").read_bytes())
    controle=[]
    lot=fichiers()
    if refs.keys()!=lot.keys():
        raise ValueError("Jours différents")
    cibles=sorted(r["uuid"] for r in csv_lire((R/"anciens_liens.csv").read_bytes()))
    if len(set(cibles))!=5 or len(lot)!=35:
        raise ValueError("Dimensions inattendues")
    constants=set()
    for jour,files in sorted(lot.items()):
        z,n=verifier(files)
        if z["absents"]!=cibles or z["en_plus"] or z["alertes"]!=cibles or not set(cibles)<=set(z["communs"]):
            raise ValueError("Contre-exemple trouvé : "+jour)
        constants.update(z["stables"])
        r=refs[jour]
        avant=[x for x in details if x["date"]==jour]
        perdus=sorted(x["uuid"] for x in avant if x["sncf_union"]=="1" and x["quotidien"]=="0")
        gains=sorted(x["uuid"] for x in avant if x["sncf_union"]=="0" and x["quotidien"]=="1")
        signales=sorted(x["uuid"] for x in avant if x["cle_hors_annuaire"]=="1")
        if (n!=int(r["nb_exports"]) or perdus!=z["absents"] or gains!=z["en_plus"] or signales!=z["alertes"]
                or len(z["officiels"])!=int(r["union_sncf"]) or len(z["quotidien"])!=int(r["quotidien_union"])
                or len(z["communs"])!=int(r["intersection_sncf"]) or len(z["stables"])!=int(r["comparables"])):
            raise ValueError("Divergence avec la lecture Python pour "+jour)
        prevus=sorted(set(z["officiels"])-set(z["alertes"]))
        controle.append(dict(date=jour,nb_exports_sncf=n,uuid_sncf=len(z["officiels"]),uuid_fichier=len(z["quotidien"]),
            alertes_gare=len(z["alertes"]),seulement_sncf=len(z["absents"]),seulement_fichier=len(z["en_plus"]),
            meme_ensemble_apres_ecart=int(prevus==z["quotidien"]),
            sha256_sncf_sans_alertes=empreinte(prevus),sha256_quotidien=empreinte(z["quotidien"])))
    if (sum(x["nb_exports_sncf"] for x in controle)!=135 or len(constants)!=2586
        or sum(int(r["comparables"]) for r in refs.values())!=90221
        or csv_lire((R/"controle_sql.csv").read_bytes())!=[{k:str(v) for k,v in x.items()} for x in controle]):
        raise ValueError("Contrôle global différent")
    print("35 jours, 135 extraits SNCF. Les mêmes 5 UUID sont dans chaque extrait et absents des 35 fichiers quotidiens. Sens inverse : 0.")
    return controle


if __name__=="__main__":
    produire()
