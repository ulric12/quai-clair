"""Conserver une ligne par équipement et isoler la relation gare–codes UIC.

Hors réseau. Entrée principale : SIRI-FM avec NeTEx, ou ancien export horaire.
Ne choisit jamais un code UIC parmi plusieurs, ne publie pas d'état de fonctionnement.
"""
import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
import io
import json
from pathlib import Path
import re
import sys
if __package__:
    from . import quai as q, integrite as it
else:
    import quai as q, integrite as it


@dataclass(frozen=True)
class Notice:
    nom: str
    codes: tuple
    invalides: int=0
    repetitions: int=0


def lire_annuaire(b):
    s=b.decode("utf-8-sig")
    if s.lstrip().startswith("["):
        records=json.loads(s,object_pairs_hook=it.unique)
        cles=("id","nom","codes_uic")
    else:
        tab=csv.DictReader(io.StringIO(s,newline=""),delimiter=";",strict=True)
        if not tab.fieldnames or len(tab.fieldnames)!=len(set(tab.fieldnames)):
            raise ValueError("En-tête de l'annuaire vide ou ambigu")
        records=tab
        cles=("Id_Gare","Nom_Gare","Code_UIC")
    gares={}
    for n,r in enumerate(records,1):
        if not isinstance(r,dict) or not all(k in r for k in cles) or None in r or n>it.MAX_LIGNES:
            raise ValueError(f"Colonnes de l'annuaire non reconnues au rang {n} : {cles}")
        i,nom,brut=(it.champ(r[k]) for k in cles)
        if not nom:
            raise ValueError("Nom de gare absent")
        codes=[x.strip() for x in brut.split(";")] if brut else []
        valides=[x for x in codes if re.fullmatch(r"[0-9]{8}",x)]
        q.inserer(gares,q.uuid(i),Notice(nom,tuple(sorted(set(valides))),len(codes)-len(valides),
                                          len(valides)-len(set(valides))))
    if not gares:
        raise ValueError("Annuaire vide")
    return gares


def indexer(gares):
    codes=defaultdict(set)
    for i,g in gares.items():
        for k in g.codes:
            codes[k].add(i)
    return codes


def decrire(gares,codes):
    return dict(gares=len(gares),sans_code=sum(not g.codes for g in gares.values()),
                un_code=sum(len(g.codes)==1 for g in gares.values()),
                plusieurs_codes=sum(len(g.codes)>1 for g in gares.values()),
                codes_distincts=len(codes),codes_partages=sum(len(v)>1 for v in codes.values()),
                relations=sum(len(g.codes) for g in gares.values()),
                valeurs_invalides=sum(g.invalides for g in gares.values()),
                codes_repetes_dans_fiche=sum(g.repetitions for g in gares.values()))


def simulation(lignes):
    volumes=[r["nb_codes"] for r in lignes]
    return dict(appareils=len(lignes),lignes_apres_eclatement=sum(volumes),
                appareils_retrouves=sum(x>0 for x in volumes),
                appareils_ecartes=volumes.count(0),appareils_repetes=sum(x>1 for x in volumes),
                lignes_supplementaires=sum(max(x-1,0) for x in volumes),
                gares_multicodes_equipees=len({r["gare_uuid"] for r in lignes if r["nb_codes"]>1}))


def rapprocher(gares,flux=None,plan=None,hist=None):
    if flux is not None and plan is None:
        raise ValueError("Le SIRI nécessite son inventaire NeTEx")
    if flux is None and hist is None:
        raise ValueError("Un SIRI ou un export horaire est nécessaire")
    if hist is not None and not all(x.gare for x in hist.elements.values()):
        raise ValueError("Chaque ligne horaire doit désigner sa gare par un UUID")
    codes=indexer(gares)
    ids=flux.etats.keys() if flux is not None else hist.elements.keys()
    if not ids:
        raise ValueError("Liste de référence vide")
    lignes=[]
    rejets=[]
    for i in sorted(ids):
        a=plan.appareils.get(i) if plan is not None else None
        h=hist.elements.get(i) if hist is not None else None
        motif=[]
        tags=[]
        np=a.gare.id if a else ""
        nh=h.gare if h else ""
        typ=flux.etats[i][0] if flux else a.genre if a else h.genre
        if plan is not None and not a:
            motif.append("sans_fiche_netex")
        if hist is not None and not h:
            tags.append("absent_horaire")
        if a and a.genre!=typ:
            motif.append("type_different")
        if h and h.genre and typ and h.genre!=typ:
            motif.append("type_horaire_different")
        if np and nh and np!=nh:
            motif.append("conflit_gare")
        # Si le nouveau fichier est demandé, une fiche manquante n'est pas réparée par l'ancien.
        ident=np if plan is not None else nh
        g=gares.get(ident)
        if not g and ident:
            motif.append("gare_hors_annuaire")
        if not np and nh and plan is not None and nh not in gares:
            tags.append("gare_horaire_hors_annuaire")
        if g:
            if not g.codes:
                motif.append("sans_code")
            if g.invalides:
                motif.append("code_invalide")
            if g.repetitions:
                tags.append("code_repete_dans_fiche")
            if len(g.codes)>1:
                tags.append("plusieurs_codes")
            if any(len(codes[k])>1 for k in g.codes):
                tags.append("code_partage_entre_gares")
        accepte=bool(ident and g and not motif)
        ligne=dict(uuid=i,genre=typ,libelle=a.nom if a else h.libelle if h else "",
                   gare_uuid_netex=np,gare_uuid_horaire=nh,
                   gare_uuid=ident if accepte else "",gare=g.nom if accepte else "",
                   nb_codes=len(g.codes) if accepte else 0,
                   decision="RATTACHE_A_LA_GARE" if accepte else "A_VERIFIER",
                   motifs="|".join(motif),remarques="|".join(tags))
        lignes.append(ligne)
        if not accepte:
            rejets.append(ligne)
    extra=[]
    pids=plan.appareils.keys() if plan else set()
    hids=hist.elements.keys() if hist else set()
    for i in sorted((pids|hids)-ids):
        extra.append(dict(uuid=i,netex=int(i in pids),horaire=int(i in hids)))
    if len(lignes)!=len(ids) or {r["uuid"] for r in lignes}!=set(ids):
        raise ValueError("Identifiants modifiés par la jointure")
    relations=[dict(gare_uuid=i,nom=gares[i].nom,code_uic=v,gares_par_code=len(codes[v]),
                    codes_par_gare=len(gares[i].codes)) for i in sorted(gares) for v in gares[i].codes]
    totaux=dict(annuaire=decrire(gares,codes),source_principale="SIRI" if flux else "horaire",
                toutes_familles=simulation(lignes),appareils_en_sortie=len(lignes),
                sans_rattachement=len(rejets),hors_source_principale=len(extra),
                motifs=dict(sorted(Counter(m for r in rejets for m in r["motifs"].split("|") if m).items())),
                remarques=dict(sorted(Counter(m for r in lignes for m in r["remarques"].split("|") if m).items())),
                ascenseurs=simulation([r for r in lignes if r["genre"]=="LiftEquipment"]) if flux else None)
    if plan:
        totaux.update(gares_plan_sans_annuaire=len(plan.gares.keys()-gares.keys()),
                      gares_avec_equipement_plan_sans_annuaire=len({a.gare.id for a in plan.appareils.values()}-gares.keys()))
    return totaux,lignes,relations,rejets,extra


def traiter(annuaire,siri=None,netex=None,horaire=None):
    gares=lire_annuaire(annuaire)
    flux=q.lire_siri(siri,q.utc()) if siri is not None else None
    plan=q.lire_plan(netex) if netex is not None else None
    hist=it.lire(horaire) if horaire is not None else None
    if hist and (hist.historique or hist.format not in {"JSON","CSV"}):
        raise ValueError("Un instantané horaire est attendu")
    res=rapprocher(gares,flux,plan,hist)
    res[0].update(sha256={k:q.empreinte(v) for k,v in (("annuaire",annuaire),("siri",siri),("netex",netex),
                                                       ("horaire",horaire)) if v is not None},
                  publication_siri=flux.publication.isoformat() if flux else None,
                  publication_netex=plan.publication.isoformat() if plan else None,
                  sources=q.MENTION,
                  note="Granularité : un appareil par UUID ; les codes désignent la gare et non l'emplacement. Aucun état de voyage.")
    return res


def ecrire(dest,resultat):
    t,lignes,relations,rejets,extra=resultat
    dest.mkdir(parents=True,exist_ok=False)
    q.tableau(dest/"appareils.csv",lignes)
    q.tableau(dest/"gares_codes.csv",relations,["gare_uuid","nom","code_uic","gares_par_code","codes_par_gare"])
    q.tableau(dest/"a_verifier.csv",rejets,list(lignes[0]))
    q.tableau(dest/"hors_source_principale.csv",extra,["uuid","netex","horaire"])
    (dest/"bilan.json").write_text(json.dumps(t,ensure_ascii=False,indent=2),encoding="utf-8")


def principal(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--annuaire",type=Path,required=True,help="Gares de voyageurs SNCF, JSON ou CSV")
    cli.add_argument("--siri",type=Path,help="États SIRI-FM (liste principale, sans diffusion des états)")
    cli.add_argument("--netex",type=Path,help="Inventaire NeTEx (nécessaire avec SIRI)")
    cli.add_argument("--horaire",type=Path,help="Instantané horaire SNCF, JSON ou CSV")
    cli.add_argument("--sortie",type=Path,required=True,help="Nouveau dossier")
    cli.add_argument("--strict",action="store_true",help="Retour 1 si un écart requiert une vérification")
    args=cli.parse_args(argv)
    try:
        res=traiter(**{k:q.local(getattr(args,k)) for k in ("annuaire","siri","netex","horaire") if getattr(args,k)})
        ecrire(args.sortie,res)
    except (ValueError,OSError,EOFError,KeyError,AttributeError,TypeError,RecursionError,csv.Error) as exc:
        print("Rapprochement impossible :",str(exc)[:300],file=sys.stderr)
        return 2
    t=res[0]
    print(json.dumps(t,ensure_ascii=False,indent=2))
    if args.strict:
        return int(bool(t["sans_rattachement"] or t["hors_source_principale"] or t["annuaire"]["codes_partages"]
                        or t["annuaire"]["valeurs_invalides"] or t["annuaire"]["codes_repetes_dans_fiche"]
                        or t["remarques"].get("absent_horaire")))
    return 0


if __name__=="__main__":
    raise SystemExit(principal())
