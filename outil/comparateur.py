"""Assemble COMPARER.html à partir du cas public du 27 décembre 2026."""
from pathlib import Path
from html import escape
import argparse
import base64
import csv
import json

if __package__:
    from . import integrite as it
else:
    import integrite as it

ICI=Path(__file__).resolve().parent
BASE=ICI.parent
DATE="2026-12-27"
EXTRAIT="2026-12-27T12:11:33.161608+00:00"
A="https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/83655/83655.20261227.121133.161608.json"
B="https://api.trainnomade.fr/donnees/v1/ascenseurs/2026-12-27.csv"
PLAN="https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/83968/83968.20261228.001335.296537.netex"


def catalogue():
    return json.loads((BASE/"donnees/cas.json").read_text(encoding="utf-8"))


def fichier(cle):
    return BASE/"donnees"/(catalogue()[cle]["sha256"]+".gz")


def origine():
    c=catalogue()
    return fichier("d1"),fichier("d2"),c["d1"]["sha256"],c["d2"]["sha256"]


def exemple():
    x,y,sha,shb=origine()
    a=it.lire(it.q.local(x))
    b=it.lire(it.q.local(y))
    if (a.sha256,b.sha256)!=(sha,shb):
        raise ValueError("Origine incertaine de l'exemple")
    r,details=it.comparer(a,b)
    with (BASE/"docs/preuves/sans_fiche.csv").open("r",encoding="utf-8-sig",newline="") as src:
        cibles={v["uuid"] for v in csv.DictReader(src,delimiter=";")}
    if not (a.lignes==2583 and b.lignes==3047 and r["communs"]==2578 and
            {d["uuid"] for d in details}==cibles and r["absents_b"]==len(details)==5):
        raise ValueError("Le résultat de l'exemple a changé")
    return dict(compte=r,details=details,
                noms=dict(a="Export SNCF du 27/12 à 12 h 11 UTC",b="Train Nomade, journée du 27/12"),
                sources=[A,B],attribution=[it.q.MENTION,"Ascenseurs des gares : Train Nomade, d'après l'état de fonctionnement des équipements publié par la SNCF · ODbL 1.0"])


def cote(k,title):
    u=k.upper()
    return f"""<fieldset id="zone{k}">
<legend><span><b>{u}</b>{title}</span></legend>
<div class="drop"><p><span id="nom{k}"></span><small id="sous{k}"></small></p>
<label class="pick">Choisir<input id="f{k}" type="file" aria-label="Choisir le fichier {u}" aria-describedby="nom{k} sous{k}"></label></div>
<details class="options" id="options{k}"><summary>Options du tableau {u}</summary>
<label>Colonne de l’identifiant<input type="text" id="cle{k}" placeholder="Détection automatique" autocomplete="off"></label>
<label><input id="hist{k}" type="checkbox"> Historique : autoriser les répétitions</label></details>
</fieldset>"""


def cas_archives():
    exemples=catalogue()
    del exemples["a2json"]
    for k,x in exemples.items():
        f=fichier(k)
        if it.q.empreinte(it.q.local(f))!=x["sha256"]:
            raise ValueError("Origine incertaine : "+k)
        x["donnees"]=base64.b64encode(f.read_bytes()).decode("ascii")
    return exemples


def rendre(ex):
    def texte(n):
        return (ICI/n).read_text(encoding="utf-8")
    page=texte("comparateur.html")
    for cle,val in dict(STYLE=texte("comparateur.css"),
                        COTES=cote("a","Fichier de référence")+cote("b","Fichier à contrôler"),
                        SOURCE_A=escape(A),SOURCE_B=escape(B),NETEX=escape(PLAN),
                        ARCHIVES=json.dumps(cas_archives(),ensure_ascii=False,separators=(",",":")).replace("<","\\u003c"),
                        PRESENCE=texte("presence.js"),CONTROLE=texte("comparateur.js"),
                        EXEMPLE=json.dumps(ex,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")).items():
        balise="__"+cle+"__"
        if page.count(balise)!=1:
            raise ValueError("Balise de modèle manquante ou répétée")
        page=page.replace(balise,val)
    return page


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--sortie",required=True,type=Path,help="Nouveau fichier HTML")
    args=cli.parse_args()
    html=rendre(exemple())
    with args.sortie.open("x",encoding="utf-8",newline="\n") as f:
        f.write(html)
