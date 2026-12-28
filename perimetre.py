"""Rejouer le critère de gare décrit par Train Nomade, sur nos propres archives.

Pour chaque journée, le même annuaire antérieur est employé pour tous les extraits.
L'existence d'au moins un UIC suffit. Ne jamais choisir arbitrairement un code.
"""
from collections import Counter
import csv
from datetime import datetime, timedelta
from io import StringIO
import json

from outil.raccord import lire_annuaire
from preuve import R, csv_lire, fichiers, lecture


def analyser(jour, extraits, annuaire, quotidien):
    """Filtrer AVANT l'union. Les sorties restent présentes dans le journal."""
    attendus, etablis, refuses = set(), set(), set()
    non_reconnues, sans_code, lots = set(), set(), []
    n_lignes = 0
    for lignes in extraits:
        vus = set()
        for ident, gare in lignes:
            if not ident or ident in vus:
                raise ValueError("Identifiant vide ou répété dans un instantané : " + jour)
            vus.add(ident)
            n_lignes += 1
            if gare not in annuaire:
                non_reconnues.add(gare)
                refuses.add(ident)
            elif not annuaire[gare].codes:
                sans_code.add(gare)
                refuses.add(ident)
            else:
                attendus.add(ident)
        if not vus:
            raise ValueError("Extrait vide : " + jour)
        lots.append(vus)
        etablis.update(vus)
    if not lots or quotidien["jour"] != jour:
        raise ValueError("Journée incomplète ou décalée : " + jour)
    publies = set(quotidien["debut"]["equipements"])
    mouvements = []
    for horodatage, ident, uic, avant, apres in quotidien["changements"]:
        publies.add(ident)
        if (avant == "ABSENT") != (apres == "ABSENT"):
            mouvements.append(dict(date=jour, instant=horodatage, uuid=ident,
                                   code_uic=uic, avant=avant, apres=apres))
    variables = etablis - set.intersection(*lots)
    changements = {m["uuid"] for m in mouvements}
    bilan = dict(
        date=jour, extraits=len(lots), lignes_sncf=n_lignes, uuid_sncf=len(etablis),
        cles_absentes=len(non_reconnues), cles_sans_uic=len(sans_code),
        uuid_mixtes=len(attendus & refuses), ecartes=len(etablis-attendus),
        attendus=len(attendus), publies=len(publies),
        attendus_non_publies=len(attendus-publies), publies_non_attendus=len(publies-attendus),
        entrees=sum(m["avant"] == "ABSENT" for m in mouvements),
        sorties=sum(m["apres"] == "ABSENT" for m in mouvements),
        variables_sncf=len(variables), ecarts_mouvements=len(variables ^ changements))
    return bilan, mouvements, etablis-attendus, non_reconnues


def serie():
    jours, mouvements, exclus, gares = [], [], set(), set()
    for jour, sources in sorted(fichiers().items()):
        ann, = [s for s in sources if s["jeu"] == "annuaire"]
        hist, = [s for s in sources if s["jeu"] == "quotidien"]
        debut = datetime.fromisoformat(jour + "T00:00:00+01:00")  # novembre-décembre 2026 à Paris
        if datetime.fromisoformat(ann["collecte"]) >= debut:
            raise ValueError("Annuaire postérieur au début du jour : " + jour)
        annuaire = lire_annuaire(lecture(ann))
        if any(g.invalides for g in annuaire.values()):
            raise ValueError("Code UIC mal formé : " + jour)
        extraits = []
        for x in sources:
            if x["jeu"] in ("annuaire","quotidien"):
                continue
            instant = datetime.fromisoformat(x["collecte"])
            if not debut <= instant < debut + timedelta(days=1):
                raise ValueError("Extrait classé sous un autre jour : " + jour)
            b = lecture(x)
            if x["jeu"] == "horaire_csv":
                extraits.append([(r["Id_equipement"], r["Id_Gare"]) for r in csv_lire(b)])
            elif x["jeu"] == "horaire_json":
                extraits.append([(r["id"], r["gareid"]) for r in json.loads(b)])
            else:
                raise ValueError("Jeu inattendu : " + x["jeu"])
        bilan, evts, omissions, inconnues = analyser(jour, extraits, annuaire, json.loads(lecture(hist)))
        bilan["annuaire_utc"] = ann["collecte"]
        jours.append(bilan)
        mouvements.extend(evts)
        exclus |= omissions
        gares |= inconnues
    return jours, mouvements, exclus, gares


def csv_public(lignes):
    f = StringIO(newline="")
    sortie = csv.DictWriter(f, fieldnames=list(lignes[0]), delimiter=";", lineterminator="\r\n")
    sortie.writeheader()
    sortie.writerows(lignes)
    return f.getvalue().encode("utf-8-sig")


def verifier(ecrire=False):
    jours, mouvements, exclus, gares = serie()
    refs = csv_lire((R/"anciens_liens.csv").read_bytes())
    totaux = Counter()
    for r in jours:
        totaux.update({k:v for k,v in r.items() if isinstance(v,int)})
        if r["ecartes"] != 5 or r["cles_absentes"] != 3 or r["cles_sans_uic"] or r["uuid_mixtes"]:
            raise ValueError("Périmètre différent : " + r["date"])
        if r["attendus_non_publies"] or r["publies_non_attendus"] or r["ecarts_mouvements"]:
            raise ValueError("Divergence avec la règle ou les mouvements : " + r["date"])
    if exclus != {x["uuid"] for x in refs} or gares != {x["cle_horaire_decembre"] for x in refs}:
        raise ValueError("Les cinq appareils ou les trois clés ne sont pas ceux de la série")
    if len(jours)!=35 or any(totaux[k]!=v for k,v in {
        "lignes_sncf":348032, "extraits":135, "uuid_sncf":90260, "ecartes":175, "publies":90085,
        "entrees":36, "sorties":3, "variables_sncf":39
    }.items()):
        raise ValueError("Totaux différents")
    if len({r["uuid"] for r in mouvements})!=39 or len({r["date"] for r in mouvements})!=9:
        raise ValueError("Mouvements différents")
    for nom, donnees in (("perimetre.csv", jours), ("mouvements.csv", mouvements)):
        chemin = R/nom
        valeurs = csv_public(donnees)
        if ecrire:
            chemin.write_bytes(valeurs)
        elif chemin.read_bytes() != valeurs:
            raise ValueError("Table différente : " + nom)
    print("Gare et code UIC : 35/35 listes identiques après filtrage, 90 085 couples publiés.")
    print("36 entrées et 3 sorties dans les journaux, distinctes des 5 exclusions permanentes du lot.")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ecrire", action="store_true", help="Régénérer les deux tableaux de preuves")
    verifier(parser.parse_args().ecrire)
