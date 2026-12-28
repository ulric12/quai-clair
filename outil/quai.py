"""QuaiClair · contrôle ponctuel des fichiers SNCF Gares & Connexions.

Aucune dépendance externe. Le mode --en-ligne est le seul à faire des requêtes.
Ce module ne fournit pas d'état de voyage ni de garantie d'accessibilité.
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
import zlib
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen, Request
from uuid import UUID

VERSION = "1.0.1"
SOURCE = "https://eu.ftp.opendatasoft.com/sncf/G&C/"
SIRI = SOURCE + "SIRI_accessibilite/SNCF_GC_accessibilite_gares_SIRI.xml"
NETEX = SOURCE + "NeTEx_accessibilite/SNCF_GC_accessibilite_gares.xml"
SN = "{http://www.siri.org.uk/siri}"
NT = "{http://www.netex.org.uk/netex}"
TYPES = {"LiftEquipment", "EscalatorEquipment", "TravelatorEquipment"}
ETATS = {"available": "OK", "notAvailable": "KO", "unknown": "INCONNU"}
REF = re.compile(r"^ASC\.PMR[ .]+([0-9]{4})\b")
AGE_MAX = 600
DISTANCE_MAX = 1_000
RAYON_OSM = 30
MAX = 36 * 1024**2
MENTION = "SNCF Gares & Connexions, SNCF Open Data · ODbL 1.0"
OSM = "© les contributeurs d’OpenStreetMap, https://www.openstreetmap.org/copyright · ODbL 1.0"
AVERT = "Contrôle de fichiers, pas une mesure de terrain. Ne pas en déduire une panne ou un trajet accessible."


def date(texte):
    t = datetime.fromisoformat(texte.strip().replace("Z", "+00:00"))
    if t.utcoffset() is None:
        raise ValueError("Un fuseau horaire est nécessaire (ex. 2026-12-28T10:33:00Z)")
    return t.astimezone(timezone.utc)


def utc():
    return datetime.now(timezone.utc)


def empreinte(b):
    return hashlib.sha256(b).hexdigest()


def limiter(f):
    b = f.read(MAX + 1)
    if len(b) > MAX:
        raise ValueError("Taille supérieure à 36 Mio")
    if b.startswith(b"\x1f\x8b"):
        try:
            with gzip.GzipFile(fileobj=io.BytesIO(b)) as g:
                b = g.read(MAX + 1)
        except zlib.error as exc:
            raise ValueError("Données gzip invalides") from exc
    if not b or len(b) > MAX:
        raise ValueError("Taille nulle ou supérieure à 36 Mio après décompression")
    return b


def local(fichier):
    with Path(fichier).open("rb") as f:
        return limiter(f)


def distant(url):
    if url not in (SIRI, NETEX):
        raise ValueError("Source non prévue")
    req = Request(url, headers={"User-Agent": "QuaiClair/0.2 (rail data quality)", "Accept-Encoding": "gzip"})
    with urlopen(req, timeout=45) as r:
        if urlparse(r.geturl()).scheme != "https" or r.status != 200:
            raise ValueError("Réponse HTTP inattendue")
        return limiter(r)


def lire_xml(b, racine):
    if b"\x00" in b or b"<!DOCTYPE" in b or b"<!ENTITY" in b:
        raise ValueError("XML UTF-8 sans DTD ni déclaration d’entité attendu")
    try:
        top = ET.fromstring(b.decode("utf-8-sig"))
    except ET.ParseError as exc:
        raise ValueError("XML illisible : " + str(exc)) from exc
    if top.tag != racine:
        raise ValueError("Document ou espace de noms inattendu")
    return top


def unique(e, tag, facultatif=False):
    candidats = e.findall(tag)
    if len(candidats) == 1:
        return candidats[0]
    if facultatif and not candidats:
        return None
    raise ValueError(f"{tag.split('}')[-1]} : {len(candidats)} élément(s), un attendu")


def texte(e, tag, facultatif=False):
    v = unique(e, tag, facultatif)
    if v is None:
        return ""
    t = (v.text or "").strip()
    if not t and not facultatif:
        raise ValueError(f"{tag} : texte vide")
    return t


def uuid(t):
    if not isinstance(t, str) or str(UUID(t)) != t.lower():
        raise ValueError("UUID au format 8-4-4-4-12 attendu")
    return t.lower()


def appartenance(s):
    v = s.split(":")
    if len(v) != 4 or v[0] != "SNCF-GC" or v[3] != "LOC" or v[1] not in TYPES:
        raise ValueError("Référence d'équipement SNCF-GC non reconnue")
    return uuid(v[2]), v[1]


def inserer(mapping, cle, valeur):
    if cle in mapping:
        raise ValueError(f"Identifiant en double : {cle}")
    mapping[cle] = valeur


@dataclass
class Flux:
    publication: datetime
    reception: datetime
    # UUID -> (type, état du fichier) ; sans interprétation terrain.
    etats: dict
    sha256: str

    @property
    def age(self):
        return (self.reception - self.publication).total_seconds()


def lire_siri(b, reception):
    if reception.utcoffset() is None:
        raise ValueError("Heure de réception sans fuseau")
    s = lire_xml(b, SN+"Siri")
    service = unique(s, SN+"ServiceDelivery")
    fm = unique(service, SN+"FacilityMonitoringDelivery")
    if texte(service, SN+"ProducerRef") != "SNCF-GC":
        raise ValueError("Producteur SIRI non pris en charge")
    if texte(fm, SN+"Status") not in ("true", "1") or texte(service, SN+"Status", True) not in ("", "true", "1"):
        raise ValueError("Livraison SIRI en erreur")
    if s.find(".//"+SN+"ErrorCondition") is not None:
        raise ValueError("Condition d'erreur SIRI")
    t = date(texte(fm, SN+"ResponseTimestamp"))
    if t != date(texte(service, SN+"ResponseTimestamp")):
        raise ValueError("Dates internes SIRI divergentes")
    d = {}
    conditions = fm.findall(SN+"FacilityCondition")
    if len(conditions) != len(s.findall(".//"+SN+"FacilityCondition")):
        raise ValueError("Structure de livraison non prise en charge")
    for e in conditions:
        ident, genre = appartenance(texte(e, SN+"FacilityRef"))
        statut = texte(unique(e, SN+"FacilityStatus"), SN+"Status")
        if statut not in ETATS:
            raise ValueError(f"État SIRI non pris en charge : {statut[:64]}")
        inserer(d, ident, (genre, ETATS[statut]))
    if not any(tpe == "LiftEquipment" for tpe, etat in d.values()):
        raise ValueError("Aucun ascenseur dans SIRI")
    return Flux(t, reception.astimezone(timezone.utc), d, empreinte(b))


def point(lat, lon):
    p = float(lat), float(lon)
    if not (-90 <= p[0] <= 90 and -180 <= p[1] <= 180):
        raise ValueError("Latitude ou longitude hors bornes")
    return p


def position(e):
    c = unique(e, NT+"Centroid", True)
    if c is None:
        return None
    p = unique(c, NT+"Location", True)
    if p is None:
        return None
    return point(texte(p, NT+"Latitude"), texte(p, NT+"Longitude"))


def metres(a, b):
    """Distance sphérique, pas une distance de parcours ; latitude puis longitude."""
    if a is None or b is None:
        return None
    dlat = math.radians(a[0] - b[0])
    dlon = math.radians(a[1] - b[1])
    h = math.sin(dlat/2)**2 + math.cos(math.radians(a[0])) * math.cos(math.radians(b[0])) * math.sin(dlon/2)**2
    return 12_742_000 * math.asin(math.sqrt(min(1.0, max(0.0, h))))


@dataclass(frozen=True)
class Gare:
    id: str
    nom: str
    point: tuple | None


@dataclass(frozen=True)
class Appareil:
    id: str
    genre: str
    gare: Gare
    nom: str
    description: str
    point: tuple | None

    @property
    def distance(self):
        return metres(self.gare.point, self.point)

    @property
    def numero(self):
        m = REF.match(self.nom) if self.genre == "LiftEquipment" else None
        return m.group(1) if m else None


@dataclass
class Plan:
    publication: datetime
    gares: dict
    appareils: dict
    sha256: str


def lire_plan(b, historique=False):
    top = lire_xml(b, NT+"PublicationDelivery")
    t = date(texte(top, NT+"PublicationTimestamp"))
    if texte(top, NT+"ParticipantRef") != "SNCF-GC":
        raise ValueError("Producteur NeTEx non pris en charge")
    gares, outils = {}, {}
    for sp in top.iter(NT+"StopPlace"):
        parts = sp.get("id", "").split(":")
        if len(parts) != 5 or parts[0] not in ("FR", "MC") or parts[4] != "LOC" or (
                parts[2] != "monomodalStopPlace" and not (historique and parts[2] == "LMO")):
            raise ValueError("Format de gare non reconnu")
        gid = uuid(parts[3])
        gare = Gare(gid, texte(sp, NT+"Name"), position(sp))
        inserer(gares, gid, gare)
        for ep in sp.findall(NT+"equipmentPlaces/"+NT+"EquipmentPlace"):
            elements = list(unique(ep, NT+"placeEquipments"))
            if not elements:
                raise ValueError("Emplacement d'équipement vide")
            pos = position(ep)
            for e in elements:
                identifiant = e.get("id", "")
                if historique and ":" not in identifiant:
                    ident, genre = uuid(identifiant), e.tag.split("}")[-1]
                else:
                    ident, genre = appartenance(identifiant)
                if genre not in TYPES or e.tag != NT+genre or e.get("status") != "active":
                    raise ValueError(f"Type ou statut NeTEx non pris en charge : {ident}")
                fiche = Appareil(ident, genre, gare, texte(e, NT+"Name", True),
                                 texte(e, NT+"Description", True), pos)
                inserer(outils, ident, fiche)
    total = sum(len(top.findall(".//"+NT+genre)) for genre in TYPES)
    if not outils or len(outils) != total or not any(a.genre == "LiftEquipment" for a in outils.values()):
        raise ValueError("Aucun ascenseur ou inventaire NeTEx incomplet à la lecture")
    return Plan(t, gares, outils, empreinte(b))


def analyser_temps(f, precedent=None):
    """L'absence de signal n'est pas une validation. B et C sont des contrôles exploratoires."""
    d = dict(publication_utc=f.publication.isoformat(), reception_utc=f.reception.isoformat(),
             age_secondes=round(f.age, 3), seuil_secondes=AGE_MAX, sha256=f.sha256,
             signal_date="date_future" if f.age < 0 else "trop_ancien" if f.age > AGE_MAX else "dans_le_delai",
             comparaison="sans_precedent", escaliers_identiques=None, ensemble_identique=None)
    if precedent is None:
        return d
    delta = (f.reception-precedent.reception).total_seconds()
    d.update(precedent_utc=precedent.reception.isoformat(), precedent_sha256=precedent.sha256, ecart_secondes=delta)
    if not (0 <= f.age <= AGE_MAX and 0 <= precedent.age <= AGE_MAX):
        d["comparaison"] = "date_non_exploitable"
    elif not 19800 <= delta <= 23400:
        d["comparaison"] = "hors_fenetre_6h"
    elif f.publication <= precedent.publication:
        d["comparaison"] = "horloge_non_croissante"
    else:
        def escaliers(states):
            return {k:v for k,v in states.items() if v[0] == "EscalatorEquipment"}
        e1, e2 = escaliers(precedent.etats), escaliers(f.etats)
        d["escaliers_identiques"] = e1 == e2 if e1 and e2 else None
        a, b = precedent.etats, f.etats
        d["ensemble_identique"] = a == b
        d["entrees"] = len(b.keys()-a.keys())
        d["sorties"] = len(a.keys()-b.keys())
        d["types_modifies"] = sum(a[i][0]!=b[i][0] for i in a.keys() & b.keys())
        d["etats_differents"] = sum(a[i][1]!=b[i][1] for i in a.keys() & b.keys() if a[i][0]==b[i][0])
        if d["entrees"] or d["sorties"] or d["types_modifies"]:
            d["comparaison"] = "inventaire_modifie"
        elif a == b:
            d["comparaison"] = "parc_identique_a_verifier"
        elif d["escaliers_identiques"]:
            d["comparaison"] = "escaliers_identiques_seuls"
        else:
            d["comparaison"] = "changement_observe"
    return d


def points_plan(plan):
    lieux = defaultdict(set)
    for a in plan.appareils.values():
        if a.point is not None:
            lieux[a.point].add(a.gare.id)
    return lieux


def anomalie_position(a):
    if a.point is None:
        return "sans_coordonnees"
    if a.gare.point is None:
        return "sans_point_gare"
    if a.distance > DISTANCE_MAX:
        return "eloigne_de_la_gare"
    return ""


def ligne(k, f, plan, lieux):
    s = f.etats.get(k) if f else None
    a = plan.appareils.get(k) if plan else None
    problemes = []
    if f and not s:
        problemes.append("absent_siri")
    if plan and not a:
        problemes.append("absent_netex")
    if s and a and s[0] != a.genre:
        problemes.append("types_divergents")
    if a:
        p = anomalie_position(a)
        if p:
            problemes.append(p)
        if a.point and len(lieux[a.point]) > 1:
            problemes.append("point_partage_entre_gares")
    if s and s[1] == "INCONNU":
        problemes.append("etat_inconnu")
    return dict(uuid=k, type_siri=s[0] if s else "", type_netex=a.genre if a else "",
                gare_id=a.gare.id if a else "", gare=a.gare.nom if a else "", appareil=a.nom if a else "",
                ecart_gare_m=round(a.distance, 2) if a and a.distance is not None else "",
                motifs="|".join(problemes))


def bilan(f=None, plan=None, precedent=None):
    if f is None and plan is None:
        raise ValueError("Un document est nécessaire")
    if precedent and not f:
        raise ValueError("Pas de comparaison sans le fichier SIRI cible")
    d = dict(version=VERSION, portee=AVERT, source=MENTION, licence="https://opendatacommons.org/licenses/odbl/1-0/")
    clefs, lieux = set(), {}
    if f:
        d["siri"] = {**analyser_temps(f, precedent), "effectif":len(f.etats),
                     "types":dict(Counter(t for t,e in f.etats.values())),
                     "etats_source":dict(Counter(e for t,e in f.etats.values()))}
        clefs.update(f.etats)
    if plan:
        d["netex"] = dict(publication_utc=plan.publication.isoformat(), sha256=plan.sha256, gares=len(plan.gares),
                          effectif=len(plan.appareils), seuil_distance_m=DISTANCE_MAX,
                          types=dict(Counter(a.genre for a in plan.appareils.values())))
        clefs.update(plan.appareils)
        lieux = points_plan(plan)
    if f and plan:
        d["jointure"] = dict(communs=len(plan.appareils.keys() & f.etats.keys()),
                             siri_seul=len(f.etats.keys()-plan.appareils.keys()),
                             netex_seul=len(plan.appareils.keys()-f.etats.keys()))
    motifs, lignes = Counter(), []
    for k in sorted(clefs):
        r = ligne(k, f, plan, lieux)
        if r["motifs"]:
            motifs.update(r["motifs"].split("|"))
            lignes.append(r)
    d.update(motifs=dict(sorted(motifs.items())), lignes_a_examiner=len(lignes))
    return d, lignes


def valeur_csv(v):
    # Préserver les listes numériques de niveaux telles que -1;0;1.5.
    if isinstance(v, str) and re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?(?:;-?[0-9]+(?:\.[0-9]+)?)*", v):
        return v
    if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + v
    return v


def tableau(path, rows, colonnes=None):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=colonnes or list(rows[0]), delimiter=";")
        w.writeheader()
        w.writerows({k: valeur_csv(v) for k,v in r.items()} for r in rows)


def analyser(args):
    a = None
    f = plan = None
    if args.en_ligne:
        if any((args.recu, args.siri, args.netex)):
            raise ValueError("Ne pas mélanger acquisition et fichiers ou date de réception")
        pb = distant(NETEX)
        fb = distant(SIRI)
        f = lire_siri(fb, utc())
        plan = lire_plan(pb)
    else:
        if args.recu and not args.siri:
            raise ValueError("--recu suppose --siri")
        if args.siri:
            b = local(args.siri)
            f = lire_siri(b, date(args.recu) if args.recu else utc())
        if args.netex:
            plan = lire_plan(local(args.netex))
    if args.precedent or args.recu_avant:
        if not (args.precedent and args.recu_avant):
            raise ValueError("Préciser --precedent ET --recu-avant")
        a = lire_siri(local(args.precedent), date(args.recu_avant))
    d, rows = bilan(f, plan, a)
    if args.sortie:
        rep = Path(args.sortie)
        rep.mkdir(parents=True, exist_ok=False)
        if args.en_ligne:
            (rep/"siri.xml.gz").write_bytes(gzip.compress(fb, mtime=0))
            (rep/"netex.xml.gz").write_bytes(gzip.compress(pb, mtime=0))
        (rep/"bilan.json").write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        (rep/"LIRE.txt").write_text("\n".join([AVERT, MENTION, d["licence"], SIRI, NETEX]), encoding="utf-8")
        tableau(rep/"a_examiner.csv", rows, ["uuid","type_siri","type_netex","gare_id","gare","appareil",
                                              "ecart_gare_m","motifs"])
    return d


def principal(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--en-ligne", action="store_true", help="Lire les deux fichiers SNCF, une seule fois")
    p.add_argument("--siri", help="SIRI local, XML ou XML.gz")
    p.add_argument("--netex", help="NeTEx local, XML ou XML.gz")
    p.add_argument("--recu", help="Heure de réception de SIRI avec fuseau ; par défaut maintenant")
    p.add_argument("--precedent", help="SIRI reçu six heures plus tôt (±30 min)")
    p.add_argument("--recu-avant", help="Heure de réception du précédent avec fuseau")
    p.add_argument("--sortie", help="Nouveau dossier pour bilan.json, a_examiner.csv et, en ligne, les deux originaux")
    p.add_argument("--strict", action="store_true", help="Sortie 1 sur signal de vérification ou date hors délai")
    args = p.parse_args(argv)
    try:
        d = analyser(args)
    except (ValueError, EOFError, OSError, TypeError) as exc:
        print(json.dumps({"erreur":str(exc), "portee":AVERT}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(d, indent=2, ensure_ascii=False))
    if args.strict:
        t = d.get("siri", {})
        signal = (t.get("signal_date", "dans_le_delai") != "dans_le_delai" or
                  t.get("comparaison") not in (None, "sans_precedent", "changement_observe") or
                  any(k != "etat_inconnu" for k in d["motifs"]))
        return int(signal)
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
