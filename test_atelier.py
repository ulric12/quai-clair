"""Tests de génération HTML. --page produit un banc d'essai hors ligne pour navigateur."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import unittest
from outil import atelier as at,quai as q

ROOT=Path(__file__).resolve().parent


class Atelier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lot=at.exemple()
        cls.lignes=cls.lot["items"]
        cls.html=at.rendre(cls.lot)

    def test_compatibilite_des_annotations(self):
        self.assertIn('id="version">v'+q.VERSION+'</span>',self.html)
        self.assertEqual(self.lot['version'],'0.2')
        self.assertEqual(at.empreinte_lot(self.lot),"756fd33af22c1af2580096e1bedc5bdef2409063593ddb36453b1e831c252973")

    def test_domaines(self):
        self.assertEqual(len(self.lignes),1684)
        self.assertEqual(Counter(x["group"]for x in self.lignes),{"revoir":68,"candidat":497,"reste":1119})
        self.assertEqual(sum(bool(x.get("voie",{}).get("m"))for x in self.lignes),53)
        self.assertEqual(sum(bool(x.get("stable"))for x in self.lignes),497)
        self.assertTrue(all(not x.get("candidat") for x in self.lignes if x["group"]!="candidat"))
        self.assertTrue(all("etat" not in x for x in self.lignes))

    def test_liens_historiques_separes(self):
        anc=[r for r in self.lignes if r.get("hors")]
        self.assertEqual(len(anc),5)
        self.assertEqual(sorted(r["hors"]["trace"]["n"] for r in anc),[1,11,11,20,30])
        self.assertEqual(sum(r["hors"]["id_gare"]==r["hors"]["trace"]["g"] for r in anc),2)
        self.assertFalse(any(r["gid"] or r["gare"] or r.get("candidat") for r in anc))

    def test_provenance(self):
        self.assertEqual({x["numero"]for x in self.lignes if x.get("exemple")},{"5204","5215"})
        self.assertEqual(len([x for x in self.lignes if x.get("partage")]),3)
        self.assertTrue(all(not x["gare"]for x in self.lignes if x.get("hors")))
        self.assertEqual(sum(x.get("mot")=="contradiction" for x in self.lignes),8)
        self.assertEqual(len([x for x in self.lignes if x.get("hors")]),5)

    def test_page_isolee(self):
        self.assertNotIn("<script src=",self.html)
        self.assertNotIn("<iframe",self.html)
        self.assertNotIn("fetch(",self.html)
        self.assertNotIn("localStorage",self.html)
        self.assertNotIn("__LOT__",self.html)
        self.assertIn("connect-src 'none'",self.html)
        j=json.loads(re.search('type="application/json">(.*?)</script>',self.html,re.S).group(1))
        self.assertEqual(len(j["items"]),1684)
        self.assertTrue(re.fullmatch(r"[a-f0-9]{64}",j["empreinte"]))

    def test_pas_de_balises_depuis_fichier(self):
        s='</script><img src=x onerror=alert(2)>'
        html=at.rendre({"items":[{"nom":s}]})
        self.assertNotIn(s,html)
        self.assertEqual(json.loads(re.search('type="application/json">(.*?)</script>',html,re.S).group(1))["items"][0]["nom"],s)

    def test_sans_osm(self):
        flux,plan,_,_,_=at.charger()
        res=at.fabriquer(plan,flux)
        self.assertEqual(sum(x["group"]=="revoir" for x in res["items"]),46)
        self.assertFalse(any(x.get("candidat") or x.get("exemple") or x.get("stable") for x in res["items"]))

def fabriquer_test():
    page=at.rendre(at.exemple())
    js=(ROOT/"test_vue.js").read_text(encoding="utf-8")
    mark="window.addEventListener('hashchange',ancre);"
    if page.count(mark)!=1:
        raise ValueError("Impossible d'insérer le test interne")
    return page.replace(mark,mark+"\n"+js)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--page",help="Produire une page de tests locale (fichier HTML distinct)")
    o,autres=p.parse_known_args()
    if o.page:
        if not o.page.lower().endswith(".html"):
            p.error("Indiquer un fichier .html")
        with Path(o.page).open("x",encoding="utf-8",newline="\n") as f:
            f.write(fabriquer_test())
    else:
        unittest.main(argv=[__file__]+autres)
