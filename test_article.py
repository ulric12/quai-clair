"""Vérification éditoriale : chiffres affichés et pièces consultables en local."""
from html.parser import HTMLParser
from pathlib import Path
import json
import re
import unittest
from urllib.parse import urlsplit
from preuve import R, csv_lire

DOC=R.parent


class Lecteur(HTMLParser):
    def __init__(self,src):
        super().__init__()
        self.liens=[]
        self.ids=set()
        self.jours=[]
        self.feed(src)
        self.close()

    def handle_starttag(self,tag,attributs):
        a=dict(attributs)
        for cle in ("href","src"):
            if cle in a and a[cle]:
                self.liens.append(a[cle])
        if "id" in a:
            self.ids.add(a["id"])
        if "data-jour" in a:
            self.jours.append(a["data-jour"])


class Dossier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages=[(DOC/f).read_text(encoding="utf-8") for f in ("index.html","en.html")]
        cls.jours={r["date"]:r for r in csv_lire((R/"jours.csv").read_bytes())}
        cls.sources=csv_lire((R/"sources.csv").read_bytes())

    def test_registre_bilingue(self):
        for p in self.pages:
            z=Lecteur(p)
            self.assertEqual(len(z.jours),36)
            self.assertEqual(set(z.jours),set(self.jours)|{"2026-12-06"})
            contenu=json.loads(re.search(r'id="serie">(.*?)</script>',p).group(1))
            self.assertEqual(set(contenu),set(self.jours))
            for j,r in self.jours.items():
                a=contenu[j]
                self.assertEqual([a["a"],a["b"],a["n"],len(a["h"])],
                                 [int(r[k]) for k in ("union_sncf","quotidien_union","releves","nb_exports")])
                self.assertEqual({a["q"]}|{u for _,u in a["h"]},
                                 {x["source"] for x in self.sources if x["date"]==j and x["jeu"]!="annuaire"})

    def test_perimetre_bilingue(self):
        controle={r["date"]:r for r in csv_lire((R/"perimetre.csv").read_bytes())}
        ann={r["date"]:r["source"] for r in self.sources if r["jeu"]=="annuaire"}
        for p in self.pages:
            contenu=json.loads(re.search(r'id="serie">(.*?)</script>',p).group(1))
            self.assertEqual(set(contenu),set(controle))
            for j,a in contenu.items():
                c=controle[j]
                self.assertEqual((a["att"],a["reste"],a["entrees"],a["sorties"],a["ann"]),
                                 (int(c["attendus"]),0,int(c["entrees"]),int(c["sorties"]),ann[j]))
            self.assertEqual(contenu["2026-11-24"]["entrees"],26)
            self.assertIn("preuves/perimetre.csv",Lecteur(p).liens)

    def test_exemples_du_registre(self):
        mouvements=csv_lire((R/"mouvements.csv").read_bytes())
        jour=[r for r in mouvements if r["date"]=="2026-12-03"]
        self.assertEqual([(r["uuid"],r["avant"],r["apres"]) for r in jour],
                         [("4a2e4224-93b5-47a7-ba07-71ca962b2b80","OK","ABSENT")])
        for p in self.pages:
            self.assertCountEqual(re.findall(r'data-exemple="([^"]+)"',p),
                                  ["2026-12-03","2026-11-24"])

    def test_fiches(self):
        cibles={x["uuid"] for x in csv_lire((R/"anciens_liens.csv").read_bytes())}
        for p in self.pages:
            links=Lecteur(p).liens
            self.assertEqual({x.split("#fiche-")[1] for x in links if "#fiche-" in x},cibles)
            self.assertEqual({x.split("#")[1] for x in links if x.startswith("comparer.html#")},{"dec","midi","soir","juin"})
            self.assertEqual(p.count('<div class="record">'),5)

    def test_navigation(self):
        for page in DOC.glob("*.html"):
            z=Lecteur(page.read_text(encoding="utf-8"))
            for link in z.liens:
                u=urlsplit(link)
                if u.scheme:
                    self.assertIn(u.scheme,("data","https"))
                    continue
                if u.path:
                    fichier=(DOC/u.path).resolve()
                    self.assertTrue(fichier.is_relative_to(DOC) and fichier.is_file(),link)
                elif u.fragment:
                    self.assertIn(u.fragment,z.ids)

    def test_figures(self):
        for p in self.pages:
            tracks=re.findall(r'<div class="track" aria-hidden="true">(.*?)</div>',p)
            self.assertEqual([k.count('class="hit"') for k in tracks],[30,20,11,11,1])
            self.assertTrue(all(k.count("<i ")==31 for k in tracks))
