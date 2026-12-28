"""Relecture locale de l'étude. N'écrit aucun résultat et ne contacte aucun service."""
from collections import defaultdict
import gzip
from hashlib import sha256
import json
import re
from xml.etree import ElementTree as ET
from datetime import date, timedelta
from preuve import R, T, csv_lire, produire, fichiers, lecture

D=T/"donnees"
ID="b059d023-ffea-4458-b909-289119e0c349"
UUID=re.compile(r"\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b",re.I)


def exiger(test, message):
    if not test:
        raise ValueError(message)


def csv(nom):
    return csv_lire((R/nom).read_bytes())


def lire(f,sha,limite=32*1024**2):
    with gzip.open(f) as stream:
        b=stream.read(limite+1)
    exiger(len(b)<=limite and sha256(b).hexdigest()==sha,"Empreinte invalide : "+str(f))
    return b


def dates():
    lot=fichiers()
    calendrier={(date(2026,11,22)+timedelta(days=i)).isoformat() for i in range(36)}
    exiger(set(lot)==calendrier-{"2026-12-06"},"Calendrier non conforme")
    meta=json.loads((D/"catalogue.source.json").read_text(encoding="utf-8"))
    catalogue=json.loads(lire(D/"catalogue.json.gz",meta["sha256"]))
    exiger(sorted(x["date"] for x in catalogue["fichiers"])==sorted(lot),"Catalogue différent")
    complet=0
    for jour,files in lot.items():
        quotidien,=[x for x in files if x["jeu"]=="quotidien"]
        data=json.loads(lecture(quotidien))
        complet+=int(data["releves"]==24)
        exiger(data["jour"]==jour,"Jour non conforme")
    exiger(complet==23,"Nombre de jours à 24 relevés")
    dernier=[x for x in lot["2026-12-27"] if x["jeu"].startswith("horaire")]
    exiger(len(dernier)==4,"Quatre extraits le 27 décembre")
    for x in dernier:
        r,=[y for y in json.loads(lecture(x)) if y["id"]==ID]
        exiger(r["etat_de_fonctionnement"]=="KO" and "3088" in r["libelle"],"Libellé ou état du 3088")
    print("27 décembre : le fichier SNCF contient le 3088 avec la valeur KO aux quatre lectures.")


def historique():
    refs={r["uuid"]:r for r in csv("anciens_liens.csv")}
    obs={(r["archive"],r["uuid"]):r for r in csv("plans.csv")}
    archives=csv("archives.csv")
    exiger(len(archives)==len({r["sha256"] for r in archives})==31 and len(obs)==155,"Nombre de versions")
    vus=defaultdict(list)
    for r in archives:
        h=r["sha256"]
        exiger(re.fullmatch("[0-9a-f]{64}",h),"Nom de fichier")
        b=lire(D/(h+".gz"),h)
        exiger(b"<!DOCTYPE" not in b.upper(),"Document hors périmètre")
        root=ET.fromstring(b)
        exiger(root.findtext("{*}PublicationTimestamp")==r["publication"],"Horodatage NeTEx")
        fiches={}
        for sp in root.iterfind(".//{*}StopPlace"):
            for e in sp.iterfind(".//{*}LiftEquipment"):
                ids=UUID.findall(e.attrib["id"].lower())
                if not set(ids)&refs.keys():
                    continue
                ident,=ids
                parent,=UUID.findall(sp.attrib["id"].lower())
                exiger(ident not in fiches,"Doublon historique")
                fiches[ident]=(parent,sp.findtext("{*}Name"),e.get("status",""))
        for i in refs:
            ligne=obs[r["source"],i]
            exiger((i in fiches)==(ligne["present"]=="1"),"Présence historique : "+i)
            if i in fiches:
                exiger(fiches[i]==(ligne["gare_uuid"],ligne["gare"],ligne["statut_xml"]),"Parent ou statut non conforme : "+i)
                vus[i].append((r["source"],fiches[i][0]))
        del root,b
    for i,ref in refs.items():
        exiger(len(vus[i])==int(ref["versions_avec_fiche"]) and vus[i][-1][0]==ref["archive_avec_fiche"] and
               {g for _,g in vus[i]}=={ref["cle_netex"]},"Historique de "+i)
    print("31 inventaires NeTEx ; 155 présences ou absences contrôlées, y compris les anciennes gares.")


def autres():
    cas=json.loads((D/"cas.json").read_text(encoding="utf-8"))
    data={k:lecture(x) for k,x in cas.items()}
    def lignes(k):
        return csv_lire(data[k])
    def gares(k):
        return {r["Id_equipement"]:r["Id_Gare"] for r in lignes(k)}
    a,b=gares("j1"),gares("j2")
    changements={(i,a[i],b[i]) for i in a.keys()&b.keys() if a[i]!=b[i]}
    exiger(a.keys()==b.keys() and len(a)==2648 and len(changements)==16 and
           changements=={(r["uuid"],r["cle_avant"],r["cle_apres"]) for r in csv("changements_juin.csv")} and
           sum(k=="HORS_GARE" for _,k,_ in changements)==14,"15 juin : clés de gare")
    matin,midi,soir=map(gares,("a1","a2","a3"))
    etats=defaultdict(set)
    for x in lignes("a2"):
        etats[x["Id_equipement"]].add(x["Etat de fonctionnement"])
    doubles={i for i,v in etats.items() if v=={"OK","KO"}}
    exiger(matin==soir and len(matin)==2645 and len(midi)==1503 and len(lignes("a2"))==1508 and
           len(matin.keys()-midi.keys())==1142 and len(doubles)==5 and doubles.isdisjoint(r["uuid"] for r in csv("anciens_liens.csv")),
           "7 août : contradiction ou écart non retrouvé")
    dossier=D/"atelier"
    for k,v in json.loads((dossier/"sources.json").read_text(encoding="utf-8")).items():
        lire(dossier/(k+".gz"),v["sha256"])
    lire(dossier/"ascenseurs.json.gz",json.loads((dossier/"source.json").read_text(encoding="utf-8"))["sha256_extrait"])
    print("15 juin : 16 rattachements modifiés. 7 août : 1 142 UUID manquent à midi et 5 portent deux valeurs opposées.")


def codes():
    from outil import raccord,quai
    totaux,appareils,relations,rejets,_=raccord.traiter(*(quai.local(D/"atelier"/(k+".gz")) for k in ("liste","siri","netex")))
    indices=defaultdict(set)
    for r in relations:
        indices[r["gare_uuid"]].add(r["code_uic"])
    n=[len(indices[r["gare_uuid"]]) for r in appareils]
    exiger(len(n)==2583 and n.count(0)==5 and sum(n)==2962 and sum(x>1 for x in n)==245 and
           {x["uuid"] for x in rejets}=={x["uuid"] for x in csv("anciens_liens.csv")},"Jointure des codes de gare")
    print("Simulation des codes de gare : 2 962 paires pour 2 578 des 2 583 équipements.")


if __name__=="__main__":
    produire()
    dates()
    import perimetre
    perimetre.verifier()
    autres()
    codes()
    historique()
