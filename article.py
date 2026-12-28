"""Reconstruit les deux versions de l'article, sans connexion."""
from pathlib import Path
P=Path(__file__).resolve().parent
V=P/"docs/preuves"
def ecrire(nom,s):
    (P/nom).write_bytes(s.encode("utf-8"))

import csv, json
from html import escape as esc
from datetime import datetime,timedelta
def table(n):
    with (V/(n+".csv")).open(encoding="utf-8-sig",newline="") as src:
        return list(csv.DictReader(src,delimiter=";"))
heures=table("sources")
couverture={r["date"]:r for r in table("perimetre")}
series={}
for x in table("jours"):
    j=x["date"]
    subs=[r for r in heures if r["date"]==j]
    h=sorted([[r["collecte"][11:16]+" "+r["source"].split(".")[-1].upper(),r["source"]] for r in subs if r["jeu"].startswith("horaire")])
    q,=[r["source"] for r in subs if r["jeu"]=="quotidien"]
    c=couverture[j]
    ann,=[r["source"] for r in subs if r["jeu"]=="annuaire"]
    series[j]=dict(ann=ann,att=int(c["attendus"]),reste=int(c["attendus_non_publies"])+int(c["publies_non_attendus"]),
                   entrees=int(c["entrees"]),sorties=int(c["sorties"]),a=int(x["union_sncf"]),b=int(x["quotidien_union"]),n=int(x["releves"]),h=h,q=q)
trace=table("plans")
preuves=table("anciens_liens")
info=json.loads((P/"donnees/cas.json").read_text(encoding="utf-8"))
u="b059d023-ffea-4458-b909-289119e0c349"
sncf="https://ressources.data.sncf.com/explore/dataset/etat-fonctionnement-elevatique-gare/"
nouveau="https://ressources.data.sncf.com/explore/dataset/accessibilite_gares/"
gare="https://ressources.data.sncf.com/explore/dataset/gares-de-voyageurs/"
tn="https://trainnomade.fr/donnees/ascenseurs-gares/"
pan="https://transport.data.gouv.fr/datasets/1358/resources_history_csv"
arr='<svg viewBox="0 0 24 20" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M1 10H22M14 2L22 10L14 18"/></svg>'
dernier=series["2026-12-27"]
def lien(url,s,cl=""):
    return '<a '+('class="'+cl+'" ' if cl else '')+'href="'+esc(url)+'">'+s+'</a>'
def ligne(n,a,b):
    return f'<div class="line tiny"><span>{n:02d} / {a}</span><span>{b}</span></div>'
def ecrire_page(lang):
    fr=lang=="fr"
    t=lambda a,b:a if fr else b
    action=lambda url,s:lien(url,s+arr,"action")
    jump=lambda url,s:lien(url,s+" "+arr,"jump")
    mois={11:t("novembre","November"),12:t("décembre","December")}
    def date(j):
        d=datetime.fromisoformat(j[:10]);m=mois[d.month]
        return f"{d.day} {m} 2026"
    def calendrier():
        s=""
        for i in range(36):
            d=datetime(2026,11,22)+timedelta(days=i)
            j=d.date().isoformat()
            if i in (0,9):
                if i: s+="</div>"
                s+=f'<h3>{mois[d.month].capitalize()} <span class="tiny">2026</span></h3><div class="days">'
            z=series.get(j)
            nh=len(z["h"]) if z else 0
            description=date(j)+" · "+(str(nh)+t(" extraits SNCF"," SNCF snapshots") if z else t("fichier quotidien absent","no daily file"))
            s+=f'<button type="button" class="{"" if z else "blank"}" title="{description}" aria-label="{description}" aria-pressed="{str(i==35).lower()}" data-jour="{j}" data-titre="{date(j)}">{d.day:02d}<span aria-hidden="true" class="punches">{"<i></i>"*nh if z else "–"}</span></button>'
        return s+"</div>"
    def dossier(prefix):
        r,=[y for y in preuves if y["uuid"].startswith(prefix)]
        x=[v for v in trace if v["uuid"]==r["uuid"]]
        n=sum(int(v["present"]) for v in x)
        assert len(x)==31 and int(r["versions_avec_fiche"])==n
        pic="".join('<i title="'+z["publication"][:10]+'" class="'+("hit" if z["present"]=="1" else "miss")+'"></i>' for z in x)
        d=datetime.fromisoformat(r["derniere_publication"])
        lab=t(r["nom_decembre"],{"b059":"3088 · Track 2","4762":"3089 · Track 1","206d":"Underpass / Tracks 2 & A","754d":"Underpass / Track 1","f826":"Track A / Entrance"}[prefix])
        der=t("Dernière fiche","Last seen")
        nb=t(f"Présent dans {n} inventaires sur 31",f"Found in {n} of 31 inventories")
        return f'''<div class="record">
<div class="unit">{esc(lab)}<small><code title="{r['uuid']}">{prefix}{r['uuid'][4:8]}…</code></small></div>
<div>{esc(r["derniere_gare_netex"])}<small>{der} : {lien(r['archive_avec_fiche'],d.strftime("%d/%m"))}</small></div>
<div class="trackbox"><div class="track" aria-hidden="true">{pic}</div><span aria-label="{nb}">{n} / 31</span></div>
<a class="jump" aria-label="{t("Fiche","Record")} {prefix}{r['uuid'][4:8]}" href="atelier.html#fiche-{r['uuid']}">{t("Fiche","Record")}</a></div>'''
    titre=t("Où est passé le 3088 ?","Where’s lift 3088?")
    doc=f'''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta name="description" content="{t("Cinq ascenseurs, 35 fichiers quotidiens. Une enquête sur les identifiants des équipements en gare et deux outils à utiliser hors ligne.","Five lifts, 35 daily files. A case study in railway equipment identifiers, with two offline tools.")}">
<title>{titre} — QuaiClair nº 01</title>
<meta property="og:type" content="article">
<meta property="og:image" content="https://ulric12.github.io/quai-clair/cabine.png">
<meta property="og:image:alt" content="{t("Coupe schématique de l’ascenseur 3088","Cutaway drawing of lift 3088")}">
<meta property="og:url" content="https://ulric12.github.io/quai-clair/{t("","en.html")}">
<meta property="og:title" content="{titre} — QuaiClair">
<meta property="og:description" content="{t("Cinq ascenseurs écartés pour trois clés de gare. Rejouez le contrôle sur 35 journées.","Five lifts, three station keys. Replay the inventory check across 35 days.")}">
<link rel="alternate" href="{t("en","index")}.html" hreflang="{t("en","fr")}">
<link rel="icon" href="sceau.svg" type="image/svg+xml">
<link rel="stylesheet" href="feuille.css">
<script src="registre.js" defer></script>
</head>
<body id="haut">
<a href="#debut" class="saut">{t("Aller à l’article","Skip to article")}</a>
<header><a class="brand" href="#haut"><img src="sceau.svg" width="42" height="42" alt="">QuaiClair</a>
<nav aria-label="{t("Rubriques","Navigation")}">
<a class="wide" href="#registre">{t("Les 35 jours","The 35 days")}</a>
<a href="comparer.html" hreflang="fr">{t("Comparer","Compare")}</a>
<a href="atelier.html" hreflang="fr">{t("Atelier","Review")}</a>
<a class="stamp" lang="{t("en","fr")}" href="{t("en","index")}.html" aria-label="{t("English","Français")}">{t("EN","FR")}</a>
</nav></header>
<main id="debut">
<article>
<section class="hero">
<div><div class="ticket">{t("Feuille de contrôle nº 01","Inspection sheet no. 01")} &nbsp; / &nbsp; 28.12.26</div>
<h1>{t("Où est passé<br>le <span>3088</span> ?","Where’s<br>lift <span>3088</span>?")}</h1>
<p class="lead">{t("Dimanche 27 décembre. Quatre fois, les fichiers de la SNCF indiquent «&nbsp;KO&nbsp;» pour l’ascenseur 3088. Dans l’historique de Train Nomade, aucune ligne. Pour comprendre pourquoi, il faut chercher sa gare.","Sunday, 27 December. Four SNCF files list lift 3088 as “KO”. In Train Nomade’s daily file there’s no row for it. To find out why, look up its station.")}</p>
<div class="nav">{action("comparer.html#dec",t("Refaire le calcul","Run the check"))}{jump("quai-clair-01.pdf",t("Lire l’étude (PDF)","Study (PDF, FR)"))}</div>
{"" if fr else '<p class="small" style="margin-top:14px">The two offline tools are in French.</p>'}
</div>
<figure><img alt="{t("Dessin en coupe d’un ascenseur de quai portant le numéro 3088.","Cutaway drawing of a platform lift numbered 3088.")}" width="640" height="532" src="3088.svg">
<figcaption><span>FIG. 01 &nbsp; / &nbsp; ASC.PMR 3088</span><span>{t("Croquis de principe, hors échelle","Schematic, not to scale")}</span></figcaption></figure>
</section>
<section class="slab">
{ligne(1,t("La ligne manquante","The missing row"),t("27 décembre 2026 · UTC","27 December 2026 · UTC"))}
<div class="split"><div><h2>{t("Le 3088 a un état. Sa gare est introuvable.","The lift ID checks out. The station key doesn’t.")}</h2>
<p>{t("Deux clés figurent dans le fichier SNCF. L’une identifie l’ascenseur, c’est son <b>UUID</b>. L’autre désigne sa gare. Pour le 3088, cette seconde clé ne renvoie à aucune ligne de l’annuaire consulté.","The SNCF file has two keys. One is the lift’s unique ID, its <b>UUID</b>. The other identifies the station. For lift 3088, that second key has no match in the directory we checked.")}</p>
<p>{t("Train Nomade ne retient un équipement que si sa gare figure dans l’annuaire avec un code ferroviaire <b>UIC</b>. Si le lien manque toute la journée, l’équipement n’a pas de ligne, pas même une ligne «&nbsp;ABSENT&nbsp;».","Train Nomade includes equipment only when the directory lists its station with a railway code (<b>UIC</b>). If that link is missing all day, the equipment has no row, not even one marked “ABSENT”.")}</p></div>
<div class="clip">
<h3>ASC.PMR 3088 Voie 2</h3><code>{u}</code>
<ul class="reads">{"".join("<li>"+lien(url,heure[:5]+"<b>KO</b>")+"</li>" for heure,url in dernier["h"])}</ul>
<div class="empty">{lien(dernier["q"],"Train Nomade · JSON")} <strong>{t("UUID absent","UUID absent")}</strong></div>
<p class="small">{t("Les heures sont celles de l’archivage des fichiers SNCF. Les liens ouvrent les sources. « KO » est la valeur publiée, pas un constat sur le quai.","Times are archival timestamps for the SNCF files. Links open the sources. “KO” is a published value, not an on-site observation.")}</p>
<div class="sourcebar">{lien("atelier.html#fiche-"+u,t("Fiche du 3088 ↗","Review lift 3088 ↗"))}{lien(tn,t("La règle de Train Nomade · « Limites »","Train Nomade’s rule · “Limites” (FR)"))}</div>
</div></div></section>
<section class="slab" id="registre">
{ligne(2,t("Le registre","Daily log"),t("22 novembre — 27 décembre","22 November — 27 December"))}
<h2>{t("Les cinq mêmes, 35 fois.","The same five, 35 times.")}</h2>
<div class="twins"><div><p>{t("Pour chaque journée, réunissons les identifiants des extraits SNCF. En face, prenons tous ceux que cite Train Nomade, y compris les équipements qui entrent ou sortent en cours de journée.","For each local day, take the union of IDs in the SNCF snapshots. Compare it with every ID mentioned by Train Nomade, including entries and exits during the day.")}</p></div>
<div><p>{t("Le nombre d’équipements varie. La différence, elle, tient toujours sur les mêmes cinq lignes, dont le 3088. Aucun identifiant ne fait le trajet inverse. <b>Choisissez une date.</b>","Inventory sizes change. The difference is always the same five IDs, including lift 3088. No ID appears only on the other side. <b>Pick a day.</b>")}</p></div></div>
<div class="band">
<div class="dates" role="group" aria-label="{t("Choisir une journée","Choose a day")}">{calendrier()}
<p class="small">{t("Un point par extrait SNCF. Case hachurée : aucun fichier quotidien au catalogue archivé. Jours de Paris (UTC+1).","One dot per SNCF snapshot. Hatched: no daily file in the archived catalogue. Paris days (UTC+1).")}</p>
<noscript>{lien("preuves/jours.csv",t("Sans JavaScript : ouvrir les 35 résultats","Without JavaScript: open all 35 results"))}</noscript>
</div>
<div class="result" id="affiche" aria-live="polite" aria-atomic="true">
<h3>27 {mois[12]} 2026</h3>
<div id="manquant" hidden><p>{t("Le catalogue conservé le 28 décembre saute du 5 au 7. Aucune comparaison pour le 6. Surtout, n’inscrivons pas zéro dans cette case.","The catalogue saved on 28 December jumps from the 5th to the 7th. There is no comparison for the 6th. In particular, do not enter zero here.")}</p></div>
<div id="jour">
<p class="small" id="effectif">{t("4 extraits SNCF · 23 relevés déclarés dans le fichier quotidien","4 SNCF snapshots · 23 readings reported in the daily file")}</p>
<div class="nums"><div><span id="totalA">2 583</span><small>SNCF</small></div><i>−</i><div><span id="totalB">2 578</span><small>Train Nomade</small></div><i>=</i><div><span id="difference">5</span><small>{t("écart","gap")}</small></div></div>
<p class="corrige" id="apres">{t("Après filtrage : 2 578 UUID attendus. Écart : 0.","After filtering: 2,578 IDs expected. Difference: 0.")}</p>
<p class="small" id="passages"></p>
<div class="tiny">{t("Sources · heures UTC","Sources · UTC")}</div>
<div id="fichiers" class="pieces"></div></div></div>
</div>
<div class="twins bilan">
<div><h3>{t("Après le filtre, les listes coïncident.","After filtering, the lists match.")}</h3>
<p>{t("Nous avons repris les 135 extraits, en utilisant le dernier annuaire archivé avant chaque journée. Les cinq ascenseurs renvoient à <b>trois clés de gare introuvables</b>. Une fois ces cinq UUID écartés, chaque liste correspond exactement au fichier de la journée, dans les deux sens.","We checked all 135 snapshots against the latest directory archived before each day. The five lifts point to <b>three missing station keys</b>. After filtering, both lists contain exactly the same IDs on each of the 35 days.")}</p></div>
<div><h3>{t("Alors, que veut dire « ABSENT » ?","What does “ABSENT” mean, then?")}</h3>
<p>{t("Une entrée ou une sortie en cours de journée laisse une trace. Nous en comptons 39 : 36 entrées et 3 sorties. Train Nomade précise aussi qu’une gare identifiée plus tard ne fait pas réapparaître les lignes des jours passés.","An entry or exit during the day leaves a record. We counted 36 entries and 3 exits. Train Nomade also explains that when a station is identified later, earlier days are not backfilled.")}</p>
<button type="button" class="extrait" id="montrer24" hidden>{t("Voir les 26 entrées du 24 novembre ↑","See 26 entries on 24 November ↑")}</button></div>
</div>
<p class="small reserve">{t("Les instants de consultation des annuaires peuvent différer. Nos extraits sont espacés de plusieurs heures et seuls 23 fichiers quotidiens déclarent 24 relevés. Un accord sur les listes ne valide ni les horaires ni les états des appareils.","Directory retrieval times can differ. The snapshots are hours apart and only 23 daily files report 24 readings. Matching IDs do not validate times or equipment status.")}</p>
<div class="sourcebar">{lien("preuves/perimetre.csv",t("Contrôle des 35 jours · CSV","35-day check · CSV"))}{lien("preuves/mouvements.csv",t("39 mouvements · CSV","39 transitions · CSV"))}{lien("preuves/jours.csv",t("Comptages bruts · CSV","Raw counts · CSV"))}{lien("preuves/cas.csv",t("Écarts par UUID · CSV","Differences by ID · CSV"))}{lien("preuves/sources.csv",t("Sources · CSV","Sources · CSV"))}</div>
</section>
<section id="fiches" class="slab">
{ligne(3,t("Les anciennes fiches","Historical records"),t("31 inventaires NeTEx · mars — octobre","31 NeTEx inventories · March — October"))}
<h2>{t("Le 3088 avait une gare.","Lift 3088 had a station.")}</h2>
<div class="twins">
<p>{t("Dans l’inventaire SNCF produit le 4 octobre, la fiche du 3088 se trouve sous le nom de Saint-Germain-en-Laye Bel-Air – Fourqueux. Dans celui du 11, elle manque. Son voisin, le 3089, avait déjà disparu puis reparu.","On 4 October, the SNCF inventory filed 3088 under Saint-Germain-en-Laye Bel-Air – Fourqueux. In the 11 October file it was missing. Its neighbour 3089 had already disappeared once and returned.")}</p>
<aside class="note">{t("<b>Pourquoi ne pas recopier le dernier nom connu ?</b> À Cagnes-sur-Mer, deux ascenseurs ont gardé leur UUID alors que la clé de gare a changé. L’ancienne fiche est une pièce à montrer, pas une correction.","<b>Why not copy the last known station?</b> At Cagnes-sur-Mer, two lifts kept their equipment IDs while the station key changed. An old record is evidence to discuss, not a correction.")}</aside>
</div>
<div class="records">
<div class="head tiny"><span>{t("Équipement · UUID","Equipment · UUID")}</span><span>{t("Gare historique","Historical station")}</span><span>{t("24 mars → 11 oct.","24 March → 11 Oct.")}</span><span></span></div>
{"".join(dossier(p) for p in ("b059","4762","206d","754d","f826"))}
</div>
<p class="small">{t("Un trait par version, par ordre de publication, sans échelle de temps. Bleu : fiche présente. Gris : fiche absente. La seule fiche de Nice porte le statut XML « other ». Les dates ouvrent les anciens inventaires, pas un itinéraire.","One mark per version in publication order, not elapsed time. Blue means present. Grey means absent. The only Nice record has XML status “other”. Dates open historical inventories, not directions.")}</p>
<div class="sourcebar">{lien("preuves/anciens_liens.csv",t("UUID complets · CSV","Full IDs · CSV"))}{lien("preuves/plans.csv",t("155 vérifications · CSV","155 checks · CSV"))}{lien("preuves/archives.csv",t("31 versions · CSV","31 versions · CSV"))}</div>
</section>
<section class="slab">
{ligne(4,t("Le banc d’essai","Test bench"),t("Deux contrôles à refaire","Two checks to repeat"))}
<h2>{t("Compter les lignes ne suffit pas.","A row count can fool you.")}</h2>
<div class="compare">
<article><div class="tiny">{t("15 juin / à six heures d’écart","15 June / six hours apart")}</div>
<div class="big">2 648 → 2 648</div>
<h3>{t("Mêmes appareils, autres gares ?","Same IDs, different stations?")}</h3>
<p>{t("Les 2 648 identifiants sont identiques. Mais 16 valeurs de gare changent. Quatorze quittent la catégorie HORS_GARE. Deux passent d’une clé de gare à une autre : nos deux ascenseurs de Cagnes.","All 2,648 IDs match. Yet 16 station values change: 14 leave the HORS_GARE category, while two switch from one station key to another. Those are the two Cagnes lifts.")}</p>
{jump("comparer.html#juin",t("Voir les 16 lignes","Inspect all 16 rows"))}</article>
<article><div class="tiny">{t("7 août / matin, midi, soir","7 August / morning, noon, evening")}</div>
<div class="big">2 645 → 1 503 → 2 645</div>
<h3>{t("Le trou de midi","The hole at noon")}</h3>
<p>{t("Entre matin et soir, aucun écart de liste. À midi, 1 142 identifiants manquent et cinq autres ont chacun deux lignes, « OK » et « KO ». Ce ne sont pas les cinq de décembre. Garder la dernière ligne donnerait au tri le pouvoir de choisir l’état.","Morning and evening have identical ID sets. At noon 1,142 are missing. Five other IDs each appear as both “OK” and “KO”. They are not the December five. Keeping the last row would let sort order decide the status.")}</p>
{jump("comparer.html#midi",t("Voir le refus à midi","See the rejected file"))}{jump("comparer.html#soir",t("Matin / soir","Morning / evening"))}</article>
</div></section>
<section class="slab">
{ligne(5,t("Le geste utile","A practical check"),t("Avant publication","Before publishing"))}
<div class="split"><div><h2>{t("Conserver la trace<br>du tri.","Keep a record<br>of what you filter.")}</h2>
{action("comparer.html",t("Tester mes fichiers","Check my own files"))}</div>
<div>
<p>{t("Comparez les UUID avant et après chaque transformation. Si la gare est introuvable, gardez l’équipement dans une liste à vérifier avec sa clé d’origine, sa source et sa date. Si l’exclusion est voulue, écrivez pourquoi.","Compare IDs before and after each transformation. If a station cannot be resolved, keep the equipment in a review list with its original key, source and date. If an exclusion is intentional, say why.")}</p>
<p>{t("Le filtre explique l’absence du 3088 dans cet historique. Il reste une question pour le producteur des données SNCF : quelle clé utiliser aujourd’hui pour rattacher l’appareil à une gare ? Les archives ne permettent pas de la choisir.","The filter explains why lift 3088 is missing from this history. A question remains for the source data provider: which station key, if any, should be used now? The archives alone cannot tell us.")}</p>
<p class="small">{t("Les deux outils fonctionnent dans l’onglet. Vos fichiers ne sont pas envoyés. Les exemples sont datés, sans actualisation. Pour préparer un trajet, consultez le transporteur.","Both tools run locally in the browser. Your files are not uploaded. Examples are frozen snapshots. For journey planning, check with the operator.")}</p>
</div></div></section>
</article></main>
<footer id="sources">
{ligne(6,t("Colophon","Colophon"),t("Étude indépendante","Independent study"))}
<div class="twins"><div><p>{t("SNCF Gares &amp; Connexions, SNCF Open Data","SNCF Gares &amp; Connexions, SNCF Open Data")} · {lien(sncf,t("états horaires","hourly status"))} · {lien(nouveau,"NeTEx / SIRI-FM")} · {lien(gare,t("gares","stations"))} · {lien(pan,t("archives du Point d’accès national","French National Access Point archives"))}.</p>
<p>Ascenseurs des gares : {lien(tn,"Train Nomade")}, d’après l’état de fonctionnement des équipements publié par la SNCF. {t("Atelier","Review tool")} : © {lien("https://www.openstreetmap.org/copyright","OpenStreetMap contributors")}.</p></div>
<div><p>{t("Données","Data")} : {lien("https://opendatacommons.org/licenses/odbl/1-0/","ODbL 1.0")}. {t("Texte et dessin","Text and drawing")} : QuaiClair, {lien("https://creativecommons.org/licenses/by/4.0/","CC BY 4.0")}. Barlow &amp; Barlow Condensed : {lien("polices/barlow-OFL.txt","SIL OFL")}. {t("Aucune affiliation aux services cités.","No affiliation with the services mentioned.")}</p>
<p>{lien("quai-clair-01.pdf",t("Étude et méthode · PDF","Study and methods · PDF (FR)"))} · {lien("preuves/controle_sql.csv",t("Contre-lecture SQLite","SQLite cross-check"))}</p></div></div>
<div class="sourcebar">{lien("https://github.com/ulric12/quai-clair",t("Code et archives sur GitHub ↗","Code and data on GitHub ↗"))}{lien("https://github.com/ulric12/quai-clair/releases/download/v1.0.0/QuaiClair-lecture.zip",t("Édition hors ligne · ZIP","Offline edition · ZIP"))}{lien("https://github.com/ulric12/quai-clair/blob/main/METHODE.md",t("Détail des calculs","Full method (FR)"))}</div>
<div class="mast"><a class="brand" href="#haut"><img src="sceau.svg" width="42" height="42" alt="">QuaiClair</a><a href="#haut">{t("Retour en tête ↑","Back to top ↑")}</a></div>
</footer>
<script type="application/json" id="serie">{json.dumps(series,separators=(",",":"))}</script>
</body></html>'''
    ecrire("docs/"+("index" if fr else "en")+".html",doc)
if __name__=="__main__":
    for langue in ("fr","en"):
        ecrire_page(langue)
