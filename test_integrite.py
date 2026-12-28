"""Tests hors réseau du comparateur ; --page génère une copie de contrôle pour navigateur."""
import argparse
import base64
import csv
from contextlib import redirect_stdout, redirect_stderr, contextmanager
import io
import json
from pathlib import Path
from uuid import uuid4
import unittest
import sys
from unittest.mock import patch

from outil import comparateur as html, integrite as it

ROOT=Path(__file__).resolve().parent
I="11111111-2222-3333-4444-555555555555"
J="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
K="00000000-0000-0000-0000-000000000000"
FN=ROOT/"donnees/atelier"
A,B,SHA,SHB=html.origine()


@contextmanager
def travail():
    d=ROOT/("test-reprise-"+uuid4().hex)
    d.mkdir()
    try:
        yield d
    finally:
        for f in ("avant.csv","apres.csv","d/ecarts.csv","d/bilan.json","couverture.csv",
                  "details.csv","sources.csv","bilan.json","gares_anterieures.csv"):
            (d/f).unlink(missing_ok=True)
        if (d/"d").is_dir():
            (d/"d").rmdir()
        d.rmdir()


def lire(f):
    return it.lire(it.q.local(f))


def texte(s,**options):
    return it.lire(s.encode("utf-8"),**options)


class Tableau(unittest.TestCase):
    def test_antidifference(self):
        a=texte("id\n"+I+"\n"+J)
        b=texte("uuid\n"+I+"\n"+K)
        r,d=it.comparer(a,b)
        self.assertEqual((r["a"]["uuid"],r["b"]["uuid"],r["absents_b"],r["seulement_b"]),(2,2,1,1))
        self.assertEqual({x["uuid"]:x["ecart"] for x in d},{J:"absent_b",K:"seulement_b"})
        self.assertEqual(r["conclusion"],"a_verifier")

    def test_doublons_et_casse(self):
        s="id;gareid\n"+J.upper()+";"+I+"\n"+J+";"+I
        with self.assertRaises(ValueError):
            texte(s)
        a=texte(s,historique=True)
        self.assertEqual((a.lignes,a.bilan()["repetitions"],list(a.elements)),(2,1,[J]))
        with self.assertRaises(ValueError):
            texte(s+"\n"+J+";"+K,historique=True)

    def test_csv_guillemets_utf8_tabulation(self):
        s='\ufeffid\tlibelle\tgareid\r\n'+J+'\t"Hall ""Bas""\n Étage"\t\r\n'
        r=texte(s)
        self.assertEqual(r.elements[J].libelle,'Hall "Bas"\n Étage')
        self.assertEqual(r.elements[J].gare,"")

    def test_cles_ambigues_declarees(self):
        s="ID;UUID\n"+I+";"+K
        with self.assertRaises(ValueError):
            texte(s)
        self.assertEqual(list(texte(s,cle="uuid").elements),[K])
        self.assertEqual(list(texte("Mon numéro\n"+J,cle="mon numéro").elements),[J])

    def test_json_incomplet(self):
        for s in ("", "[]","{}", '{"results":[{"id":"'+I+'"}]}', '[{"id":"'+I+'","id":"'+J+'"}]',
                  '[{"id":"'+I+'"},{"uuid":"'+J+'"}]', '[{"id":null}]','[{"id":"A123"}]',
                  '{"serie":"ascenseurs","debut":{"equipements":{}},"changements":[[]]}'):
            with self.subTest(s=s),self.assertRaises(ValueError):
                texte(s)

    def test_csv_incomplet(self):
        for s in ("", "id\n", "a;b\n1;2","id;ID\n"+I+";"+J, "id;id\n"+I+";"+I,
                  "id;genre\n"+J+";vélo","id;type\n"+I, 'id\n"'+J, "id\n"+J+";x",
                  "id\n"+I+"\nabc", "id;gareid\n"+I+";abc"):
            with self.subTest(s=s),self.assertRaises(ValueError):
                texte(s)

    def test_types_et_gare(self):
        a=texte("id;gare_uuid;type\n"+I+";"+J+";ascenseur")
        b=texte("FacilityRef,id_gare\nSNCF-GC:EscalatorEquipment:"+I+":LOC,"+K)
        r,d=it.comparer(a,b)
        self.assertEqual((r["uuid_a_verifier"],r["types_differents"],r["gares_differentes"]),(1,1,1))
        self.assertEqual(d[0]["ecart"],"type_different|gare_differente")
        with self.assertRaises(ValueError):
            texte("FacilityRef;type\nSNCF-GC:LiftEquipment:"+I+":LOC;escalier_mecanique")

    def test_sortie_dans_journal(self):
        a=texte(json.dumps(dict(serie="ascenseurs",debut=dict(equipements={I:{"type":"ascenseur"}}),
                                changements=[["jour",J,"G","OK","ABSENT"]])))
        self.assertEqual((a.historique,len(a.elements),a.elements[J].genre),(True,2,""))

    def test_ne_pas_confondre_absence_et_inconnu(self):
        a=texte(json.dumps([{"id":I,"etat":"OK"}]))
        b=texte("id;etat\n"+I+";INCONNU")
        r,d=it.comparer(a,b)
        self.assertEqual((r["communs"],r["gares_comparables"],d),(1,0,[]))
        self.assertEqual(r["conclusion"],"aucun_ecart_detecte")

    def test_cli_fichiers_invalides_ecrasement_et_formule(self):
        with travail() as d:
            f=Path(d)/"avant.csv"
            g=Path(d)/"apres.csv"
            dest=Path(d)/"d"
            f.write_text("id;libelle\n"+J+";=3+3\n"+K+";ok",encoding="utf-8")
            g.write_text("uuid\n"+K,encoding="utf-8")
            with redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):
                self.assertEqual(it.principal([str(f),str(f)]),0)
                args=[str(f),str(g),"--sortie",str(dest)]
                self.assertEqual(it.principal(args),1)
                self.assertEqual(it.principal(args),2)
                self.assertEqual(it.principal([str(f),"inexistant.txt"]),2)
            with (dest/"ecarts.csv").open("r",encoding="utf-8-sig",newline="") as src:
                self.assertEqual(next(csv.DictReader(src,delimiter=";"))["libelle_a"],"'=3+3")

    def test_limites(self):
        with patch.object(it,"MAX_LIGNES",1),self.assertRaises(ValueError):
            texte("id\n"+I+"\n"+J)
        for s in ("<!DOCTYPE x><x/>","<x/>","<x>\0</x>"):
            with self.assertRaises(ValueError):
                texte(s)


class Quarantaine(unittest.TestCase):
    def test_comptabilite(self):
        x=ROOT/"outil/exemple"
        def appel(f,trace):
            args=[str(x/"avant.csv"),str(x/f)]
            if trace:
                args+=["--rejets",str(x/"rejets.csv")]
            s=io.StringIO()
            with redirect_stdout(s):
                statut=it.principal(args)
            return statut,json.loads(s.getvalue())
        self.assertEqual(appel("apres.csv",False)[0],1)
        code,res=appel("apres.csv",True)
        self.assertEqual((code,res["absents_b"],res["conclusion"]),(0,1,"absences_documentees"))
        self.assertEqual(appel("remplacement.csv",True)[0],1)
        code,res=appel("avant.csv",True)
        self.assertEqual((code,res["rejets"]["rejets_inattendus"]),(1,1))

    def test_motif_obligatoire_et_unique(self):
        for s in ["uuid;motif\n"+I+";  ", "uuid;motif\n"+I+";test\n"+I+";test",
                  "uuid;ecart\n"+I+";absent_b","uuid;motif\n"+J+";cause;detail"]:
            with self.assertRaises(ValueError):
                it.lire_rejets(s.encode())

    def test_types_et_absence_non_documentee(self):
        r,d=it.comparer(texte("uuid;type\n"+J+";ascenseur\n"+K+";ascenseur"),
                        texte("uuid;type\n"+J+";escalier_mecanique"))
        traces=it.tracer(r,d,b"uuid;motif\n")
        self.assertEqual(traces[0]["classe"],"non_documente")
        it.tracer(r,d,("uuid;motif\n"+K+";choix de test").encode())
        self.assertFalse(r["rejets"]["controle_satisfait"])


class CasPublic(unittest.TestCase):
    def test_export_du_27(self):
        a,b=lire(A),lire(B)
        r,d=it.comparer(a,b)
        self.assertEqual((a.sha256,b.sha256),(SHA,SHB))
        self.assertEqual((r["a"]["uuid"],r["b"]["uuid"],r["absents_b"],r["seulement_b"]),(2583,2578,5,0))
        c=lire(ROOT/"donnees/cf90c25f6c8ebf1f99ff3361fd1184f19ed752ee45f05d711e83767b8634a319.gz")
        self.assertEqual(it.comparer(a,c)[1],d)
        self.assertEqual(it.comparer(c,b)[0]["types_comparables"],2578)
        self.assertEqual(it.comparer(c,b)[1],[])

    def test_xml_cinq(self):
        a,b=lire(FN/"siri.gz"),lire(FN/"netex.gz")
        r,d=it.comparer(a,b)
        self.assertEqual((r["absents_b"],r["communs"],r["types_differents"]),(5,2578,0))
        ex=html.exemple()
        self.assertEqual({x["uuid"] for x in d},{x["uuid"] for x in ex["details"]})
        r,d=it.comparer(lire(FN/"horaire.gz"),b)
        self.assertEqual((r["gares_comparables"],r["gares_differentes"]),(2578,0))

    def test_page(self):
        h=html.rendre(html.exemple())
        self.assertEqual(h,(ROOT/"docs/comparer.html").read_bytes().decode("utf-8"))
        self.assertIn("connect-src 'none'",h)
        self.assertNotIn("<script src=",h)
        self.assertNotIn("fetch(",h)
        self.assertIn(html.A,h)
        self.assertIn(html.B,h)


def fabriquer():
    noms=dict(source=A, csv=B, quotidien=ROOT/"donnees/cf90c25f6c8ebf1f99ff3361fd1184f19ed752ee45f05d711e83767b8634a319.gz",
              juin0=html.fichier("j1"),juin6=html.fichier("j2"),
              conflit_csv=html.fichier("a2"),conflit_json=html.fichier("a2json"),
              siri=FN/"siri.gz",netex=FN/"netex.gz",horaire=FN/"horaire.gz")
    fixtures={k:base64.b64encode(v.read_bytes()).decode() for k,v in noms.items()}
    page=html.rendre(html.exemple())
    js=(ROOT/"test_presence.js").read_text(encoding="utf-8")
    ajout="<script>const fixtures="+json.dumps(fixtures)+";\n"+js+"</script>"
    return page.replace("</body>",ajout+"</body>")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--page",type=Path)
    opt,autres=cli.parse_known_args()
    if opt.page:
        if opt.page.suffix!=".html":
            cli.error("Fichier .html requis")
        with opt.page.open("x",encoding="utf-8",newline="\n") as f:
            f.write(fabriquer())
    else:
        unittest.main(argv=[__file__]+autres)
