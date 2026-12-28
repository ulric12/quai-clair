"""Cas minimaux de la règle de périmètre, indépendants du jeu de données publié."""
import unittest
from outil.raccord import Notice
from perimetre import analyser


class Perimetre(unittest.TestCase):
    def appliquer(self, extraits, debut=(), changements=()):
        ann={"G":Notice("Gare", ("08700001","08700002")), "H":Notice("Halte", ())}
        quotidien={"jour":"2026-12-27", "debut":{"equipements":dict.fromkeys(debut)}, "changements":changements}
        return analyser(quotidien["jour"], extraits, ann, quotidien)

    def test_sans_code_distinct_de_gare_non_trouvee(self):
        r,m,exclus,cles=self.appliquer([[("1","H"),("2","X"),("3","G")]],["3"])
        self.assertEqual((r["cles_sans_uic"],r["cles_absentes"],r["attendus"]),(1,1,1))
        self.assertEqual((m,exclus,cles),([],{"1","2"},{"X"}))

    def test_entree_puis_sortie_ne_supprime_pas_la_ligne(self):
        r,m,exclus,_=self.appliquer([[("1","X")],[("1","G")],[("1","X")]],changements=[
            ["10:00","1","08700001","ABSENT","INCONNU"],
            ["13:00","1","08700001","INCONNU","ABSENT"]])
        self.assertEqual((r["entrees"],r["sorties"],r["uuid_mixtes"],r["publies"]),(1,1,1,1))
        self.assertFalse(exclus)
        self.assertEqual(len(m),2)

    def test_egalite_des_totaux_ne_suffit_pas(self):
        r,_,_,_=self.appliquer([[("1","G")]],["2"])
        self.assertEqual(r["attendus"],r["publies"])
        self.assertEqual((r["attendus_non_publies"],r["publies_non_attendus"]),(1,1))

    def test_doublon_et_extrait_vide_refuses(self):
        for extrait in ([],[("1","G"),("1","G")]):
            with self.assertRaises(ValueError):
                self.appliquer([extrait])

    def test_mouvement_est_une_comparaison_distincte(self):
        r,_,_,_=self.appliquer([[("1","G")],[("1","G"),("2","G")]],["1","2"])
        self.assertEqual((r["variables_sncf"],r["ecarts_mouvements"],r["attendus_non_publies"]),(1,1,0))
