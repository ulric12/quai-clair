"""Vérifie que la reprise d'un export d'équipements ne fait pas disparaître d'identifiants.

Hors ligne. Ne compare pas les états. Codes : 0 = aucune différence non documentée
détectée ; 1 = revue nécessaire ; 2 = entrée invalide ou comparaison impossible.
"""
import argparse
from dataclasses import dataclass
import csv
import io
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zlib
if __package__:
    from . import quai as q
else:
    import quai as q


ID = ("id_equipement", "equipement_id", "uuid", "id", "facilityref", "reference_siri")
GARE = ("id_gare", "gareid", "gare_uuid")
LIBELLE = ("libelle", "nom de l'équipement", "nom_equipement")
TYPES = {**{k.lower():k for k in q.TYPES},"ascenseur":"LiftEquipment",
         "escalier_mecanique":"EscalatorEquipment","trottoir_roulant":"TravelatorEquipment"}
COLONNES = ["uuid","ecart","type_a","type_b","gare_uuid_a","gare_uuid_b","libelle_a","libelle_b"]
NOTE = ("Présence d'un UUID dans le fichier, pas disponibilité de l'appareil. Un historique "
        "compte toute apparition, même une sortie. Les libellés, états, quais et positions ne "
        "sont pas comparés. Un écart peut résulter d'un changement légitime de périmètre.")
MAX_LIGNES = 200000


@dataclass(frozen=True)
class Entree:
    genre: str=""
    gare: str=""
    libelle: str=""
    hors_gare: bool=False


@dataclass
class Jeu:
    format: str
    elements: dict
    lignes: int
    historique: bool=False
    sha256: str=""

    def bilan(self):
        return dict(format=self.format,lignes=self.lignes,uuid=len(self.elements),
                    repetitions=self.lignes-len(self.elements),historique=self.historique,
                    types_renseignes=sum(bool(x.genre) for x in self.elements.values()),
                    gares_renseignees=sum(bool(x.gare) for x in self.elements.values()),
                    sha256=self.sha256)


def choisir(champs, noms, obligatoire=False):
    candidats=[k for k in noms if k in champs]
    if len(candidats)>1:
        raise ValueError(f"Colonnes ambiguës : {', '.join(candidats)}. Préciser la clé ou garder une seule colonne.")
    if not candidats and obligatoire:
        raise ValueError("Colonne d'identification absente : "+", ".join(noms))
    return candidats[0] if candidats else None


def champ(v):
    if v is None:
        return ""
    if not isinstance(v,str):
        raise ValueError("Identifiant ou champ descriptif non textuel")
    if len(v)>4096 or "\0" in v:
        raise ValueError("Champ invalide ou trop long")
    return v.strip()


def reference(v):
    s=champ(v)
    return q.appartenance(s) if ":" in s else (q.uuid(s),"")


def ajouter(table,i,x,hist):
    if i in table:
        if not hist:
            raise ValueError(f"Identifiant répété : {i} (historique non déclaré)")
        a=table[i]
        if (a.genre and x.genre and a.genre!=x.genre) or (a.gare and x.gare and a.gare!=x.gare):
            raise ValueError(f"Références incompatibles dans l'historique pour {i}")
        x=Entree(a.genre or x.genre,a.gare or x.gare,a.libelle or x.libelle)
    table[i]=x


def schema_horaire(indices,colonne):
    """Seuls les deux schémas horaires observés, avec ou sans la colonne de position."""
    for requis,pos in ((("id_equipement","id_gare","nom de l'équipement","localisation","etat de fonctionnement"),"position géographique"),
                       (("id","gareid","libelle","localisationdescriptive","etat_de_fonctionnement"),"position_geographique")):
        if colonne==requis[0] and indices in (set(requis),set(requis)|{pos}):
            return requis[-1]
    return None


def generique(rows,nom,cle=None,historique=False):
    indices=[]
    table={}
    etats={}
    repetes=set()
    n=0
    for n,r in enumerate(rows,1):
        if not isinstance(r,dict) or not r or None in r or n>MAX_LIGNES:
            raise ValueError(f"Ligne vide, mal formée ou limite dépassée au rang {n}")
        x={}
        for k,v in r.items():
            rep=champ(k).lower()
            if not rep:
                raise ValueError("Nom de colonne vide")
            q.inserer(x,rep,v)
        if n==1:
            indices=set(x)
            colonne=choisir(x,(champ(cle).lower(),) if cle else ID,True)
            gare=choisir(x,GARE)
            lib=choisir(x,LIBELLE)
            typ=choisir(x,("type","genre"))
            horaire=schema_horaire(indices,colonne)
            # Le format documenté des changements Train Nomade (une ligne par évènement).
            if nom=="CSV" and {"jour","donnees_du","gare_uic","equipement_id","avant","apres"}<=indices and colonne=="equipement_id":
                nom="CSV Train Nomade"
                historique=True
        if set(x)!=indices:
            raise ValueError(f"Colonnes hétérogènes au rang {n}")
        try:
            i,genre=reference(x[colonne])
            autre=champ(x.get(typ)).lower()
            if autre and autre not in TYPES and autre!="autre":
                raise ValueError("Type non pris en charge : "+autre[:72])
            t=TYPES.get(autre,"")
            if genre and t and genre!=t:
                raise ValueError("Type et référence incompatibles")
            code=champ(x.get(gare))
            hors=bool(horaire and code=="HORS_GARE")
            if hors:
                code=""
            elif code:
                code=q.uuid(code)
            fiche=Entree(genre or t,code,champ(x.get(lib)),hors)
            if horaire:
                # Contrôle des répétitions dans un seul instantané. Aucune valeur d’état
                # n'est choisie, comparée entre fichiers ni renvoyée avec les équipements.
                etat=x[horaire]
                etats[i]=etats.get(i,0)|(1 if etat=="OK" else 2 if etat=="KO" else 0)
                if i in table:
                    repetes.add(i)
                    continue
            ajouter(table,i,fiche,historique)
        except (ValueError,TypeError) as exc:
            raise ValueError(f"Enregistrement {n} : {exc}") from exc
    if not table:
        raise ValueError("Aucun équipement, comparaison impossible")
    if repetes:
        conflits=sum(etats[i]==3 for i in repetes)
        raise ValueError(f"Instantané refusé : {n} lignes, {len(table)} UUID distinct{'s' if len(table)>1 else ''}, "
                         f"{len(repetes)} répété{'s' if len(repetes)>1 else ''} "
                         f"dont {conflits} à la fois OK et KO. Exemple de doublon : {min(repetes)}. "
                         "Ne pas choisir une ligne arbitraire ni déclarer ce fichier comme historique.")
    if horaire and historique:
        raise ValueError("Schéma d’instantané horaire SNCF : retirer l’option historique.")
    return Jeu(nom,table,n,historique)


def unique(paires):
    resultat={}
    for k,v in paires:
        q.inserer(resultat,k,v)
    return resultat


def lire_csv(s,cle,historique):
    entete=s.split("\n",1)[0]
    sep=max((";",",","\t"),key=entete.count)
    reader=csv.reader(io.StringIO(s,newline=""),delimiter=sep,strict=True)
    noms=next(reader)
    if len(noms)!=len(set(noms)) or not noms or any(not k.strip() for k in noms):
        raise ValueError("En-têtes vides ou en double")
    def lignes():
        for valeurs in reader:
            if not valeurs:
                continue
            if len(valeurs)!=len(noms):
                raise ValueError(f"Nombre de champs inattendu à la ligne {reader.line_num}")
            yield dict(zip(noms,valeurs))
    try:
        return generique(lignes(),"CSV",cle,historique)
    except csv.Error as exc:
        raise ValueError(f"CSV illisible à la ligne {reader.line_num}") from exc


def quotidien(x):
    debut=x["debut"]["equipements"]
    if not isinstance(debut,dict) or not isinstance(x["changements"],list):
        raise ValueError("Historique quotidien invalide")
    table={}
    for k,v in debut.items():
        t=champ(v.get("type")).lower()
        if t and t not in TYPES and t!="autre":
            raise ValueError("Type Train Nomade non reconnu")
        ajouter(table,q.uuid(k),Entree(TYPES.get(t,""),"",champ(v.get("libelle"))),False)
    n=len(table)
    for ligne in x["changements"]:
        if not isinstance(ligne,list) or len(ligne)!=5:
            raise ValueError("Évènement quotidien invalide")
        ajouter(table,q.uuid(ligne[1]),Entree(),True)
        n+=1
    if not table or n>MAX_LIGNES:
        raise ValueError("Historique vide ou limite dépassée")
    return Jeu("JSON Train Nomade",table,n,True)


def lire(b,cle=None,historique=False):
    if not b or len(b)>q.MAX:
        raise ValueError("Taille de fichier non prise en charge")
    s=b.decode("utf-8-sig").strip("\r\n")
    if not s.strip() or "\0" in s:
        raise ValueError("Fichier vide ou non textuel")
    if s.lstrip().startswith("<"):
        if cle or historique:
            raise ValueError("Options de tableau incompatibles avec XML")
        if "<!DOCTYPE" in s or "<!ENTITY" in s:
            raise ValueError("Déclaration XML non prise en charge")
        racine=ET.fromstring(b).tag
        if racine==q.SN+"Siri":
            f=q.lire_siri(b,q.utc())
            tab={i:Entree(t) for i,(t,_) in f.etats.items()}
            a=Jeu("SIRI-FM",tab,len(tab))
        elif racine==q.NT+"PublicationDelivery":
            p=q.lire_plan(b)
            tab={i:Entree(v.genre,v.gare.id,v.nom) for i,v in p.appareils.items()}
            a=Jeu("NeTEx",tab,len(tab))
        else:
            raise ValueError("XML non reconnu")
    elif s.lstrip().startswith(("[","{")):
        x=json.loads(s,object_pairs_hook=unique)
        if isinstance(x,list):
            a=generique(x,"JSON",cle,historique)
        elif isinstance(x,dict) and x.get("serie")=="ascenseurs" and not cle:
            a=quotidien(x)
        else:
            raise ValueError("Tableau JSON complet ou historique Train Nomade requis, pas une page de résultats")
    else:
        a=lire_csv(s,cle,historique)
    a.sha256=q.empreinte(b)
    return a


def comparer(a,b):
    if not a.elements or not b.elements:
        raise ValueError("Deux inventaires non vides sont nécessaires")
    av,ap=a.elements,b.elements
    commun=av.keys() & ap.keys()
    details=[]
    nt=ng=mt=mg=mh=0
    for k in sorted(av.keys() | ap.keys()):
        x=av.get(k,Entree())
        y=ap.get(k,Entree())
        motifs=[]
        if k not in ap:
            motifs.append("absent_b")
        elif k not in av:
            motifs.append("seulement_b")
        else:
            if x.genre and y.genre:
                nt+=1
                if x.genre!=y.genre:
                    motifs.append("type_different")
                    mt+=1
            if x.gare and y.gare:
                ng+=1
                if x.gare!=y.gare:
                    motifs.append("gare_differente")
                    mg+=1
            elif (x.hors_gare and y.gare) or (y.hors_gare and x.gare):
                motifs.append("rattachement_modifie")
                mh+=1
        if motifs:
            details.append(dict(zip(COLONNES,(k,"|".join(motifs),x.genre,y.genre,x.gare,y.gare,x.libelle,y.libelle))))
    r=dict(a=a.bilan(),b=b.bilan(),communs=len(commun),absents_b=len(av)-len(commun),
           seulement_b=len(ap)-len(commun),types_comparables=nt,types_differents=mt,
           gares_comparables=ng,gares_differentes=mg,uuid_a_verifier=len(details),
           conclusion="a_verifier" if details else "aucun_ecart_detecte",limites=NOTE)
    if mh:
        r["rattachements_modifies"]=mh
    for cote,table in (("a",av),("b",ap)):
        nb=sum(x.hors_gare for x in table.values())
        if nb:
            r[cote]["hors_gare"]=nb
    return r,details


def lire_rejets(b):
    """Liste séparée de décisions explicites, jamais déduites d'un écart brut."""
    lecteur=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""),delimiter=";",strict=True)
    if lecteur.fieldnames!=["uuid","motif"]:
        raise ValueError("Le CSV de rejets doit commencer par uuid;motif (deux colonnes).")
    cles={}
    for r in lecteur:
        if None in r or len(cles)>=MAX_LIGNES:
            raise ValueError("Format des rejets invalide ou limite dépassée")
        k=q.uuid(champ(r["uuid"]))
        motif=champ(r["motif"])
        if not motif:
            raise ValueError(f"Motif vide pour {k}")
        q.inserer(cles,k,motif)
    return cles


def tracer(bilan,detail,rejets):
    """Vérifier A = B ⊔ rejets. Un justificatif textuel n'est pas validé sur le fond."""
    codes=lire_rejets(rejets)
    manquants={r["uuid"] for r in detail if r["ecart"]=="absent_b"}
    non_documentes=manquants-codes.keys()
    injustifies=codes.keys()-manquants
    traces=[dict(uuid=k,classe="non_documente" if k in non_documentes else
                 "rejet_inattendu" if k in injustifies else "motif_fourni",motif=codes.get(k,""))
            for k in sorted(manquants|codes.keys())]
    valide=not (non_documentes or injustifies or bilan["seulement_b"] or bilan["types_differents"]
                or bilan["gares_differentes"] or bilan.get("rattachements_modifies"))
    bilan["rejets"]=dict(fichier_sha256=q.empreinte(rejets),lignes=len(codes),
                          avec_motif=len(codes)-len(injustifies),non_documentes=len(non_documentes),
                          rejets_inattendus=len(injustifies),controle_satisfait=valide,
                          limite="Les motifs sont présents, pas validés. La liste A doit rester la source de référence.")
    if not valide:
        bilan["conclusion"]="a_verifier"
    elif manquants:
        bilan["conclusion"]="absences_documentees"
    return traces


def principal(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("a",type=Path,help="A : liste de référence")
    cli.add_argument("b",type=Path,help="B : liste à vérifier")
    for k in "ab":
        cli.add_argument("--cle-"+k,help="Nom explicite de la colonne d'identifiant pour un tableau")
        cli.add_argument("--historique-"+k,action="store_true",help="Tableau d'évènements : autoriser les répétitions compatibles")
    cli.add_argument("--sortie",type=Path,help="Nouveau dossier pour bilan.json et ecarts.csv")
    cli.add_argument("--rejets",type=Path,help="CSV séparé uuid;motif : vérifier A = B + rejets documentés, sans doublon")
    args=cli.parse_args(argv)
    cote="A"
    try:
        a=lire(q.local(args.a),args.cle_a,args.historique_a)
        cote="B"
        b=lire(q.local(args.b),args.cle_b,args.historique_b)
        cote="comparaison"
        res,detail=comparer(a,b)
        if args.rejets:
            cote="rejets"
            traces=tracer(res,detail,q.local(args.rejets))
        texte=json.dumps(res,ensure_ascii=False,indent=2)
        if args.sortie:
            cote="sortie"
            args.sortie.mkdir(parents=True,exist_ok=False)
            q.tableau(args.sortie/"ecarts.csv",detail,COLONNES)
            if args.rejets:
                q.tableau(args.sortie/"suivi.csv",traces,["uuid","classe","motif"])
            (args.sortie/"bilan.json").write_text(texte+"\n",encoding="utf-8")
        print(texte)
        return int(res["conclusion"]=="a_verifier")
    except (ValueError,OSError,EOFError,KeyError,IndexError,AttributeError,TypeError,
            RecursionError,ET.ParseError,csv.Error,zlib.error) as exc:
        print(f"Comparaison impossible ({cote}) : {str(exc)[:240]}",file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(principal())
