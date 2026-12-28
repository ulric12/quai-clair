"""Régénérer docs/quai-clair-01.pdf. Dépendances facultatives : ReportLab et pypdf."""
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor as H
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFont,stringWidth
from reportlab.lib.pagesizes import A4
from pathlib import Path
import csv, json, datetime
from pypdf import PdfReader

P=Path(__file__).resolve().parents[1]
docs=P/"docs"
out=docs/"quai-clair-01.pdf"
def rows(n):
    with (docs/"preuves"/(n+".csv")).open(encoding="utf-8-sig",newline="") as src:
        return list(csv.DictReader(src,delimiter=";"))
days=rows("jours")
plans=rows("plans")
cases=rows("anciens_liens")
details=json.loads((P/"donnees/cas.json").read_text(encoding="utf-8"))
w,h=A4
c=canvas.Canvas(str(out),pagesize=A4,invariant=1,lang="fr-FR",pageCompression=1)
c.setTitle("Où est passé le 3088 ? | QuaiClair, feuille de contrôle nº 01")
c.setAuthor("QuaiClair")
c.setCreator("QuaiClair / Feuille de contrôle")
c.setSubject("Contrôle des inventaires d’équipements en gare. Étude rétrospective, 28 décembre 2026.")
for n,f in (("T","BarlowCondensed-ExtraBold"),("B","Barlow-Bold"),("M","Barlow-SemiBold"),("R","Barlow-Regular")):
    registerFont(TTFont(n,str(docs/("polices/"+f+".ttf"))))
ink,blue,orange,paper,muted,rule,light,rust="#10254e","#193bb8","#ff592c","#f8f6ee","#425473","#b4bfd0","#e8edfc","#ab3114"
left,right=42,w-42
full=right-left
def line(x,y,end,v,color=rule,width=.65,dash=False):
    c.saveState();c.setStrokeColor(H(color));c.setLineWidth(width)
    if dash:c.setDash(2.5,2)
    c.line(x,h-y,end,h-v);c.restoreState()
def rect(x,y,a,b,color):
    c.setFillColor(H(color));c.rect(x,h-y-b,a,b,stroke=0,fill=1)
def t(x,y,txt,font="R",size=11,color=ink,align="left",mx=None):
    value=txt.replace("\u202f","\u00a0")
    length=stringWidth(value,font,size)
    if mx and length>mx+.3:print("largeur",round(length-mx,1),txt)
    if align=="right":x-=length
    if align=="center":x-=length/2
    if x<0 or x+length>w+1:raise ValueError(value)
    c.setFont(font,size);c.setFillColor(H(color));c.drawString(x,h-y,value)
    return length
def paragraph(x,y,width,txt,size=12,leading=16.5,font="R",color=ink,bottom=None):
    s=""
    for word in txt.split(" "):
        n=(s+" "+word).strip()
        if stringWidth(n,font,size)>width and s:
            t(x,y,s,font,size,color,mx=width);s=word;y+=leading
        else:s=n
    if s:t(x,y,s,font,size,color,mx=width)
    if bottom and y>bottom:print("bas",int(y-bottom),txt[:31])
    return y
def tag(x,y,txt,col=blue):
    t(x,y,txt,"Courier-Bold",9.1,col)
def page(i,theme):
    rect(0,0,w,h,paper)
    c.bookmarkPage(str(i));c.addOutlineEntry(theme,str(i),level=0)
    c.setStrokeColor(H(blue));c.setLineWidth(2.8);c.circle(51,h-38,7.6,stroke=1,fill=0)
    line(46,36,56,36,blue,1.3);line(46,39,56,39,blue,1.3);line(52,41,60,49,orange,3)
    t(66,46,"QuaiClair","T",23)
    t(right,43,theme.upper(),"Courier-Bold",9,blue,"right")
    line(left,59,right,59,ink,1.2)
    line(left,791,right,791,ink,1)
    t(left,810,"QC  /  FEUILLE DE CONTRÔLE Nº 01      28.12.2026","Courier-Bold",9,muted)
    t(right,810,f"{i:02}   /   06","Courier-Bold",10,blue,"right")
def titre(txt):
    t(left,113,txt,"T",38,ink,mx=full)
def lien(x,y,lib,url,sz=10):
    longueur=t(x,y,lib,"M",sz,blue)
    line(x,y+2,x+longueur,y+2,blue,.45)
    c.linkURL(url,(x,h-y-4,x+longueur,h-y+sz),relative=0,thickness=0)
    return longueur
def puce(x,y,txt):
    rect(x,y-8,7.5,7.5,orange);t(x+14,y,txt,"B",11.6)
def note(y,titre,corps,height=85):
    rect(left,y,full,height,light);rect(left,y,4,height,blue)
    t(left+16,y+22,titre,"B",13,blue)
    paragraph(left+16,y+43,full-33,corps,11.3,14.4,bottom=y+height-8)
def grille(y,poids,lines,lg=28):
    for i,ls in enumerate(lines):
        pos=left
        if not i:rect(left,y-16,full,23,blue)
        for j,(s,d) in enumerate(zip(ls,poids)):
            t(pos+6 if j==0 else pos+d-6,y,s,"M" if i else "B",11.2 if i else 10.1,paper if not i else ink,"left" if not j else "right",d-10)
            pos+=d
        if i:line(left,y+8,right,y+8)
        y+=lg
sncf="https://ressources.data.sncf.com/explore/dataset/etat-fonctionnement-elevatique-gare/"
netex="https://ressources.data.sncf.com/explore/dataset/accessibilite_gares/"
gare="https://ressources.data.sncf.com/explore/dataset/gares-de-voyageurs/"
nomade="https://trainnomade.fr/donnees/ascenseurs-gares/"
pan="https://transport.data.gouv.fr/datasets/1358/resources_history_csv"
idx="https://api.trainnomade.fr/donnees/v1/ascenseurs/index.json"
page(1,"Analyse indépendante / France")
c.drawImage(str(docs/"cabine.png"),left,h-81-full*532/640,full,full*532/640)
tag(left,522,"FIG. 01   /   ASC.PMR 3088 VOIE 2")
t(right,522,"Croquis de principe, hors échelle","R",9.5,muted,"right")
t(left,595,"Où est passé le 3088 ?","T",58,ink,mx=full)
paragraph(left,628,full,"Le 27 décembre 2026, la SNCF signale quatre fois l’ascenseur 3088 hors service (« KO »). Train Nomade, le site qui archive ces données, ne le mentionne pas ce jour-là. Pourquoi ?",15.4,20,"M",ink,695)
line(left,695,right,695,rule)
tag(left,716,"ABSTRACT")
paragraph(left,734,full,"Five lift IDs appear in all 135 SNCF snapshots but in none of Train Nomade’s 35 daily files. Their three station keys are missing from the archived directories. Applying the published station and UIC requirement reproduces the exact ID sets on all 35 days. This says nothing about physical availability.",11.2,14.8,"R",muted,774)
c.showPage()

page(2,"01 / Présence")
titre("Quand la ligne manque")
paragraph(left,146,full,"Essayez de répondre à cette question avec le fichier du dimanche : « Le 3088 a-t-il changé d’état ? » Avant de chercher un changement, il faut vérifier que le fichier parle bien de lui.",14,18.5,"M",ink,201)
rect(left,213,full,127,light)
tag(left+14,233,"ASC.PMR 3088 VOIE 2   /   QUAI 2, BUREAU DE VENTE")
t(left+14,252,"b059d023-ffea-4458-b909-289119e0c349","Courier",11.3)
sources=[x for x in rows("sources") if x["date"]=="2026-12-27" and x["jeu"].startswith("horaire")]
for i,x in enumerate(sorted(sources,key=lambda r:r["collecte"])):
    col=left+14+i*78
    lien(col,282,x["collecte"][11:16]+" UTC",x["source"],10.1)
    t(col,318,"KO","T",30,blue)
line(359,271,359,328,muted,.6,True)
lien(378,282,"Train Nomade · 27 déc.",details["d2"]["url"],10.3)
t(378,315,"UUID absent","T",23,rust)
paragraph(left,359,full,"Chaque heure ouvre l’extrait SNCF archivé à cet instant. Pour comparer les fichiers, on utilise l’identifiant unique de l’ascenseur (UUID), pas son numéro local, 3088. Nous n’avons pas vérifié son état sur place.",10.7,14.2,"R",muted,386)
puce(left,411,"À midi, une comparaison que chacun peut refaire")
paragraph(left,434,full,"Le fichier SNCF de 12 h 11 contient 2 583 équipements, ascenseurs et escaliers mécaniques compris. Le CSV quotidien de Train Nomade a plus de lignes : 3 047. Une même machine peut y revenir plusieurs fois. Il reste 2 578 identifiants distincts.",12.2,16.3,bottom=502)
grille(527,[236,100,92,83],[
    ["Fichier du 27 décembre","Lignes","UUID","Exclusifs"],
    ["A   /   SNCF, instantané de 12 h 11","2 583","2 583","5"],
    ["B   /   Train Nomade, historique CSV","3 047","2 578","0"]])
paragraph(left,619,full,"Soustraire les totaux ne suffit pas : si sept équipements disparaissaient et que deux autres apparaissaient, l’écart serait aussi de cinq. Ici, cinq identifiants figurent uniquement dans A et aucun uniquement dans B. Le fichier JSON de Train Nomade donne le même résultat.",12,16,bottom=674)
note(689,"Une ligne absente n’est pas une ligne marquée « ABSENT »","Train Nomade exige une gare inscrite dans l’annuaire SNCF avec un code ferroviaire (UIC). L’identifiant de gare du 3088 manque toute la journée. L’appareil est donc exclu dès le départ. Une sortie en cours de journée, elle, laisse une ligne (page 6).",86)
c.showPage()

page(3,"02 / Série rétrospective")
titre("Trente-cinq fois les mêmes cinq")
paragraph(left,145,full,"Le catalogue conservé le 28 décembre propose 35 journées du 22 novembre au 27 décembre. Le 6 décembre n’y figure pas. Cette journée reste vide.",13.5,18.5,"M",ink,196)
tag(left,212,"FIG. 02   /   EXTRAITS SNCF PAR JOUR ET ÉCART DE LISTE")
jours={r["date"]:r for r in days}
debut=datetime.date(2026,11,22)
for j in range(36):
    cle=(debut+datetime.timedelta(days=j)).isoformat()
    x=left+54+j*12.7
    r=jours.get(cle)
    if j in (0,5,9,14,19,24,29,35):
        t(x+4,330,cle[8:10]+"/"+cle[5:7],"M",8.6,muted,"center")
    if r:
        for k in range(int(r["nb_exports"])):
            rect(x,283-k*15,8.5,10,blue)
        t(x+4,312,r["seulement_sncf"],"B",9.7,ink,"center")
    else:
        rect(x,234,8.5,62,"#f8ddd1")
        line(x,292,x+8.5,238,orange,1.2)
        t(x+4,312,"–","B",10,rust,"center")
for i in range(1,5):
    t(left+40,291-(i-1)*15,str(i),"M",9,muted,"right")
t(left,312,"Écart","B",10)
paragraph(left,353,full,"Chaque rectangle bleu est un fichier archivé, non une heure de couverture. Le chiffre sous la colonne compte les appareils cités uniquement par la SNCF. Aucun ne figure uniquement chez Train Nomade.",10.7,14.2,"R",muted,389)
grille(415,[225,65,75,146],[["Échantillon","Jours","Extraits","Appareils-jours stables"],["Déjà examinés : 15, 24 et 27 déc.","3","10","7 746"],["Autres journées","32","125","82 475"],["Ensemble","35","135","90 221"]],26)
puce(left,537,"Deux calculs à distinguer : le constat initial et la règle publiée")
paragraph(left,561,full,"Chaque jour (heure de Paris, UTC+1), on compare les équipements cités dans les extraits SNCF à ceux du journal de Train Nomade, sorties comprises. Un appareil compte une seule fois par liste. Les cinq ascenseurs manquants figurent dans chacun des 135 extraits SNCF. Seuls 23 fichiers quotidiens déclarent 24 relevés.",11.8,15.7,bottom=628)
paragraph(left,655,full,"Le test initial des clés de gare ne portait que sur les 90 221 couples appareil-jour stables : même clé explicite dans tous les extraits. Les 39 autres couples, sur neuf dates, sont réintégrés dans le contrôle de la règle publiée (page 6).",11.8,15.7,bottom=708)
line(left,720,right,720)
paragraph(left,742,full,"Les cinq identifiants étaient connus avant l’analyse des 32 autres jours. Il s’agit d’une vérification sur des archives, pas d’une prévision. Les deux séries proviennent de la SNCF.",11.1,14.5,"M",blue,776)
c.showPage()

page(4,"03 / Rattachements")
titre("Remonter d’une ligne à une gare")
paragraph(left,145,full,"Dans les inventaires SNCF au format NeTEx, chaque fiche d’ascenseur est classée sous un lieu d’arrêt. Son UUID permet de retrouver ce lieu dans les anciennes versions, sans supposer que la gare la plus proche est la bonne.",13.5,18,"M",ink,196)
tag(left,222,"FIG. 03   /   31 VERSIONS, DU 24 MARS AU 11 OCTOBRE 2026")
ordre=("b059","4762","206d","754d","f826")
for i,prefix in enumerate(ordre):
    r,=[x for x in cases if x["uuid"].startswith(prefix)]
    y=251+i*51
    t(left,y,r["derniere_gare_netex"],"B",10.9,mx=285)
    t(left,y+16,r["uuid"],"Courier",9.45,muted)
    a=[k for k in plans if k["uuid"]==r["uuid"]]
    for j,item in enumerate(a):
        rect(320+j*5.2,y-9,3.8,12,blue if item["present"]=="1" else "#cad0d9")
    t(right,y+1,r["versions_avec_fiche"]+" / 31","B",11,blue,"right")
    lien(320,y+17,"Dernière fiche : "+datetime.datetime.fromisoformat(r["derniere_publication"]).strftime("%d/%m"),r["archive_avec_fiche"],9.3)
    lien(437,y+17,"Sans : "+datetime.datetime.fromisoformat(r["publication_suivante"]).strftime("%d/%m"),r["archive_sans_fiche"],9.3)
    line(left,y+26,right,y+26)
paragraph(left,508,full,"En bleu, fiche présente ; en gris, absente. Un trait par version, sans échelle de temps. Les liens ouvrent les deux archives qui encadrent la dernière présence observée. Dates de production UTC.",10.6,14.2,"R",muted,545)
puce(left,566,"Même gare hier, même gare demain ?")
paragraph(left,590,full,"Le 3089, deuxième ligne, manque le 26 juillet puis réapparaît le 29 septembre. La fiche de Nice ne figure que dans le premier XML, produit le 24 mars mais archivé le 3 avril, avec le statut « other ». Ces documents ne datent ni démontage ni remise en service.",11.9,15.9,bottom=645)
paragraph(left,671,full,"Pour les deux ascenseurs de Cagnes-sur-Mer, la clé de gare de juin n’est plus celle de décembre. Recopier l’ancien rattachement écraserait justement la différence qu’il faut faire examiner.",11.9,15.9,bottom=709)
line(left,725,right,725)
paragraph(left,747,full,"Vérification manuelle : retrouver l’UUID exact dans l’attribut id de LiftEquipment, puis remonter au StopPlace parent. Lire son id et son Name. Ne pas rapprocher par le seul nom.",10.8,14,"M",blue,778)
c.showPage()

page(5,"04 / Contre-exemples")
titre("Trois manières de se tromper")
tag(left,150,"A  /  SE FIER AU TOTAL")
t(left,193,"2 648  =  2 648","T",34,blue)
lien(321,186,"15 juin · 00 h 12",details["j1"]["url"],10.5)
lien(442,186,"15 juin · 06 h 12",details["j2"]["url"],10.5)
paragraph(left,222,full,"Les deux CSV ont exactement les mêmes identifiants d’équipement. Pourtant, seize valeurs de gare changent. Quatorze passent de HORS_GARE à un identifiant. Les deux autres passent d’un identifiant à un autre : ce sont précisément les deux ascenseurs de Cagnes. Ces fichiers ne disent pas pourquoi.",12,16,bottom=286)
line(left,302,right,302)
tag(left,327,"B  /  NE REGARDER QUE LE DÉBUT ET LA FIN")
for idxcas,(nom,k) in enumerate([("2 645","a1"),("1 503","a2"),("2 645","a3")]):
    x=left+idxcas*178
    t(x,372,nom,"T",35,rust if k=="a2" else blue)
    lien(x,393,["7 août · 06 h 14","7 août · 12 h 14","7 août · 18 h 15"][idxcas],details[k]["url"],10.3)
    if idxcas<2:
        line(x+100,361,x+150,361,muted,1)
        line(x+143,357,x+150,361,muted,1);line(x+143,365,x+150,361,muted,1)
paragraph(left,422,full,"Les listes du matin et du soir sont identiques. À midi, 1 142 identifiants manquent. Sur 1 508 lignes, il ne reste que 1 503 UUID : cinq ont à la fois une valeur OK et une valeur KO. Ce sont cinq autres équipements. Conserver la dernière ligne laisserait l’ordre du fichier décider de l’état.",12,16,bottom=487)
line(left,505,right,505)
tag(left,531,"C  /  PRENDRE UNE TABLE DE LIENS POUR UN INVENTAIRE")
t(left,577,"2 583  –  5  +  384  =  2 962","T",35,blue)
paragraph(left,607,full,"Essai sur les fichiers recueillis le 28 décembre. On relie les équipements du flux SIRI-FM aux gares du NeTEx, puis aux codes ferroviaires UIC de l’annuaire. Une ligne par paire équipement-code fait disparaître cinq UUID et en répète 245, d’où 384 lignes en plus. Il reste 2 578 équipements distincts.",12,16,bottom=669)
note(692,"Deux opérations différentes","Ici, on multiplie les lignes par le nombre de codes. Train Nomade exige l’existence d’un code : ce n’est pas la même opération. Les documents SIRI-FM et NeTEx de cette simulation sont datés du 24 et du 27 décembre.",84)
c.showPage()

page(6,"05 / Méthode et sources")
titre("Trois clés de gare, cinq exclusions")
paragraph(left,144,full,"Train Nomade indique que chaque équipement doit être rattaché à une gare de l’annuaire SNCF avec au moins un code UIC. Nous avons rejoué ce critère avant de réunir les listes de chaque journée.",13,17,"M",ink,191)
grille(221,[196,129,106,80],[["35 jours · unités cumulées","Avant filtrage","Après filtre","Publiés"],["Couples équipement-jour","90 260","90 085","90 085"],["UUID distincts le 27 décembre","2 583","2 578","2 578"]],25)
paragraph(left,303,full,"Sur 348 032 lignes SNCF, les cinq ascenseurs renvoient à trois clés introuvables dans les annuaires archivés. Aucune gare trouvée ne manque de code. Les 175 exclusions sont les mêmes cinq UUID sur 35 jours. Une fois le filtre appliqué, les ensembles sont identiques chaque jour.",11.7,15.7,bottom=355)
paragraph(left,370,full,"Pour chaque journée (heure de Paris), nous utilisons le dernier annuaire archivé avant minuit. Il peut dater de 149 h. Il ne s’agit pas nécessairement de la version utilisée par Train Nomade. Ce résultat porte sur les listes, pas sur les états ni sur chaque relevé horaire.",11.4,15.2,"R",muted,407)
note(423,"Et les 39 mouvements ?","Le 3 décembre, par exemple, un autre appareil passe de « OK » à « ABSENT » : il sort de la liste suivie. Ce n’est pas un constat de panne. Les 36 entrées et 3 sorties concernent les 39 appareils présents dans une partie seulement des extraits SNCF du jour.",83)
puce(left,522,"Reproduire hors ligne à partir de la distribution complète")
paragraph(left,544,full,"Python 3.11 ou plus récent, bibliothèque standard. Le vérificateur refait les calculs sur les fichiers archivés, notamment les tableaux perimetre.csv et mouvements.csv. Pour un autre lot, conserver séparément les exclusions, leur motif et la date du référentiel.",11.5,15,bottom=594)
t(left,608,"python -B verifier.py","Courier-Bold",10.7,blue)
t(259,608,"python -B -m unittest","Courier-Bold",10.7,blue)
line(left,625,right,625)
tag(left,645,"SOURCES ET CRÉDITS   /   LIENS CLIQUABLES")
lien(left,666,"SNCF Gares & Connexions · états",sncf)
lien(202,666,"NeTEx et SIRI-FM",netex)
lien(301,666,"Annuaire",gare)
lien(355,666,"Archives du Point d’accès national",pan)
lien(left,687,"Ascenseurs des gares : Train Nomade",nomade)
t(214,687,"d’après l’état de fonctionnement des équipements publié par la SNCF.","R",9.8)
lien(left,707,"Catalogue des journées",idx)
lien(169,707,"Données : ODbL 1.0","https://opendatacommons.org/licenses/odbl/1-0/")
lien(279,707,"Texte et dessin : QuaiClair, CC BY 4.0","https://creativecommons.org/licenses/by/4.0/")
lien(left,731,"Règle de sélection : Train Nomade, rubrique « Limites » (28 déc. 2026)",nomade)
lien(left,752,"Code et archives : github.com/ulric12/quai-clair", "https://github.com/ulric12/quai-clair")
paragraph(left,775,full,"Étude indépendante. Les liens externes peuvent évoluer. Aucune consigne de trajet.",10.2,13,"R",muted,778)
c.showPage()
c.save()
pdf=PdfReader(out)
assert len(pdf.pages)==6
print([len(page.extract_text()) for page in pdf.pages],"caractères")
for page in pdf.pages:
    for ref in page.get("/Annots",[]):
        assert str(ref.get_object()["/A"]["/URI"]).startswith("https://")
print(sum(len(x.get("/Annots",[])) for x in pdf.pages),"liens")
