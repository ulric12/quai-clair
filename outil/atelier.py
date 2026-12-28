"""Fabrique un atelier HTML autonome pour relire les ascenseurs (local, sans serveur)."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import sys
import re
if __package__:
    from . import quai as q, liaisons as li, raccord
else:
    import quai as q, liaisons as li, raccord

ICI=Path(__file__).resolve().parent
BASE=ICI.parent
ASC="LiftEquipment"
PLAN_URL="https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/83968/83968.20261228.001335.296537.netex"
SIRI_URL="https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/84349/84349.20261224.181405.610873.octet-stream"


def nbre(d):
    return round(d,4) if d is not None else None


def objet(o,p):
    return dict(id=o.id,r=o.numero,d=nbre(q.metres(p,o.point)),p=o.point,op=o.operateur,
                niveau=o.niveau,acces=o.acces)


def fabriquer(plan,flux,objets=None,osm_date=None,osm_hash=None):
    """Les états individuels ne sont volontairement pas copiés dans la page."""
    appareils={k:a for k,a in plan.appareils.items() if a.genre==ASC}
    ids=set(appareils)
    ids.update(i for i,(t,e) in flux.etats.items() if t==ASC)
    groupes=defaultdict(list)
    lieux=q.points_plan(plan)
    for a in appareils.values():
        if a.point:
            groupes[a.point].append(a)
    for groupe in groupes.values():
        groupe.sort(key=lambda a:a.id)
    resultat=li.correspondances(plan,objets) if objets else []
    propositions={r["uuid"]:r for r in resultat}
    noeuds=[o for o in objets or [] if o.type=="node"]
    refs=li.index_ref(noeuds)
    num=defaultdict(set)
    lie=defaultdict(set)
    stations=defaultdict(list)
    for a in appareils.values():
        if a.numero:
            num[a.numero].add(a.id)
        stations[a.gare.id].append(a.id)
    items=[]
    for i in sorted(ids):
        a=appareils.get(i)
        s=flux.etats.get(i)
        m=propositions.get(i)
        e=dict(id=i,gid=a.gare.id if a else "",gare=a.gare.nom if a else "",
               nom=a.nom if a else "",description=a.description if a else "",
               numero=a.numero if a else "",p=a.point if a else None,g=a.gare.point if a else None,
               d=nbre(a.distance) if a else None, mot="", extra=[], group="reste",siri=bool(s))
        items.append(e)
        if not a:
            e.update(group="revoir",mot="absent_netex" if i not in plan.appareils else "types_divergents")
            continue
        if not s:
            e.update(group="revoir",mot="absent_siri")
        elif s[0]!=ASC:
            e.update(group="revoir",mot="types_divergents")
        pb=q.anomalie_position(a)
        if pb:
            if not e["mot"]:
                e.update(group="revoir",mot=pb)
            else:
                e["extra"].append(pb)
        if a.point and len(lieux[a.point])>1:
            e["partage"]=[o.id for o in groupes[a.point] if o.gare.id!=a.gare.id]
            # Distinguer le repère local des équipements à plus d'un kilomètre.
            if not e["mot"]:
                e["mot"]="temoin"
        if m is None:
            continue
        e["extra"].extend(x for x in m["motifs"].split("|") if x and x!=e["mot"])
        e["nb30"]=m["nb_noeuds_30m"]
        e["par_num"]=[objet(z,a.point) for z in sorted(refs[a.numero],key=lambda z:z.id)]
        if a.point and m["decision"]=="ABSTENTION":
            proches=li.voisins(a.point,noeuds,30)
            e["voisins"]=[objet(o,a.point) for _,o in proches[:4]]
            for d,o in proches:
                if d<=1 and o.numero and o.numero!=a.numero:
                    lie[i].update(num[o.numero])
        if e["group"]=="revoir":
            continue
        if m["decision"]=="CANDIDAT_A_RELIRE":
            e.update(group="candidat",mot="candidat",candidat=m["noeud_osm"])
        else:
            tags=e["extra"]
            if "numero_osm_multiple" in tags:
                motif="doublon"
            elif "autre_fiche_sncf_a_1m" in tags or "autre_noeud_osm_a_1m" in tags:
                motif="collision"
            elif "numero_osm_absent" in tags:
                vv=e.get("voisins",[])
                motif="contradiction" if vv and vv[0]["r"] and vv[0]["d"]<=1 and vv[0]["r"]!=a.numero else "sans_numero"
            else:
                motif="a_verifier"
            e.update(group="revoir",mot=motif)
    for i,ls in list(lie.items()):
        for j in ls:
            lie[j].add(i)
    for e in items:
        if e["id"] in lie and lie[e["id"]]:
            e["liees"]=sorted(lie[e["id"]])
    # La version du schéma fait partie de l’empreinte des annotations, pas celle du logiciel.
    lot=dict(version="0.2",netex=plan.publication.isoformat(),siri=flux.publication.isoformat(),
             recu=flux.reception.isoformat(),date_siri=q.analyser_temps(flux)["signal_date"],
             age=round(flux.age),osm=osm_date,netex_sha=plan.sha256,siri_sha=flux.sha256,
             osm_sha=osm_hash,demo=False,items=items)
    return lot


def lire_csv(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f,delimiter=";"))


def enrichir_exemple(lot,dossier):
    """Ajouts propres aux extraits datés. Jamais transférés aux nouveaux fichiers."""
    par_id={e["id"]:e for e in lot["items"]}
    for x in lire_csv(dossier/"sans_fiche.csv"):
        v=par_id[x["uuid"]]
        if v["mot"]!="absent_netex":
            raise ValueError("Échantillon modifié")
        v.update(nom=x["nom_horaire"],hors=dict(id_gare=x["gare_id_horaire"],
                 hist=x["nom_historique_29_09"],proche=x["gare_au_point_le_plus_proche_sans_attribution"],
                 ecart=float(x["ecart_m"])))
    for x in lire_csv(dossier/"chemins_incidents.csv"):
        v=par_id[x["uuid"]]
        if v.get("candidat")!=x["noeud_osm"]:
            raise ValueError("Le nœud ne correspond plus à la référence")
        chemins=[s.split("/")[-1] for s in x["chemins"].split(" | ") if s]
        if any(not ident.isdigit() for ident in chemins):
            raise ValueError("Identifiant de chemin inattendu")
        v.update(voie=dict(n=x["niveaux_explicites_des_chemins"],m=x["niveaux_non_retrouves"],ids=chemins))
    septembre=lire_csv(dossier/"comparaison_septembre.csv")
    for x in septembre:
        if x["evolution"]=="meme_noeud":
            e=par_id[x["uuid"]]
            if e.get("candidat")!=x["noeud_sept"]:
                raise ValueError("Comparaison de septembre incohérente")
            e["stable"]=True
    # L'exemple d'états opposés est ouvertement daté et ne fait pas partie des exports de nœuds.
    cas=[x for x in lire_csv(dossier/"etats_opposes.csv") if x["source"]=="direct_28"]
    if len(cas)!=1 or cas[0]["numero_fiche"]!="5215" or cas[0]["numero_autre"]!="5204":
        raise ValueError("Exemple du 28 à réexaminer")
    for i in ("uuid","autre_uuid"):
        par_id[cas[0][i]]["exemple"]=True
    lot.update(demo=True,plan_url=PLAN_URL,siri_url=SIRI_URL,
               requete_osm='[out:json][timeout:60][date:"2026-12-28T11:15:43Z"];nwr["highway"="elevator"](48.20,1.50,49.20,3.20);out center;')
    return lot


def empreinte_lot(lot):
    data=json.dumps(lot,ensure_ascii=False,separators=(",",":"),sort_keys=True,allow_nan=False)
    return q.empreinte(data.encode())


def ajouter_annuaire(lot,b):
    """Index de recherche par gare, sans créer de nouvelle fiche ni choisir un UIC."""
    gares=raccord.lire_annuaire(b)
    lot["codes"]={e["gid"]:gares[e["gid"]].codes for e in lot["items"]
                  if e["gid"] in gares and gares[e["gid"]].codes and not gares[e["gid"]].invalides}
    lot["annuaire_sha"]=q.empreinte(b)
    return lot


def ajouter_traces(lot,chemin):
    """Conserver les anciennes associations hors des champs de lieu actuels."""
    traces={}
    for r in lire_csv(chemin):
        i=q.uuid(r["uuid"])
        if (r["gares_distinctes"]!="1" or int(r["versions_avec_fiche"])<1 or
                not re.fullmatch(r"https://transport-data-gouv-fr-resource-history-prod\.cellar-c2\.services\.clever-cloud\.com/83968/83968\.2026[0-9]{4}\.[0-9]{6}\.[0-9]{6}\.netex",r["archive_avec_fiche"])):
            raise ValueError("Origine ou portée de la preuve historique à revoir")
        q.inserer(traces,i,dict(gare=r["derniere_gare_netex"],g=q.uuid(r["cle_netex"]),
                date=q.date(r["derniere_publication"]).isoformat(),url=r["archive_avec_fiche"],
                n=int(r["versions_avec_fiche"]),total=int(r["versions_examinees"])))
    if set(traces)!={e["id"] for e in lot["items"] if e.get("hors")}:
        raise ValueError("Les justificatifs ne concernent pas les cinq dossiers sans fiche")
    for e in lot["items"]:
        if e.get("hors"):
            e["hors"]["trace"]=traces[e["id"]]
    return lot


DOS=BASE/"donnees/atelier"


def charger():
    sources=json.loads((DOS/"sources.json").read_text(encoding="utf-8"))
    flux=q.lire_siri(q.local(DOS/"siri.gz"),q.date(sources["siri"]["fin"]))
    plan=q.lire_plan(q.local(DOS/"netex.gz"))
    return flux,plan,*li.chargers(DOS/"ascenseurs.json.gz")


def exemple():
    flux,plan,objets,base,sha=charger()
    d=fabriquer(plan,flux,objets,base,sha)
    lot=enrichir_exemple(d,BASE/"docs/preuves")
    # L'édition déjà distribuée sans UIC porte exactement les mêmes avis par
    # identifiant. N'autoriser l'import de cette édition que sur ses fiches.
    initiale=empreinte_lot(lot)
    if initiale=="28ac95c2e10f12fa0c684676ce12c06381e0e98eaafc44cbbf9e332c7a6d0151":
        lot["ancienne_empreinte"]=initiale
    ajouter_annuaire(lot,q.local(DOS/"liste.gz"))
    suivante=empreinte_lot(lot)
    if suivante=="fcbfe64d1087c8b1e9e4c70cc00d92914b92e6947a9a19c53872e79411cdcb67":
        lot["edition_uic"]=suivante
    return ajouter_traces(lot,BASE/"docs/preuves/anciens_liens.csv")


def rendre(lot):
    tpl=(ICI/"vue.html").read_text(encoding="utf-8")
    style=(ICI/"vue.css").read_text(encoding="utf-8")
    js=(ICI/"vue.js").read_text(encoding="utf-8")
    ident=empreinte_lot(lot)
    lot_public={"empreinte":ident,**lot}
    data=json.dumps(lot_public,ensure_ascii=False,separators=(",",":"),sort_keys=True,allow_nan=False)
    data=data.replace("<",r"\u003C").replace(">",r"\u003E").replace("&",r"\u0026")
    if any(tpl.count(tag)!=1 for tag in ("__STYLE__","__SCRIPT__","__LOT__")):
        raise ValueError("Gabarit incomplet")
    return tpl.replace("__VERSION_QC__",q.VERSION).replace("__STYLE__",style).replace("__SCRIPT__",js).replace("__LOT__",data)


def principal(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--demo",action="store_true",help="Recréer l'atelier des extraits de décembre (archive complète)")
    p.add_argument("--netex",help="Fichier NeTEx SNCF XML, éventuellement gzip")
    p.add_argument("--siri",help="Fichier SIRI SNCF XML, éventuellement gzip")
    p.add_argument("--recu",help="Date de réception SIRI avec fuseau ; par défaut maintenant")
    p.add_argument("--osm",help="Fichier optionnel Overpass ascenseurs ; voir README")
    p.add_argument("--date-osm",help="Date de base pour un extrait sans date")
    p.add_argument("--annuaire",help="Gares de voyageurs SNCF, JSON ou CSV ; active la recherche par code UIC")
    p.add_argument("--sortie",required=True,help="Fichier HTML à créer, sans écrasement")
    a=p.parse_args(argv)
    try:
        if a.demo:
            if a.siri or a.netex or a.osm or a.recu or a.date_osm or a.annuaire:
                p.error("--demo et les fichiers utilisateur sont distincts")
            if not (DOS/"sources.json").exists():
                p.error("--demo nécessite l'archive de recherche complète ; ouvrez docs/atelier.html ou fournissez --siri et --netex")
            lot=exemple()
        else:
            if not (a.siri and a.netex):
                p.error("Utiliser --demo ou indiquer --siri et --netex")
            if a.date_osm and not a.osm:
                p.error("--date-osm suppose --osm")
            plan=q.lire_plan(q.local(a.netex))
            flux=q.lire_siri(q.local(a.siri),q.date(a.recu) if a.recu else q.utc())
            osm=li.chargers(a.osm,a.date_osm) if a.osm else (None,None,None)
            lot=fabriquer(plan,flux,*osm)
            if a.annuaire:
                ajouter_annuaire(lot,q.local(a.annuaire))
        html=rendre(lot)
        if not a.sortie.lower().endswith(".html"):
            p.error("Le fichier de sortie est un HTML")
        with Path(a.sortie).open("x", encoding="utf-8",newline="\n") as f:
            f.write(html)
        print(a.sortie,dict(Counter(r["group"] for r in lot["items"])))
        return 0
    except (ValueError,TypeError,KeyError,OSError,EOFError,AttributeError,RecursionError,csv.Error) as exc:
        print("Atelier non créé :",exc,file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(principal())
