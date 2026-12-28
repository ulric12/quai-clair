"""Relier prudemment le NeTEx SNCF et des nœuds OpenStreetMap ; utilisation hors ligne.

Ne produit ni itinéraires, ni état temps réel. Un candidat est à vérifier.
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
if __package__:
    from . import quai as q
else:
    import quai as q


ZONE = (48.20, 1.50, 49.20, 3.20)
REGLE = ("Gare dans l'emprise de l'étude ; ASC.PMR et numéro de 4 chiffres unique ; un seul nœud "
         "highway=elevator portant le numéro dans l'extrait, operator SNCF ou absent ; même point à 30 m près ; "
         "pas de second ascenseur SNCF à 1 m du nœud ; pas d'autre nœud ascenseur à 1 m du point SNCF. "
         "Identité et accès non validés. Aucune valeur d'état.")


@dataclass(frozen=True)
class Objet:
    type: str
    id: str
    point: tuple
    numero: str
    operateur: str
    niveau: str
    acces: str

    @property
    def url(self):
        return "https://www.openstreetmap.org/" + self.type + "/" + self.id

    @property
    def cle(self):
        return self.type + "/" + self.id


def lire_objets(b):
    doc = json.loads(b)
    reduit = isinstance(doc, list)
    base = None
    if not reduit:
        if not isinstance(doc, dict) or doc.get("remark") or not doc.get("elements"):
            raise ValueError("JSON Overpass non exploitable, partiel ou vide")
        base = doc.get("osm3s", {}).get("timestamp_osm_base")
        doc = doc["elements"]
    if not doc:
        raise ValueError("Aucun objet OSM")
    objets = {}
    for e in doc:
        tags = e if reduit else e.get("tags", {})
        if not reduit and tags.get("highway") != "elevator":
            raise ValueError("L'extrait doit contenir seulement des ascenseurs")
        typ, ident = e["type"], str(e["id"])
        if typ not in ("node", "way", "relation") or not re.fullmatch(r"[1-9][0-9]{0,16}", ident):
            raise ValueError("Objet cartographique non pris en charge")
        pos = e if reduit or typ == "node" else e["center"]
        objets_texte = tuple(tags.get(k, "") for k in ("ref","operator","level","access"))
        if any(not isinstance(x,str) or len(x) > 1024 for x in objets_texte):
            raise ValueError("Tag OSM non pris en charge")
        obj = Objet(typ, ident, q.point(pos["lat"],pos["lon"]), *objets_texte)
        q.inserer(objets, obj.cle, obj)
    if not any(o.type == "node" for o in objets.values()):
        raise ValueError("Aucun nœud ascenseur dans cet extrait")
    return list(objets.values()),base


def chargers(path, date_osm=None):
    """JSON Overpass avec date, ou extrait réduit accompagné d'un manifeste contrôlé."""
    b = q.local(path)
    objets, base = lire_objets(b)
    if base is None:
        m = Path(path).with_name("source.json")
        if m.is_file():
            fiche = json.loads(m.read_text(encoding="utf-8"))
            if fiche["sha256_extrait"] != q.empreinte(b) or len(objets) != fiche["nombre"]:
                raise ValueError("Le fichier OSM diffère du manifeste")
            base = fiche["base"]
    if base and date_osm and q.date(base) != q.date(date_osm):
        raise ValueError("Dates OSM divergentes")
    if not (base or date_osm):
        raise ValueError("L'extrait doit être daté")
    return objets, q.date(base or date_osm).isoformat(),q.empreinte(b)


def dans_zone(p):
    return p is not None and ZONE[0] <= p[0] <= ZONE[2] and ZONE[1] <= p[1] <= ZONE[3]


def selection(plan):
    return sorted((a for a in plan.appareils.values() if a.numero and dans_zone(a.gare.point)),
                  key=lambda a: (a.numero,a.id))


def index_ref(objets):
    resultat = defaultdict(list)
    for o in objets:
        if o.numero:
            resultat[o.numero].append(o)
    return resultat


def voisins(point, objets, rayon):
    if point is None:
        return []
    proches = []
    for o in objets:
        if o.point is None:
            continue
        if abs(o.point[0] - point[0]) > (rayon+1)/110000:
            continue
        d = q.metres(point, o.point)
        if d <= rayon:
            proches.append((d,o))
    return sorted(proches, key=lambda x:x[0])


def correspondances(plan, objets):
    noeuds = [o for o in objets if o.type == "node"]
    asc = [a for a in plan.appareils.values() if a.genre == "LiftEquipment"]
    ref = index_ref(noeuds)
    codes = Counter(a.numero for a in asc if a.numero)
    lieux = q.points_plan(plan)
    resultat = []
    for a in selection(plan):
        n = a.numero
        candidats = ref[n]
        proches = voisins(a.point, noeuds, q.RAYON_OSM)
        e = candidats[0] if len(candidats)==1 else None
        dist = q.metres(a.point, e.point) if e else None
        motifs = []
        if codes[n] != 1:
            motifs.append("numero_netex_multiple")
        if q.anomalie_position(a):
            motifs.append(q.anomalie_position(a))
        if a.point and len(lieux[a.point]) > 1:
            motifs.append("point_partage_entre_gares")
        if not candidats:
            motifs.append("numero_osm_absent")
        elif len(candidats) > 1:
            motifs.append("numero_osm_multiple")
        if e and e.operateur not in ("","SNCF"):
            motifs.append("autre_operateur")
        if e and e.acces in ("no", "private"):
            motifs.append("acces_restreint")
        if e and dist is not None and dist > q.RAYON_OSM:
            motifs.append("hors_rayon")
        if e and any(b.id != a.id for _,b in voisins(e.point, asc, 1)):
            motifs.append("autre_fiche_sncf_a_1m")
        if e and any(d <= 1 and o.id != e.id for d,o in proches):
            motifs.append("autre_noeud_osm_a_1m")
        retenu = not motifs and e is not None and dist is not None
        resultat.append(dict(
            uuid=a.id, reference_siri=f"SNCF-GC:{a.genre}:{a.id}:LOC", gare_uuid=a.gare.id,
            gare=a.gare.nom, libelle=a.nom, numero=n,
            decision="CANDIDAT_A_RELIRE" if retenu else "ABSTENTION", motifs="|".join(motifs),
            noeud_osm=e.id if retenu else "", url_osm=e.url if retenu else "",
            ecart_m=round(dist,3) if retenu else "", operateur_osm=e.operateur if retenu else "",
            acces_osm=e.acces if retenu else "", niveau_osm=e.niveau if retenu else "",
            nb_noeuds_meme_numero=len(candidats), nb_noeuds_30m=len(proches) if a.point else "",
            source="SNCF Gares & Connexions ; " + q.OSM))
    return resultat


def resumer(plan, objets, lignes, base, sha):
    candidats = [r for r in lignes if r["decision"]=="CANDIDAT_A_RELIRE"]
    if len(candidats) != len({r["noeud_osm"] for r in candidats}):
        raise ValueError("Un même nœud serait utilisé plusieurs fois")
    return dict(version=q.VERSION, sources=[q.MENTION,q.OSM], licence="https://opendatacommons.org/licenses/odbl/1-0/",
                emprise_sud_ouest_nord_est=ZONE, regle=REGLE, netex_utc=plan.publication.isoformat(),
                netex_sha256=plan.sha256, osm_utc=base, osm_sha256=sha, objets_osm=len(objets),
                noeuds_osm=sum(x.type=="node" for x in objets), appareils_etudies=len(lignes),
                gares_etudiees=len({r["gare_uuid"] for r in lignes}), candidats=len(candidats),
                gares_avec_candidat=len({r["gare_uuid"] for r in candidats}),
                candidats_avec_operateur_sncf=sum(r["operateur_osm"]=="SNCF" for r in candidats),
                ecart_max_m=max((r["ecart_m"] for r in candidats),default=None),
                abstentions=len(lignes)-len(candidats),
                motifs_non_exclusifs=dict(Counter(m for r in lignes for m in r["motifs"].split("|") if m)))


def ecrire(rep, synthese, lignes):
    if not lignes:
        raise ValueError("Aucune fiche correspondant au motif et à l'emprise")
    rep.mkdir(parents=True, exist_ok=False)
    (rep/"synthese.json").write_text(json.dumps(synthese, ensure_ascii=False, indent=2), encoding="utf-8")
    (rep/"LIRE.txt").write_text("\n".join([REGLE,q.AVERT,q.MENTION,q.OSM,synthese["licence"]]),encoding="utf-8")
    for cle,nom in [("CANDIDAT_A_RELIRE","candidats"),("ABSTENTION","abstentions")]:
        q.tableau(rep/(nom+".csv"), [r for r in lignes if r["decision"]==cle],list(lignes[0]))


def principal(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--netex", required=True, help="Fichier SNCF NeTEx, XML ou XML.gz")
    p.add_argument("--osm", required=True, help="Extrait JSON Overpass avec positions ou extrait joint (.gz accepté)")
    p.add_argument("--date-osm", help="Date de base avec fuseau si absente de l'extrait")
    p.add_argument("--sortie", required=True, help="Nouveau dossier")
    args = p.parse_args(argv)
    try:
        plan = q.lire_plan(q.local(args.netex))
        objets,base,sha = chargers(args.osm, args.date_osm)
        lignes = correspondances(plan, objets)
        synthese = resumer(plan,objets,lignes,base,sha)
        ecrire(Path(args.sortie),synthese,lignes)
    except (ValueError, KeyError, TypeError, AttributeError, EOFError, OSError) as exc:
        print("Contrôle interrompu :", exc, file=sys.stderr)
        return 2
    print(json.dumps(synthese, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
