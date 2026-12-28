"""Tests de l'outil indépendant de la vitrine. python -B -m unittest -v test_outil"""
from contextlib import redirect_stdout,redirect_stderr,contextmanager
from datetime import timedelta
import gzip
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from uuid import UUID,uuid4

from outil import quai as q, liaisons as li

T = q.date("2026-12-28T00:00:00Z")
A,B,C,D,G,H = (str(UUID(int=i)) for i in range(1,7))
ASC,ESC = "LiftEquipment","EscalatorEquipment"
LIGNES = [(A, ASC, "available"),(B, ASC, "unknown"),(C, ESC, "notAvailable")]
ROOT = Path(__file__).parent


@contextmanager
def espace_de_test():
    # Répertoire local unique, non partagé entre les essais.
    dossier = ROOT/("test-quai-"+uuid4().hex)
    dossier.mkdir()
    try:
        yield dossier
    finally:
        (dossier/"s.xml").unlink(missing_ok=True)
        if (dossier/"nouveau").exists():
            for n in ("bilan.json","LIRE.txt","a_examiner.csv"):
                (dossier/"nouveau"/n).unlink(missing_ok=True)
            (dossier/"nouveau").rmdir()
        dossier.rmdir()


def xml(lignes=LIGNES, dt=T, statut="true"):
    x = "".join(f"""<FacilityCondition><FacilityRef>SNCF-GC:{t}:{i}:LOC</FacilityRef>
        <FacilityStatus><Status>{s}</Status></FacilityStatus></FacilityCondition>""" for i,t,s in lignes)
    return f"""<Siri xmlns="http://www.siri.org.uk/siri"><ServiceDelivery>
    <ResponseTimestamp>{dt.isoformat()}</ResponseTimestamp><ProducerRef>SNCF-GC</ProducerRef>
    <FacilityMonitoringDelivery><ResponseTimestamp>{dt.isoformat()}</ResponseTimestamp>
    <Status>{statut}</Status>{x}</FacilityMonitoringDelivery></ServiceDelivery></Siri>""".encode()


def fabriquer(ident, code, lat=48.2,lon=2.1, gare=G, p=(48.2,2.1)):
    return q.Appareil(ident,ASC,q.Gare(gare,"Exemple",p),f"ASC.PMR {code} Quai 1","",
                      (lat,lon) if lat is not None else None)


def plan(lst):
    return q.Plan(T,{a.gare.id:a.gare for a in lst},{a.id:a for a in lst},"synthetique")


def noeud(ident,ref,lat=48.2,lon=2.1,op="SNCF",acces="",typ="node"):
    return li.Objet(typ,str(ident),(lat,lon),ref,op,"0;1",acces)


class TestsDates(unittest.TestCase):
    def setUp(self):
        self.p = q.lire_siri(xml(),T)

    def six(self,lignes=LIGNES,delta=21600):
        d = T + timedelta(seconds=delta)
        return q.analyser_temps(q.lire_siri(xml(lignes,dt=d),d), self.p)

    def test_age(self):
        for age,sig in [(-1,"date_future"),(0,"dans_le_delai"),(600,"dans_le_delai"),(600.01,"trop_ancien")]:
            with self.subTest(age=age):
                f = q.lire_siri(xml(),T+timedelta(seconds=age))
                self.assertEqual(q.analyser_temps(f)["signal_date"],sig)
        self.assertEqual(q.date("2026-12-28T01:00:00+01:00"),T)
        with self.assertRaises(ValueError):
            q.date("2026-12-28T01:00:00")

    def test_rejeu_horodatage_ancien(self):
        f = q.lire_siri(xml(),T+timedelta(hours=6))
        d = q.analyser_temps(f,self.p)
        self.assertEqual(d["signal_date"],"trop_ancien")
        self.assertIsNone(d["ensemble_identique"])
        self.assertIsNone(d["escaliers_identiques"])

    def test_sans_precedent(self):
        self.assertEqual(q.analyser_temps(self.p)["comparaison"],"sans_precedent")

    def test_ordre_et_limites(self):
        for n in (19800,21600,23400):
            r = self.six(LIGNES[::-1],n)
            self.assertTrue(r["escaliers_identiques"] and r["ensemble_identique"])
            self.assertEqual(r["comparaison"],"parc_identique_a_verifier")
        for n in (19799,23401):
            self.assertIsNone(self.six(delta=n)["ensemble_identique"])

    def test_only_asc(self):
        r = self.six([(A,ASC,"notAvailable")]+LIGNES[1:])
        self.assertTrue(r["escaliers_identiques"])
        self.assertFalse(r["ensemble_identique"])
        self.assertEqual(r["comparaison"],"escaliers_identiques_seuls")

    def test_contraste_escaliers(self):
        # Contre-exemple : une partie des états peut être figée sans déclencher le témoin.
        r = self.six(LIGNES[:2]+[(C,ESC,"available")])
        self.assertFalse(r["escaliers_identiques"])
        self.assertFalse(r["ensemble_identique"])
        self.assertEqual(r["comparaison"],"changement_observe")

    def test_numero_modifie(self):
        r = self.six(LIGNES[:2]+[(D,ESC,"notAvailable")])
        self.assertFalse(r["escaliers_identiques"])
        self.assertEqual(r["comparaison"],"inventaire_modifie")
        self.assertEqual((r["entrees"],r["sorties"]),(1,1))
        self.assertEqual(r["etats_differents"],0)

    def test_pas_de_temoins(self):
        self.assertIsNone(self.six(LIGNES[:2])["escaliers_identiques"])

    def test_lecture_stricte(self):
        for doc in [xml([]),xml(LIGNES*2),xml(statut="false"),xml().replace(b"unknown",b"autre"),
                    xml().replace(b"SNCF-GC",b"Autre",1),xml().replace(b"2026-",b"2020-",1),
                    xml().replace(b"<FacilityRef>",b"<FacilityRef>x</FacilityRef><FacilityRef>",1),
                    xml().replace(b"SNCF-GC:LiftEquipment:",b"SNCF-GC:Lift:",1),
                    xml().replace(b":LOC",b":OTHER",1),b"<!DOCTYPE x>"+xml(),b"\x00",b"<html/>"]:
            with self.subTest(document=doc[:80]),self.assertRaises(ValueError):
                q.lire_siri(doc,T)

    def test_gzip(self):
        self.assertEqual(q.limiter(io.BytesIO(gzip.compress(xml()))),xml())
        with patch.object(q,"MAX",100), self.assertRaises(ValueError):
            q.limiter(io.BytesIO(gzip.compress(b"A"*1000)))

    def test_ligne_commande(self):
        with espace_de_test() as tmp, patch.object(q,"distant",side_effect=AssertionError), \
             redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            loc = Path(tmp)/"s.xml"
            loc.write_bytes(xml())
            args=["--siri",str(loc),"--recu",T.isoformat(),"--strict"]
            self.assertEqual(q.principal(args),0)
            self.assertEqual(q.principal(args+["--precedent",str(loc)]),2)
            loc.write_bytes(xml(dt=T-timedelta(minutes=11)))
            sortie=Path(tmp)/"nouveau"
            self.assertEqual(q.principal(args+["--sortie",str(sortie)]),1)
            self.assertEqual(q.principal(args+["--sortie",str(sortie)]),2)
            d=json.loads((sortie/"bilan.json").read_text(encoding="utf-8"))
            self.assertEqual(d["siri"]["signal_date"],"trop_ancien")
            self.assertEqual(d["motifs"],{"etat_inconnu":1})
            self.assertNotIn("available",(sortie/"a_examiner.csv").read_text(encoding="utf-8-sig"))

    def test_tableur(self):
        for text in ["=formule","+1+1","-1+1"," @cmd","\t=2+2"]:
            self.assertTrue(q.valeur_csv(text).startswith("'"))
        for text in ["-1;0;1.5","48.234","-2","Quai 24"]:
            self.assertEqual(q.valeur_csv(text),text)


class TestsGeographie(unittest.TestCase):
    def test_points(self):
        self.assertAlmostEqual(q.metres((0,0),(0,1)),111194.93,places=1)
        self.assertAlmostEqual(q.metres((45.4407088,1.5702735),(43.7209452,-1.0494304)),282134.98,places=1)
        self.assertIsNone(q.metres(None,(0,0)))
        self.assertEqual(q.metres((1,2),(1,2)),0)
        for t in [(91,0),("nan",2),(55,"inf"),(-45,-181)]:
            with self.assertRaises(ValueError):
                q.point(*t)

    def test_sans_coordonnees(self):
        p = plan([fabriquer(A,"2001",None)])
        d,rows = q.bilan(plan=p)
        self.assertEqual(d["motifs"],{"sans_coordonnees":1})
        self.assertEqual(rows[0]["ecart_gare_m"],"")

    def test_jointure_externe(self):
        f = q.lire_siri(xml(),T)
        p = plan([fabriquer(A,"2001"),fabriquer(C,"2002"),fabriquer(D,"2003")])
        d,rows = q.bilan(f,p)
        self.assertEqual(d["jointure"],dict(communs=2,siri_seul=1,netex_seul=1))
        self.assertEqual(d["motifs"],dict(absent_netex=1,absent_siri=1,etat_inconnu=1,types_divergents=1))
        self.assertEqual(len(rows),3)

    def test_gare_distante(self):
        p = plan([fabriquer(A,"2001"),fabriquer(B,"2002",gare=H,p=(49.1,2.4))])
        d,r = q.bilan(plan=p)
        self.assertEqual(d["motifs"],dict(eloigne_de_la_gare=1,point_partage_entre_gares=2))

    def test_osm_lecture(self):
        doc={"osm3s":{"timestamp_osm_base":T.isoformat()},
             "elements":[dict(type="node",id="45",lat=48.2,lon=2.1,tags={"highway":"elevator","ref":"3111"})]}
        os,d=li.lire_objets(json.dumps(doc).encode())
        self.assertEqual(os[0].cle,"node/45")
        self.assertEqual(os[0].numero,"3111")
        self.assertEqual(d,T.isoformat())
        doc["elements"]*=2
        with self.assertRaises(ValueError):
            li.lire_objets(json.dumps(doc).encode())
        doc["remark"]="temps dépassé"
        with self.assertRaises(ValueError):
            li.lire_objets(json.dumps(doc).encode())

    def test_numero_strict(self):
        self.assertIsNone(fabriquer(A,"12345").numero)
        self.assertIsNone(fabriquer(A,"990A").numero)
        self.assertEqual(fabriquer(A,"0031").numero,"0031")

    def test_reference_ou_position_seule_insuffisante(self):
        p = plan([fabriquer(A,"5204")])
        for o in [noeud(1,"5215"),noeud(2,"5204",lat=48.3),noeud(3,"5204",op="Autre"),
                  noeud(4,"5204",acces="private"),noeud(5,"5204",typ="way")]:
            m=li.correspondances(p,[o])[0]
            self.assertEqual(m["decision"],"ABSTENTION")
            self.assertEqual(m["noeud_osm"],"")

    def test_collisions(self):
        a,b = fabriquer(A,"5204"),fabriquer(B,"5215",lat=48.200002)
        o = noeud(120,"5204")
        # Même référence dans deux gares : on ne choisit pas le proche même s'il est unique à 30 m.
        self.assertIn("numero_osm_multiple",li.correspondances(plan([a]),[o,noeud(135,"5204",lat=48.3,op="")])[0]["motifs"])
        self.assertIn("autre_fiche_sncf_a_1m",li.correspondances(plan([a,b]),[o])[0]["motifs"])
        self.assertIn("autre_noeud_osm_a_1m",li.correspondances(plan([a]),[o,noeud(2,"")])[0]["motifs"])
        self.assertIn("numero_netex_multiple",li.correspondances(plan([a,fabriquer(B,"5204",lat=48.3)]),[o])[0]["motifs"])

    def test_ambiguite_geometrie(self):
        a = fabriquer(A,"4057")
        # Un nœud et un contour au même endroit ne sont pas un conflit entre deux nœuds.
        o = [noeud(1,"4057",op=""),noeud(2,"4057",op="",typ="way")]
        r = li.correspondances(plan([a]),o)[0]
        self.assertEqual(r["noeud_osm"],"1")
        self.assertEqual(r["decision"],"CANDIDAT_A_RELIRE")
        self.assertNotIn("etat",r)

    def test_aucun_score_trompeur(self):
        a = fabriquer(A,"4057")
        r = li.correspondances(plan([a]),[noeud(1,"4057")])[0]
        self.assertFalse({"confiance","accessible","etat","score"} & set(r))


if __name__=="__main__":
    unittest.main()
