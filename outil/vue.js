'use strict';
(function(){
const $=id=>document.getElementById(id);
const lot=JSON.parse($('lot').textContent), items=lot.items;
const html=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
const icon=(name,cls='')=>'<svg class="ic '+cls+'" aria-hidden="true"><use href="#ic-'+name+'"/></svg>';
const sep=s=>s.join(' · '), f=n=>Number(n).toLocaleString('fr-FR');
const dformat=(s,avecHeure=true)=>new Date(s).toLocaleDateString('fr-FR',{year:'numeric',month:avecHeure?'2-digit':'long',day:'2-digit',timeZone:'UTC'})+(avecHeure?' '+new Date(s).toISOString().slice(11,19)+' UTC':'');
const distance=m=>m===null?'—':m===0?'même point':m<0.01?'moins de 1 cm':m>=1000?(m/1000).toLocaleString('fr-FR',{maximumFractionDigits:2})+' km':m.toLocaleString('fr-FR',{maximumFractionDigits:m<10?2:1})+' m';
const latlon=p=>p?p.map(x=>Number(x).toFixed(7).replace(/0+$/,'').replace(/\.$/,'')).join(', '):'non renseigné';
const lien=(url,t)=>'<a target="_blank" rel="noopener noreferrer" href="'+html(url)+'">'+html(t)+icon('ext')+'</a>';
const osm=(id,t='',kind='node')=>lien('https://www.openstreetmap.org/'+kind+'/'+id,t||(kind==='node'?'Nœud ':'Chemin ')+id);
const dl=arr=>'<dl>'+arr.filter(x=>x[1]!==null&&x[1]!==''&&x[1]!==undefined).map(([k,v])=>'<dt>'+html(k)+'</dt><dd>'+v+'</dd>').join('')+'</dl>';
const code=s=>'<code>'+html(s)+'</code>';
const unique=v=>Array.from(new Set(v));
const simple=s=>String(s??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/œ/g,'oe').replace(/[^a-z0-9]/g,'');
const tag=(s,v)=>'<span class="pill '+s+'">'+html(v)+'</span>';
const labels={
 contradiction:'Numéros différents',doublon:'Même numéro sur deux points',eloigne_de_la_gare:'Point éloigné de la gare',
 collision:'Plusieurs fiches au même endroit',sans_numero:'Numéro non retrouvé',sans_coordonnees:'Position absente',
 absent_netex:'Fiche NeTEx absente',absent_siri:'Aucun état reçu',types_divergents:'Type différent',
 sans_point_gare:'Position de gare absente',candidat:'Correspondance proposée',temoin:'Point partagé entre gares',
 a_verifier:'Rapprochement suspendu',sans_selection:'Hors sélection cartographique',niveaux:'Niveau à relire'};
const etats=['Non examiné','À confirmer','Écart confirmé','Cas expliqué','Hors périmètre'];
const niveau=e=>Boolean(e.voie?.m);
const titre=e=>e.gare||'Gare non rattachée';
const libelle=e=>e.nom||('UUID '+e.id.slice(0,8));
const byId=new Map(items.map(e=>[e.id,e]));
const cat=e=>niveau(e)?'niveaux':e.mot||'sans_selection';
const couleur=e=>niveau(e)?'niveaux':e.group;
const poids={contradiction:1,doublon:2,eloigne_de_la_gare:3,collision:4,absent_netex:5,absent_siri:5,types_divergents:5,sans_numero:6,sans_coordonnees:7,niveaux:8,candidat:9,temoin:10};
function rang(e){if(e.exemple)return e.numero==='5215'?-2:-1;return poids[cat(e)]??(e.group==='revoir'?7:11);}
items.sort((a,b)=>rang(a)-rang(b)||titre(a).localeCompare(titre(b),'fr')||libelle(a).localeCompare(libelle(b),'fr'));
const domaines=[['revoir','À éclaircir',e=>e.group==='revoir'],['candidat','Liens proposés',e=>e.group==='candidat'],
 ['niveaux','Niveaux à relire',niveau],['tout','Toutes les fiches',()=>true]].map(([k,t,g])=>({k,t,g,n:items.filter(g).length})).filter(x=>x.n||x.k==='tout');
const indexes=new Map(items.map(e=>[e.id,simple([e.id,e.gid,e.gare,e.nom,e.numero,e.description,e.hors?.hist,e.hors?.trace?.gare,
 e.hors?.id_gare,e.candidat,...(e.par_num||[]).flatMap(o=>[o.id,o.r]),...(e.voisins?.slice(0,1)||[]).map(o=>o.id)].join(' '))]));
const parPage=30;
if(lot.codes){
 $('recherche').placeholder='Gare, UIC, numéro, UUID…';
 $('recherche').setAttribute('aria-label','Chercher par gare, code UIC de 8 chiffres, numéro ou identifiant');
}
const codesGare=e=>lot.codes?.[e.gid]||[];
let notes=new Map(),sales=false,pan=domaines[0].k,actuel='',choix=[],page=0,tempInfo,ouvert=false;
function rnote(e){return notes.get(e.id)||{etat:0,note:''};}
function annoncer(t){clearTimeout(tempInfo);$('statut').textContent=t;tempInfo=setTimeout(()=>$('statut').textContent='',4700);}
function majSuivi(){
 $('badge').textContent=f(notes.size)+(sales?' •':'');
 $('badge').classList.toggle('dirty',sales);$('journal').title=sales?'Suivi modifié : exporter avant de fermer':'Importer ou exporter vos annotations';
 if($('saveLine'))$('saveLine').textContent=sales?'Note ou avis en mémoire. Utilisez « Mon suivi » pour les conserver.':'Aucune transmission. Exportez votre suivi avant de fermer.';
}
function sauver(e){
 const note=$('note').value,etat=Number($('avis').value);
 if(!note&&!etat)notes.delete(e.id);else notes.set(e.id,{etat,note});
 sales=true;majSuivi();
 const badge=$('s_'+e.id);if(badge)badge.textContent=etat?'· '+etats[etat]:note?'· Note':'';
 if($('printOnly'))$('printOnly').textContent=impression(e);
}
function chargerFiltres(){
 $('filtres').innerHTML=domaines.map(x=>'<button data-filtre="'+x.k+'" aria-pressed="'+(x.k===pan)+'">'+html(x.t)+'<span class="nombre">'+f(x.n)+'</span></button>').join('');
 $('raison').innerHTML='<option value="">Tous les motifs</option>'+unique(items.map(cat)).map(k=>'<option value="'+k+'">'+html(labels[k]||k)+'</option>').join('');
 $('etat').innerHTML='<option value="">Tous les avis</option><option value="notes">Avec note ou avis</option>'+etats.map((s,i)=>'<option value="'+i+'">'+s+'</option>').join('');
}
function effacer(ou=domaines[0].k){
 pan=ou;$('raison').value='';$('etat').value='';$('recherche').value='';
}
function chercher(retenir=false){
 const query=simple($('recherche').value),raison=$('raison').value,avis=$('etat').value;
 const fd=domaines.find(x=>x.k===pan).g;
 const correspond=e=>lot.codes&&/^\d{8}$/.test(query)?codesGare(e).includes(query):
  /^\d{4}$/.test(query)?(query===e.numero||query===e.voisins?.[0]?.r||(!e.numero&&e.nom.includes(query))):indexes.get(e.id).includes(query);
 choix=items.filter(e=>fd(e)&&(!query||correspond(e))&&(!raison||cat(e)===raison)&&
   (!avis||(avis==='notes'?notes.has(e.id):rnote(e).etat===Number(avis))));
 const i=retenir?choix.findIndex(e=>e.id===actuel):-1;
 page=i<0?0:Math.floor(i/parPage);actuel=(choix[i<0?0:i]||{}).id||'';
 document.querySelectorAll('[data-filtre]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filtre===pan)));
 liste();fiche();
}
function liste(){
 $('total').textContent=f(choix.length)+' fiche'+(choix.length===1?'':'s');
 $('csv').disabled=!choix.length;
 const l=$('liste'), nb=Math.ceil(choix.length/parPage);
 const selection=choix.slice(page*parPage,(page+1)*parPage);
 const old=l.scrollTop;
 l.innerHTML=selection.map(e=>{
   const rn=rnote(e),pl=rn.etat?'· '+etats[rn.etat]:rn.note?'· Note':'';
   const label=libelle(e);
   return '<button class="item" data-id="'+e.id+'" aria-current="'+(e.id===actuel)+'"><span class="gare">'+html(titre(e))+'<span class="refmobile"> · '+html(e.numero||e.description||e.id.slice(0,6))+'</span></span>'+
     '<span class="sub">'+html(label)+'</span><span class="mini '+couleur(e)+'">'+html(labels[cat(e)])+' <em id="s_'+e.id+'">'+pl+'</em></span>'+icon('chevron')+'</button>';
 }).join('')||'<div class="vide"><p>Aucune fiche avec ces critères.</p><button id="reset">Effacer les filtres</button></div>';
 $('pagination').innerHTML=nb<2?'':'<div class="pagination"><button class="square" id="moins" aria-label="Page précédente" '+(!page?'disabled':'')+'>'+icon('chevron','reverse')+'</button><span>Page '+(page+1)+' sur '+nb+'</span><button class="square" id="plus" aria-label="Page suivante" '+(page+1>=nb?'disabled':'')+'>'+icon('chevron')+'</button></div>';
 l.scrollTop=old;
 const a=l.querySelector('[aria-current=true]');
 if(a){const p=a.getBoundingClientRect(),r=l.getBoundingClientRect();if(p.top<r.top||p.bottom>r.bottom)l.scrollTop+=p.top-r.top-2;}
 else l.scrollTop=0;
}
function ouvrir(id,focus=true){
 const i=choix.findIndex(x=>x.id===id);
 if(i<0){if(!byId.has(id))return;effacer('tout');actuel=id;chercher(true);}
 else{page=Math.floor(i/parPage);actuel=id;liste();fiche();}
 if(focus){$('fiche').focus({preventScroll:true});if(window.innerWidth<=720||$('fiche').getBoundingClientRect().top<0)$('fiche').scrollIntoView({block:'start'});}
}
function relie(e){
 const it=unique([...(e.liees||[]),...(e.partage||[])]).map(k=>byId.get(k)).filter(Boolean);
 return it.length?'<div class="rel">Voir aussi '+it.map(o=>'<button data-lien="'+o.id+'">'+html(titre(o)+(o.numero?' · '+o.numero:' · '+(o.description||o.id.slice(0,6))))+icon('chevron')+'</button>').join('')+'</div>':'';
}
function conclusion(e){
 const v=e.voisins?.[0],assoc=e.liees?.map(k=>byId.get(k)).filter(Boolean)||[];
 const autre=assoc[0];
 if(niveau(e))return ['Un niveau reste à éclaircir','L’ascenseur indique les niveaux '+e.par_num[0].niveau+'. Les chemins adjacents ne mentionnent pas '+e.voie.m+' dans leurs champs level et repeat_on. Cela ne prouve pas une coupure de parcours.'];
 switch(e.mot){
  case 'contradiction':{
   const a=autre?.p&&autre.gare!==e.gare?' Ce numéro figure aussi dans une fiche SNCF à '+autre.gare+'.':'';
   return ['Quel numéro figure sur place ?','Le point OSM le plus proche '+(v.d===0?'a les mêmes coordonnées':'est à '+distance(v.d))+', mais porte le n° '+v.r+' au lieu de '+e.numero+'.'+a+' Ne pas y associer automatiquement un état.'];}
  case 'doublon':return ['Un numéro désigne plusieurs points','Le numéro '+e.numero+' est présent sur '+e.par_num.length+' nœuds OpenStreetMap dans l’extrait. Le numéro seul ne permet pas de choisir le bon ascenseur.'];
  case 'collision':return ['Plusieurs ascenseurs tout près du même point','Une autre fiche SNCF ou un autre nœud se trouve à moins d’un mètre de l’emplacement comparé. Vérifier les quais et les niveaux avant de faire la liaison.'];
  case 'sans_numero':return ['Numéro non retrouvé sur les nœuds','Le numéro '+e.numero+' ne figure pas sur un nœud ascenseur de cet extrait OSM. Un point proche ne suffit pas à identifier l’appareil.'];
  case 'sans_coordonnees':return ['Où se trouve cet ascenseur ?','La fiche existe, mais son emplacement n’a pas de coordonnées dans l’inventaire. Ne pas utiliser le centre de la gare comme s’il désignait l’appareil.'];
  case 'sans_point_gare':return ['Vérification géographique impossible','La position de la gare manque. La distance entre l’équipement et sa gare ne peut pas être contrôlée.'];
  case 'eloigne_de_la_gare':return ['Ce point est à '+distance(e.d)+' de sa gare','La distance dépasse le seuil local de 1 km.'+(e.partage?.length?' Les mêmes coordonnées figurent aussi pour un appareil à '+titre(byId.get(e.partage[0]))+'.':'')+' Vérifier la position, sans déplacer le point par déduction.'];
  case 'absent_netex':return ['Un état sans fiche de localisation','Le fichier d’états SIRI contient ce numéro d’équipement, mais l’inventaire NeTEx ne donne pas sa fiche. Conserver l’identifiant sans lui attribuer une gare par proximité.'];
  case 'absent_siri':return ['Fiche sans état reçu','Aucun identifiant correspondant dans le fichier d’états. Il ne faut en déduire ni que l’appareil fonctionne, ni qu’il est en panne.'];
  case 'types_divergents':return ['Types divergents','Les types d’équipement ne concordent pas pour ce même identifiant. Demander au producteur quelle fiche fait foi.'];
  case 'candidat':return ['Correspondance proposée, à relire','Le numéro et la position concordent avec un seul nœud selon les règles de ce lot. Les deux sources peuvent avoir une origine commune. Aucun contrôle sur place n’est attesté.'];
  case 'temoin':return ['Un repère pour vérifier les autres fiches','Une autre gare utilise le même point pour un équipement. Cette coïncidence mérite une vérification ; elle ne désigne pas à elle seule la fiche à corriger.'];
  case 'a_verifier':return ['Liaison suspendue','Les conditions nécessaires au rapprochement ne sont pas réunies. Voir les indications techniques ci-dessous.'];
  default:return ['Pas de rapprochement cartographique pour cette fiche',lot.osm?'Le test de numérotation vise uniquement les libellés ASC.PMR suivis de quatre chiffres dans la zone étudiée. L’absence de proposition ne signale pas une anomalie.':'Aucun extrait OpenStreetMap n’a été chargé pour cette revue.'];
 }
}
function boite(label,ref,contenu,note=''){
 return '<div class="case"><div class="over">'+html(label)+'</div>'+ref+'<p>'+contenu+'</p>'+(note?'<small>'+note+'</small>':'')+'</div>';
}
const gros=s=>'<strong class="ref">'+html(s)+'</strong>';
function cartes(e){
 const n=e.numero||'';
 if(e.mot==='absent_netex'){
  return boite('État publié · SIRI','<h3>Identifiant présent</h3>',code(e.id),e.hors?'Libellé de l’export antérieur : '+html(e.nom):'')+
         boite('Inventaire · NeTEx','<h3>Fiche absente</h3>','Aucun ascenseur avec le même identifiant.',e.hors?'La clé de gare de l’export horaire est également absente du répertoire consulté.':'');
 }
 const p=e.p?html(latlon(e.p)):'sans coordonnées';
 if(e.mot==='eloigne_de_la_gare'||e.mot==='temoin'||!e.p||!e.par_num){
  return boite('Point de la gare','<h3>'+html(titre(e))+'</h3>',code(latlon(e.g)),'Inventaire NeTEx')+
    boite('Point de l’ascenseur','<h3>'+html(e.d===null?'Non vérifiable':distance(e.d))+'</h3>',code(latlon(e.p)),e.p?'Distance à vol d’oiseau':'Aucun point placé par défaut');
 }
 const sncf=boite('Inventaire SNCF · NeTEx',n?gros('N° '+n):'<h3>Ascenseur</h3>',html(libelle(e)),code(p));
 if(e.par_num?.length>1){
   return sncf+boite('Carte · OpenStreetMap','<h3>'+f(e.par_num.length)+' nœuds avec ce numéro</h3>',
       e.par_num.map(o=>osm(o.id)+' · '+distance(o.d)).join('<br>'),'Distances au point SNCF');
 }
 const o=e.par_num?.[0]||e.voisins?.[0];
 if(!o)return sncf+boite('Carte · OpenStreetMap','<h3>Pas de candidat</h3>','Aucun nœud retenu portant cette référence.',e.nb30===0?'Aucun nœud ascenseur à 30 m.':'');
 return sncf+boite('Carte · OpenStreetMap',o.r?gros('N° '+o.r):'<h3>Sans numéro</h3>',osm(o.id)+' · '+html(distance(o.d)),html(o.op?'Opérateur : '+o.op:'Opérateur non renseigné'));
}
function complement(e){
 let s='';
 if(e.exemple)s+='<p><b>Pourquoi vérifier ?</b> Dans le même export horaire du 28 décembre 2026 à 10 h 30 UTC, le n° 5204 à Moret était noté « OK » et le n° 5215 à Fontainebleau « KO ». Une jointure par le seul numéro aurait pu inverser l’information à Fontainebleau.</p><small>Exemple historique, sans constat de panne ni preuve qu’une application ait utilisé cette liaison.</small>';
 if(e.hors){const h=e.hors;
   if(h.trace){
    const r=h.trace;
    s+='<p><b>Ancien rattachement : '+html(r.gare)+'.</b> Le même identifiant figure dans '+r.n+(r.n===1?' inventaire':' inventaires')+' sur '+r.total+' étudiés de mars à octobre. Dernière fiche retrouvée : '+lien(r.url,'NeTEx du '+dformat(r.date,false))+'. '+(h.id_gare===r.g?'La clé de gare n’est plus dans l’annuaire de décembre.':'La clé de gare de cet inventaire diffère de celle de l’export horaire de décembre.')+' <b>Ce lien ancien n’est pas une attribution actuelle.</b></p>';
   }
   s+='<p>Le point de gare de décembre le plus proche des coordonnées du 7 octobre 2026 est '+html(h.proche)+' ('+distance(h.ecart)+'). Cette proximité ne suffit pas pour affecter l’ascenseur à cette gare.</p>';
 }
 if(e.voie){
   const t=e.voie;
   s+='<p><b>Niveaux dans la carte.</b> Ascenseur : '+code(e.par_num[0]?.niveau||'–')+' · Chemins adjacents : '+code(t.n||'non indiqués')+'.</p>';
   if(t.m)s+='<p>À vérifier : '+html(t.m)+'. Des règles de répétition ou des accès non décrits peuvent expliquer l’écart.</p>';
   if(e.stable)s+='<small>La même paire d’identifiants est proposée sur les extraits du 29 septembre et du 28 décembre 2026.</small>';
 }
 return s?'<div class="evidence">'+s+'</div>':'';
}

function references(e){
 const p=e.par_num||[],v=e.voisins||[];
 const at=e.mot==='types_divergents'?'Type à vérifier':e.siri?'Identifiant reçu (sans déduction d’état)':'Identifiant absent';
 const ref=e.siri&&e.mot!=='types_divergents'?code('SNCF-GC:LiftEquipment:'+e.id+':LOC'):code(e.id);
 return '<details id="details"><summary>Identifiants et sources de la fiche</summary>'+dl([
  [e.mot==='types_divergents'?'Identifiant':'Référence',ref],
  ['SIRI',html(at)],['Gare · UUID',e.gid?code(e.gid):null],
  ['Gare · codes UIC',codesGare(e).length?codesGare(e).map(code).join(' · ')+'<br>Codes de la gare, pas de l’appareil.':null],
  ['Ancienne clé de gare',e.hors?code(e.hors.id_gare):null],
  ['Clé de gare du plan ancien',e.hors?.trace?code(e.hors.trace.g):null],
  ['Gare · lat., lon.',e.g?code(latlon(e.g)):null],['Appareil · lat., lon.',e.p?code(latlon(e.p)):null],
  ['Écart à la gare',e.d===null?null:html(distance(e.d))],
  ['Même numéro',p.map(o=>osm(o.id)+' · '+code(latlon(o.p))+' · '+html(o.op||'opérateur non précisé')).join('<br>')],
  ['Nœuds à 30 m',typeof e.nb30==='number'?f(e.nb30):null],
  ['Voisins (4 max.)',v.map(o=>osm(o.id)+' · '+html(o.r||'réf. absente')+' · '+html(distance(o.d))).join('<br>')],
  ['Chemins consultés',e.voie?.ids.map(i=>osm(i,'','way')).join('<br>')],
  ['Contrôles',e.extra.map(z=>code(z)).join(' · ')],
  ['Fichier NeTEx',lot.plan_url?lien(lot.plan_url,dformat(lot.netex)):dformat(lot.netex)],
  ['Fichier SIRI',lot.siri_url?lien(lot.siri_url,dformat(lot.siri)):dformat(lot.siri)],
  ['Base OSM',lot.osm?dformat(lot.osm):null]
 ])+'</details>';
}
function impression(e){
 const z=rnote(e);
 return 'Relecture : '+etats[z.etat]+(z.note?'\n'+z.note:'')+
  '\n\nRelevé de données, pas d’état en direct ni de validation d’itinéraire.\nLot : '+lot.empreinte.slice(0,16)+' · NeTEx '+dformat(lot.netex)+(lot.osm?' · OSM '+dformat(lot.osm):'');
}
function fiche(){
 const e=byId.get(actuel),bloc=$('fiche');
 if(!e){bloc.innerHTML='<div class="vide"><h2>Aucun résultat</h2><p>Supprimez un filtre ou cherchez une autre gare.</p><button id="voirTout">Toutes les fiches</button></div>';return;}
 const i=choix.indexOf(e),n=rnote(e),[a,b]=conclusion(e);
 const badge=e.group==='revoir'?'À éclaircir':e.group==='candidat'?'Candidat à relire':'Inventaire';
 bloc.innerHTML='<div class="tools">'+tag(couleur(e),badge+' · '+labels[cat(e)])+
  '<div class="topbuttons"><button id="demander" class="square" aria-label="Préparer une question" title="Préparer une question">'+icon('doc')+'<span class="toolbarlabel">Question</span></button><button class="square" id="imprimer" aria-label="Imprimer cette fiche" title="Imprimer cette fiche">'+icon('print')+'</button>'+
  '<button class="link" id="retour" aria-label="Revenir à la liste"><span class="toolbarlabel">Liste</span>'+icon('chevron','reverse')+'</button></div></div>'+
  '<h2>'+html(titre(e))+'</h2><p class="lieu">'+html(e.description||libelle(e))+'</p>'+
  '<div class="cause '+couleur(e)+'"><strong>'+html(a)+'</strong><p>'+html(b)+'</p></div>'+
  '<div class="duo">'+cartes(e)+'</div>'+relie(e)+complement(e)+references(e)+
  '<section class="edit" aria-labelledby="titreEdit"><div class="row"><h3 id="titreEdit">Mon avis</h3>'+
  '<select id="avis" aria-label="Conclusion de la relecture">'+etats.map((s,k)=>'<option value="'+k+'" '+(k===n.etat?'selected':'')+'>'+s+'</option>').join('')+'</select></div>'+
  '<label for="note">Note de vérification <small>· facultative, sans donnée personnelle</small></label>'+
  '<textarea id="note" rows="2" maxlength="1800" placeholder="Par exemple : référence à vérifier sur la plaque du quai 2."></textarea><p class="saveLine" id="saveLine"></p></section>'+
  '<div class="footline"><button class="primary" id="question">'+icon('doc')+'Préparer une question</button>'+
  '<div class="action"><button class="prev" id="avant" aria-label="Fiche précédente" '+(!i?'disabled':'')+'>'+icon('chevron','reverse')+'</button>'+
  '<small>'+f(i+1)+' / '+f(choix.length)+'</small><button id="suivant" '+(i===choix.length-1?'disabled':'')+'>Suivante '+icon('chevron')+'</button></div></div>'+
  '<div id="printOnly"></div>';
 $('note').value=n.note;$('printOnly').textContent=impression(e);
 $('avis').addEventListener('change',()=>sauver(e));$('note').addEventListener('input',()=>sauver(e));
 majSuivi();
}
function modale(t,body){
 $('modalTitre').textContent=t;$('modalCorps').innerHTML=body;
 if(!$('dialog').open)$('dialog').showModal();$('dialog').scrollTop=0;$('fermer').focus();
}
function aide(){
 modale('Comment relire une fiche ?',
 '<p><b>Le but :</b> éviter qu’un fichier d’états soit relié au mauvais ascenseur. Cette page ne montre pas les pannes actuelles.</p>'+
 '<ol><li><b>Commencez par « À éclaircir ».</b> Ces fiches manquent de position, de référence ou présentent une contradiction. Un même appareil n’est compté qu’une fois.</li>'+
 '<li><b>Comparez les deux points ou les identifiants.</b> Vérifiez d’abord la gare, puis le quai et le numéro public à quatre chiffres, pas la référence du réparateur. Il n’est pas nécessaire de prendre l’ascenseur. Les liens externes montrent des données susceptibles d’avoir évolué.</li>'+
 '<li><b>Indiquez un avis et sa source.</b> Une indication datée de l’exploitant ou une vérification autorisée est préférable. En cas de doute, choisissez « À confirmer ». Les avis ne modifient pas les propositions initiales.</li>'+
 '<li><b>Exportez avec « Mon suivi ».</b> Vos avis restent en mémoire dans cet onglet seulement. Le fichier JSON permet de les reprendre sur ce même lot. Aucune inscription et aucun envoi.</li></ol>'+
 '<p>La recherche parcourt toutes les fiches, même hors de la catégorie courante. Elle ignore les accents et les tirets. Le CSV reprend toutes les lignes filtrées, pas seulement la page affichée.</p>'+
 (lot.codes?'<p>Un code UIC de huit chiffres affiche les ascenseurs de la gare, sans les dédoubler. Les codes proviennent de l’'+lien('https://ressources.data.sncf.com/explore/dataset/gares-de-voyageurs/','annuaire SNCF')+'. Certains sites en ont plusieurs. Aucun code ne suffit à identifier le quai ou l’appareil. Les fiches sans gare connue dans NeTEx restent recherchables par identifiant.</p>':'')+
 '<p>« Préparer une question » crée un texte à relire, sans envoi et sans votre note personnelle. L’impression inclut votre note.</p>'+
 '<div class="action"><button class="primary" id="versSources">Consulter les sources</button></div>');
}
function sources(){
 const dateS=lot.date_siri==='trop_ancien'?'Trop ancien à réception : '+Math.floor(lot.age/3600)+' h '+Math.floor(lot.age%3600/60)+' min':
  lot.date_siri==='date_future'?'Horloge à vérifier : date future':'Dans la limite expérimentale de 10 min à réception';
 const n=items.filter(e=>e.group==='candidat').length;
 modale('Périmètre et méthode',
 '<p>Union des ascenseurs du fichier d’états (SIRI) et de l’inventaire (NeTEx), sans effacer ceux qui manquent d’un côté. Les dates affichées ici sont en UTC. '+html(dateS)+'. L’heure du message ne date pas la mesure de chaque appareil.</p>'+
 dl([['Inventaire',lot.plan_url?lien(lot.plan_url,dformat(lot.netex)):dformat(lot.netex)],['États',lot.siri_url?lien(lot.siri_url,dformat(lot.siri)):dformat(lot.siri)],['Réception SIRI',dformat(lot.recu)],['OSM',lot.osm?dformat(lot.osm):null]])+
 '<p>'+lien('https://ressources.data.sncf.com/explore/dataset/accessibilite_gares/','Fiche SNCF Gares & Connexions')+
 (lot.demo?' · '+lien('https://ressources.data.sncf.com/explore/dataset/etat-fonctionnement-elevatique-gare/','Export horaire historique'):'')+'</p>'+
 '<h3>Contrôles de position</h3><p>Un identifiant manquant n’est jamais remplacé par le nom de la gare la plus proche. Un écart au point de gare de plus de 1 km est signalé, sans supposer la cause. Les distances sont à vol d’oiseau (rayon de 6 371 km) et non des trajets.</p>'+
 (lot.osm?'<h3>Propositions cartographiques</h3><p>Gares entre 48,20–49,20° N et 1,50–3,20° E. Le test vise les libellés ASC.PMR avec numéro à quatre chiffres. '+lien('https://wiki.openstreetmap.org/wiki/France/Transilien#Correspondance_des_%C3%A9quipements','Convention de cartographie')+'.</p>'+
 '<p>Un numéro unique dans l’inventaire étudié et sur les nœuds OSM de l’extrait, aucune contradiction d’opérateur (SNCF ou non renseigné), pas d’accès explicitement privé ou interdit, un écart de 30 m au plus et pas de collision avec un deuxième point à 1 m. Les chemins dessinant le contour d’un ascenseur ne sont pas un deuxième nœud. Les seuils ont été choisis pour l’étude.</p>'+
 '<p>Les '+f(n)+' propositions ne constituent pas une mesure de précision. Les deux sources peuvent partager une origine. Un avis local ne transforme pas un candidat en liaison validée.</p>':'<p>Aucun fichier OSM. Cette revue se limite aux deux jeux SNCF.</p>')+
 (lot.demo?'<h3>Pourquoi « Niveaux à relire » ?</h3><p>Ce filtre est un sous-ensemble des candidats. La vérification compare les niveaux du nœud OSM à ceux des chemins incidents (footway, pedestrian, path, corridor), champs level et repeat_on. Elle ne modélise ni portes, ni surfaces, ni les conventions implicites d’un calculateur. Un écart est une question, pas une preuve d’inaccessibilité.</p>'+
 '<h3>Extrait de la carte</h3><p>'+lien('https://www.openstreetmap.org/copyright','© les contributeurs d’OpenStreetMap')+' · '+lien('https://opendatacommons.org/licenses/odbl/1-0/','ODbL 1.0')+'. Requête de reproduction, selon disponibilité de l’historique :</p><p>'+code(lot.requete_osm)+'</p>':'')+
 '<h3>Empreintes SHA-256</h3>'+dl([['NeTEx',code(lot.netex_sha)],['SIRI',code(lot.siri_sha)],['Extrait OSM',lot.osm_sha?code(lot.osm_sha):null],['Annuaire',lot.annuaire_sha?code(lot.annuaire_sha):null],['Atelier',code(lot.empreinte)]])+
 '<small>QuaiClair '+html($('version').textContent)+' · outil indépendant. Aucune donnée n’est chargée en arrière-plan.</small>');
}
function enregistrerFichier(nom,contenu,type){
 const url=URL.createObjectURL(new Blob([contenu],{type:type})),a=document.createElement('a');
 a.href=url;a.download=nom;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),20000);
}
function champCSV(x){
 let s=String(x??'');
 if(/^[\s\u0000-\u001f]*[=+\-@]/.test(s))s="'"+s;
 return '"'+s.replace(/"/g,'""')+'"';
}
function exportCSV(){
 const t=[['uuid','gare_uuid','gare_netex','libelle','numero','action','motif','noeud_candidat_a_relire','niveaux_a_relire','avis','note','date_plan_utc','date_osm_utc','lot','sources']];
 if(lot.codes)t[0].push('codes_uic_gare');
 const credit='SNCF Gares & Connexions'+(lot.osm?' · © les contributeurs d’OpenStreetMap https://www.openstreetmap.org/copyright':'')+' · ODbL 1.0 https://opendatacommons.org/licenses/odbl/1-0/';
 for(const e of choix){
   const z=rnote(e);
   t.push([e.id,e.gid,e.gare,e.nom,e.numero,e.group==='candidat'?'CANDIDAT_A_RELIRE':e.group==='revoir'?'A_VERIFIER':'HORS_SELECTION',
           labels[cat(e)],e.candidat,e.voie?.m,etats[z.etat],z.note,lot.netex,lot.osm,lot.empreinte,credit]);
   if(lot.codes)t[t.length-1].push(codesGare(e).join(' | '));
 }
 enregistrerFichier('QuaiClair-'+choix.length+'-fiches.csv','\ufeff'+t.map(x=>x.map(champCSV).join(';')).join('\r\n')+'\r\n','text/csv;charset=utf-8');
 annoncer('Export demandé : '+f(choix.length)+' fiches (notes comprises).');
}
function suivi(){
 const m=Array.from(notes.values()).filter(v=>v.etat>0).length;
 modale('Mon suivi local',
  '<p><b>'+f(m)+' avis</b> sur '+f(items.length)+' fiches · '+f(notes.size)+' fiches avec avis ou note.</p>'+
  '<p>Les modifications restent dans cet onglet. Le fichier JSON permet de les reprendre dans cet atelier avec les mêmes données. Pas de sauvegarde sur un serveur.</p>'+
  '<div class="action"><button class="primary" id="export" '+(!notes.size?'disabled':'')+'>'+icon('save')+'Exporter le suivi</button>'+
  '<button id="import">Ouvrir un suivi…</button><input id="fichier" type="file" accept=".json,application/json" hidden></div>'+
  '<p id="reponse" role="status" style="margin-top:12px"></p>'+
  '<p><small>La reprise remplace les annotations actuelles après confirmation. Le fichier doit correspondre au lot '+html(lot.empreinte.slice(0,14))+'…</small></p>');
 $('fichier').onchange=async ev=>{
  const file=ev.target.files[0];if(!file)return;
  const sortie=$('reponse');ev.target.value='';
  try{
   if(file.size>16777216)throw Error('Fichier trop volumineux.');
   const doc=JSON.parse(await file.text());
   if(!doc||doc.schema!=='quaiclair-suivi-v1'||(doc.lot!==lot.empreinte&&
      !(lot.demo&&typeof doc.lot==='string'&&[lot.ancienne_empreinte,lot.edition_uic].includes(doc.lot))))
     throw Error('Fichier non reconnu ou préparé sur un autre lot.');
   if(!Array.isArray(doc.notes)||doc.notes.length>items.length)throw Error('Nombre d’annotations invalide.');
   const res=new Map();
   for(const z of doc.notes){
    if(!z||!byId.has(z.id)||res.has(z.id)||!Number.isInteger(z.etat)||z.etat<0||z.etat>=etats.length||
        typeof z.note!=='string'||z.note.length>1800)throw Error('Identifiant, note ou statut invalide.');
    res.set(z.id,{etat:z.etat,note:z.note});
   }
   if(!sortie.isConnected||!$('dialog').open)return;
   if(notes.size&&!window.confirm('Remplacer vos '+notes.size+' annotations par les '+res.size+' du fichier ?'))return;
   notes=res;sales=false;majSuivi();chercher(true);sortie.textContent=f(notes.size)+' annotations restaurées.';
  }catch(err){sortie.textContent=err instanceof SyntaxError?'Ce fichier n’est pas un JSON valide.':err.message;}
 };
}
function exporter(){
 const obj={schema:'quaiclair-suivi-v1',lot:lot.empreinte,notes:Array.from(notes,([id,v])=>({id,etat:v.etat,note:v.note}))};
 enregistrerFichier('QuaiClair-suivi-'+lot.empreinte.slice(0,10)+'.json',JSON.stringify(obj,null,2),'application/json;charset=utf-8');
 sales=false;majSuivi();$('reponse').textContent='Export demandé. Vérifiez le fichier dans vos téléchargements avant de fermer.';
}

function message(e){
 const zones=[...new Map([...(e.par_num||[]),...(e.voisins?.slice(0,1)||[])].map(o=>[o.id,o])).values()];
 let lignes=['Bonjour,','',
  'Pourriez-vous vérifier un rapprochement concernant '+(e.gare?'la gare '+e.gare:'un ascenseur sans fiche de gare')+' ?',
  'Identifiant SNCF : '+e.id+'.',e.nom?'Libellé : '+e.nom+'.':'',
  'Inventaire NeTEx : '+dformat(lot.netex)+'.'+(lot.plan_url?' '+lot.plan_url:''),
  e.siri?'Identifiant dans le SIRI du '+dformat(lot.siri)+'.'+(lot.siri_url?' '+lot.siri_url:''):'Aucun état associé dans le SIRI du '+dformat(lot.siri)+'.',
  e.p?'Position de la fiche (latitude, longitude) : '+latlon(e.p)+'.':'',
  e.hors?'Clé de gare de l’export horaire : '+e.hors.id_gare+'.':'',
  e.hors?.trace?'Rattachement historique à '+e.hors.trace.gare+' (clé '+e.hors.trace.g+'), NeTEx du '+dformat(e.hors.trace.date,false)+' : '+e.hors.trace.url+' — à vérifier, pas une attribution actuelle.':'',
  zones.length?'Extrait OpenStreetMap du '+dformat(lot.osm)+' :':'',
  ...zones.map(o=>'• https://www.openstreetmap.org/node/'+o.id+' — '+(o.r?'référence '+o.r:'référence non renseignée')+' ; '+distance(o.d)+'.'),
  ...unique([...(e.liees||[]),...(e.partage||[])]).map(k=>byId.get(k)).filter(Boolean).map(o=>'Autre fiche à comparer : '+titre(o)+' · '+libelle(o)+' · '+o.id+'.'),
  e.exemple?'Pour illustrer le risque avec un autre relevé public : le JSON archivé le 23 décembre 2026 à 18:15 UTC distingue 5204 (OK) et 5215 (KO). https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/83655/83655.20261223.181538.345257.json':'',
  '',conclusion(e)[1],
  e.mot==='absent_netex'?'Y a-t-il une correspondance officielle ou une exclusion de périmètre ?':
    e.mot==='eloigne_de_la_gare'||e.mot==='sans_coordonnees'?'La position de l’appareil est-elle connue ou provisoire ?':
    niveau(e)?'Les niveaux et les accès sont-ils décrits par d’autres éléments de la carte ?':
    e.mot==='absent_siri'?'Cet appareil fait-il partie du périmètre déclaré pour les états ?':
    'Pouvez-vous confirmer l’identifiant, le quai et le repère à utiliser à la date du contrôle ?',
  'Il s’agit uniquement de la cohérence des données, pas d’un constat de panne. Merci.',
  '','Sources : SNCF Gares & Connexions'+(zones.length?' ; © les contributeurs d’OpenStreetMap https://www.openstreetmap.org/copyright':'')+' · ODbL 1.0.'];
 return lignes.filter((s,i)=>s||i===1).join('\n');
}
function question(e){
 modale('Question à relire',
  '<p>Cette proposition ne contient ni votre avis ni votre note. Rien n’est envoyé. Vérifiez la version la plus récente avant tout signalement.</p>'+
  '<label class="sr" for="texte">Texte proposé, modifiable</label><textarea id="texte" rows="11"></textarea>'+
  '<div class="action"><button class="primary" id="copier">Copier le texte</button>'+
  '<button id="sauverTexte">Télécharger le texte</button></div><p style="margin-top:9px" id="copieInfo" role="status"></p>');
 $('texte').value=message(e);
}
async function copier(){
 const elm=$('texte'),res=$('copieInfo');
 try{await navigator.clipboard.writeText(elm.value);res.textContent='Texte copié.';}
 catch{elm.focus();elm.select();res.textContent='Le texte est sélectionné. Copiez-le avec Ctrl+C ou le menu de votre appareil.';}
}
function retourListe(){
 const elem=$('liste').querySelector('[aria-current=true]')||$('recherche');
 elem.focus({preventScroll:true});$('dossiers').scrollIntoView({block:'start'});
}
$('recherche').addEventListener('input',()=>{
 pan='tout';$('raison').value='';$('etat').value='';chercher();
});
$('recherche').addEventListener('keydown',e=>{if(e.key==='Enter'&&actuel)ouvrir(actuel);});
$('raison').addEventListener('change',()=>{pan='tout';chercher();});
$('etat').addEventListener('change',()=>chercher());
$('dialog').addEventListener('click',ev=>{
 const r=$('dialog').getBoundingClientRect();if(ev.target===$('dialog')&&(ev.clientX<r.left||ev.clientX>r.right||ev.clientY<r.top||ev.clientY>r.bottom))$('dialog').close();
});
document.addEventListener('click',ev=>{
 const el=ev.target.closest('button');
 if(!el||el.disabled)return;
 if(el.dataset.id){ouvrir(el.dataset.id);return;}
 if(el.dataset.lien){ouvrir(el.dataset.lien);return;}
 if(el.dataset.filtre){effacer(el.dataset.filtre);chercher();return;}
 const i=choix.findIndex(e=>e.id===actuel);
 switch(el.id){
  case 'avant':if(i>0)ouvrir(choix[i-1].id);break;
  case 'suivant':if(i+1<choix.length)ouvrir(choix[i+1].id);break;
  case 'moins':case 'plus':{const cible=page+(el.id==='plus'?1:-1);if(choix[cible*parPage]){ouvrir(choix[cible*parPage].id,false);retourListe();}break;}
  case 'reset':case 'voirTout':effacer('tout');chercher();$('recherche').focus();break;
  case 'retour':retourListe();break;
  case 'journal':suivi();break;
  case 'aide':aide();break;
  case 'sources':case 'versSources':sources();break;
  case 'fermer':$('dialog').close();break;
  case 'export':exporter();break;
  case 'import':$('fichier').click();break;
  case 'csv':exportCSV();break;
  case 'imprimer':window.print();break;
  case 'demander':case 'question':question(byId.get(actuel));break;
  case 'copier':copier();break;
  case 'sauverTexte':enregistrerFichier('QuaiClair-question-'+actuel.slice(0,8)+'.txt',$('texte').value,'text/plain;charset=utf-8');break;
 }
});
window.addEventListener('beforeunload',event=>{if(sales){event.preventDefault();event.returnValue=true;}});
window.addEventListener('beforeprint',()=>{if($('details')){ouvert=$('details').open;$('details').open=true;}});
window.addEventListener('afterprint',()=>{if($('details'))$('details').open=ouvert;});
$('date').textContent='Ascenseurs en gare · '+(lot.demo?'Lot du 28 décembre 2026':'Inventaire du '+dformat(lot.netex,false));
$('osmCredit').hidden=!lot.osm;
if(!lot.osm||!items.some(e=>e.par_num)){$('titre').textContent='Les ascenseurs ont-ils tous une fiche ?';$('presentation').textContent='Comparez les identifiants du fichier d’états à l’inventaire et repérez les positions à vérifier.';}
function ancre(){
 const id=window.location.hash.replace(/^#fiche-/,'');
 if(byId.has(id))ouvrir(id,true);
}
chargerFiltres();chercher();ancre();
window.addEventListener('hashchange',ancre);
})();
