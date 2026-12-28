"""Relation équipement – gare – UIC : essais de conservation et contre-exemples."""
from contextlib import redirect_stdout, redirect_stderr, closing
import csv
import io
import json
from pathlib import Path
import sqlite3
from uuid import uuid4
import unittest

from outil import raccord as rc, quai as q, integrite as it, atelier

G="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
H="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeef"
E="11111111-2222-3333-4444-555555555555"
F="11111111-2222-3333-4444-555555555556"
T="LiftEquipment"


def gare(g=G,codes="00123456;00234567"):
    return {"id":g,"nom":"Une gare","codes_uic":codes}


def notices(*l):
    return rc.lire_annuaire(json.dumps(l).encode())


def fichiers(gh=G,genre=T,ajouts=False):
    d=q.date("2026-12-24T16:14:00Z")
    g=q.Gare(G,"Une gare",None)
    a={E:q.Appareil(E,T,g,"Un ascenseur","",None)}
    ancien={E:it.Entree(genre,gh,"Ancien nom")}
    if ajouts:
        ancien[F]=it.Entree(T,H,"En plus")
    return q.Flux(d,d,{E:(T,"unknown")},""),q.Plan(d,{G:g},a,""),it.Jeu("JSON",ancien,len(ancien))


class Schemas(unittest.TestCase):
    def test_isoler_code_et_gare(self):
        gs=notices(gare(),gare(H,"00234567;00234567"))
        self.assertEqual(gs[G].codes,("00123456","00234567"))
        self.assertEqual(gs[H].repetitions,1)
        self.assertEqual(rc.indexer(gs)["00234567"],{G,H})
        bilan,lignes,liens,rejets,_=rc.rapprocher(gs,*fichiers())
        self.assertEqual((len(lignes),len(liens),len(rejets)),(1,3,0))
        self.assertEqual(bilan["annuaire"]["codes_partages"],1)
        self.assertIn("code_partage_entre_gares",lignes[0]["remarques"])
        self.assertNotIn("code_uic",lignes[0])

    def test_csv_liste(self):
        s='Id_Gare;Nom_Gare;Code_UIC\r\n'+G.upper()+';"Une gare";"00234567; 00123456"\r\n'
        self.assertEqual(rc.lire_annuaire(s.encode("utf-8-sig")),notices(gare()))

    def test_structure(self):
        for b in (b"[]",b'{"id":"abc"}',b'[{"id":"","id":""}]',b"abc;abc\n",
                  json.dumps([gare(),gare()]).encode(),json.dumps([gare("ID")]).encode(),
                  json.dumps([gare(G,12345678)]).encode()):
            with self.subTest(b=b),self.assertRaises(ValueError):
                rc.lire_annuaire(b)

    def test_code_partiel_ou_absent(self):
        for gs,m in ((notices(gare(G,"00123456;ABC")),"code_invalide"),
                     (notices(gare(G,"")),"sans_code"),(notices(gare(H)),"gare_hors_annuaire")):
            r=rc.rapprocher(gs,*fichiers())
            self.assertEqual(r[3][0]["motifs"],m)
            self.assertFalse(r[1][0]["gare_uuid"])
            self.assertEqual(r[1][0]["nb_codes"],0)

    def test_contradictions(self):
        for gh,t,m in ((H,T,"conflit_gare"),(G,"EscalatorEquipment","type_horaire_different")):
            r=rc.rapprocher(notices(gare(),gare(H)),*fichiers(gh,t))
            self.assertEqual(r[3][0]["motifs"],m)
            self.assertEqual(r[3][0]["gare_uuid_horaire"],gh)
        fl,p,h=fichiers()
        fl.etats[E]=("EscalatorEquipment","unknown")
        self.assertEqual(rc.rapprocher(notices(gare()),fl,p)[3][0]["motifs"],"type_different")

    def test_non_substitution(self):
        fl,p,h=fichiers(ajouts=True)
        p.appareils.clear()
        r=rc.rapprocher(notices(gare()),fl,p,h)
        self.assertEqual(r[1][0]["uuid"],E)
        self.assertEqual(r[3][0]["gare_uuid"],"")
        self.assertEqual(r[3][0]["motifs"],"sans_fiche_netex")
        self.assertEqual(r[4],[dict(uuid=F,netex=0,horaire=1)])
        self.assertEqual(rc.rapprocher(notices(gare()),hist=h)[1][0]["gare_uuid"],G)

    def test_stricte(self):
        fl,p,h=fichiers()
        gs=notices(gare())
        for a,b,d in ((fl,None,None),(None,p,None),(None,None,None)):
            with self.assertRaises(ValueError):
                rc.rapprocher(gs,a,b,d)
        h.elements[E]=it.Entree()
        with self.assertRaises(ValueError):
            rc.rapprocher(gs,hist=h)

    def test_atelier_annuaire(self):
        lot=dict(items=[dict(gid=G),dict(gid=G),dict(gid=H),dict(gid="")])
        atelier.ajouter_annuaire(lot,json.dumps([gare(),gare(H,"00123456;erreur")]).encode())
        self.assertEqual(lot["codes"],{G:("00123456","00234567")})
        self.assertEqual(len(lot["items"]),4)
