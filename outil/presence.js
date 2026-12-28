/* QuaiClair — périmètre des UUID. Bibliothèque locale : aucune entrée/sortie réseau. */
"use strict";
const Presence=(()=>{
 const MAX=36*1024*1024, MAXL=200000, SN="http://www.siri.org.uk/siri", NT="http://www.netex.org.uk/netex";
 const genres=["LiftEquipment","EscalatorEquipment","TravelatorEquipment"];
 const alias=new Map([["ascenseur",genres[0]],["escalier_mecanique",genres[1]],["trottoir_roulant",genres[2]],["autre",""],["",""],...genres.map(t=>[t.toLowerCase(),t])]);
 const idKeys=["id_equipement","equipement_id","uuid","id","facilityref","reference_siri"];
 const cols=["uuid","ecart","type_a","type_b","gare_uuid_a","gare_uuid_b","libelle_a","libelle_b"];
 const note="Présence d'un UUID dans le fichier, pas disponibilité de l'appareil. Un historique compte toute apparition, même une sortie. Les libellés, états, quais et positions ne sont pas comparés. Un écart peut résulter d'un changement légitime de périmètre.";
 function test(s,msg){if(!s)throw Error(msg)}
 function texte(x){if(x===undefined||x===null)return "";test(typeof x==="string"&&x.length<=4096&&!x.includes("\0"),"Champ non textuel ou trop long.");return x.trim()}
 function uuid(s){
   test(typeof s==="string"&&/^[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}$/i.test(s),"Identifiant absent ou invalide. Il faut un UUID complet (8-4-4-4-12).");
   return s.toLowerCase()
 }
 function reference(s,xml=false){
   const parts=texte(s).split(":");
   if(!xml&&parts.length===1)return [uuid(parts[0]),""];
   test(parts.length===4&&parts[0]==="SNCF-GC"&&parts[3]==="LOC"&&genres.includes(parts[1]),"Référence SNCF-GC non reconnue.");
   return [uuid(parts[2]),parts[1]]
 }
 function type(s){const k=texte(s).toLowerCase();test(alias.has(k),"Type d’équipement inconnu.");return alias.get(k)}
 function jeu(format,historique=false){return {format,historique,lignes:0,elements:new Map(),sha256:""}}
 function ajout(j,i,genre="",gare="",libelle="",historique=j.historique){
   test(++j.lignes<=MAXL,"Plus de 200 000 enregistrements.");
   const p=j.elements.get(i);
   if(p){
      test(historique,"UUID en double : "+i+". Si ce sont des événements, déclarez un historique.");
      test(!(p.genre&&genre&&p.genre!==genre)&&!(p.gare&&gare&&p.gare!==gare),"Références incompatibles dans l’historique pour "+i+".")
   }
   j.elements.set(i,{genre:p?.genre||genre,gare:p?.gare||gare,libelle:p?.libelle||libelle});
 }
 function choix(keys,names,obligatoire=false){
   const ok=names.filter(x=>keys.includes(x));
   test(ok.length<=1,"Colonnes ambiguës : "+ok.join(", ")+". Gardez une seule colonne ou indiquez la clé.");
   test(!obligatoire||ok.length,"Colonne d’identification introuvable. Précisez le nom du champ.");
   return keys.indexOf(ok[0])
 }
 function lignes(nom,cle,historique){
   const j=jeu(nom,historique);
   let schema,id,gare,lib,genre,etat=-1,n=0;
   const statuts=new Map(),doubles=new Set();
   function config(champs){
     schema=champs.map(x=>texte(x).toLowerCase());
     test(schema.length&&schema.every(Boolean)&&new Set(schema).size===schema.length,"Colonnes vides ou en double.");
     id=choix(schema,cle?[texte(cle).toLowerCase()]:idKeys,true);
     gare=choix(schema,["id_gare","gareid","gare_uuid"]);
     genre=choix(schema,["type","genre"]);
     lib=choix(schema,["libelle","nom de l'équipement","nom_equipement"]);
     for(const [champs,pos] of [
       [["id_equipement","id_gare","nom de l'équipement","localisation","etat de fonctionnement"],"position géographique"],
       [["id","gareid","libelle","localisationdescriptive","etat_de_fonctionnement"],"position_geographique"]]){
       if(schema[id]===champs[0]&&champs.every(x=>schema.includes(x))&&schema.every(x=>x===pos||champs.includes(x)))
         etat=schema.indexOf(champs.at(-1))
     }
     if(nom==="CSV"&&schema[id]==="equipement_id"&&["jour","donnees_du","gare_uic","avant","apres"].every(k=>schema.includes(k))){
        j.format="CSV Train Nomade";j.historique=true;
     }
   }
   function ligne(v){
     try{
       test(++n<=MAXL,"Plus de 200 000 enregistrements.");
       test(schema&&v.length===schema.length,"Nombre de colonnes différent de l’en-tête.");
       const [i,t]=reference(v[id]),u=type(v[genre]),g=texte(v[gare]);
       test(!t||!u||t===u,"Type et référence incompatibles.");
       const hors=etat>=0&&g==="HORS_GARE",code=g&&!hors?uuid(g):"",titre=texte(v[lib]);
       if(etat>=0){
         statuts.set(i,(statuts.get(i)||0)|(v[etat]==="OK"?1:v[etat]==="KO"?2:0));
         if(j.elements.has(i)){doubles.add(i);return}
       }
       ajout(j,i,t||u,code,titre);
       if(hors)j.elements.get(i).hors=true
     }catch(e){throw Error("Enregistrement "+n+" : "+e.message)}
   }
   function terminer(){
     if(doubles.size){
       const ids=[...doubles].sort(),conflits=ids.filter(i=>statuts.get(i)===3).length;
       throw Error("Instantané refusé : "+n+" lignes, "+j.elements.size+" UUID distinct"+(j.elements.size>1?"s":"")+
                   ", "+ids.length+" répété"+(ids.length>1?"s":"")+" dont "+conflits+
                   " à la fois OK et KO. Exemple de doublon : "+ids[0]+". Ne choisissez pas une ligne arbitraire et ne cochez pas « historique ».")
     }
     test(!(etat>=0&&j.historique),"Schéma d’instantané horaire SNCF : décochez l’option historique.");
     return j
   }
   return {terminer,config,ligne}
 }
 function csv(s,cle,historique){
   const l=lignes("CSV",cle,historique);
   const debut=s.split(/\r?\n/,1)[0],sep=[";",",","\t"].sort((a,b)=>debut.split(b).length-debut.split(a).length)[0];
   let ligne=[],field="",quoted=false,apres=false,header=true,debutChamp=true;
   const champ=()=>{ligne.push(field);field="";apres=false;debutChamp=true;test(ligne.length<=2048,"En-tête trop large.")};
   const fin=()=>{
     if(ligne.length||field!==""||apres){
       champ();if(header){l.config(ligne);header=false}else l.ligne(ligne);
     }
     ligne=[];
   };
   for(let i=0;i<s.length;i++){
     const x=s[i];
     if(quoted){
       if(x==='"'){
         if(s[i+1]==='"'){field+='"';i++}else{quoted=false;apres=true}
       }else field+=x;
     }else if(x===sep){champ()}
     else if(x==="\r"||x==="\n"){fin();if(x==="\r"&&s[i+1]==="\n")i++}
     else if(x==='"'&&debutChamp){quoted=true;debutChamp=false}
     else{test(!apres&&x!=='"',"Guillemets CSV incorrects.");field+=x;debutChamp=false}
     test(field.length<=131072,"Champ CSV trop long.")
   }
   test(!quoted,"Guillemets non fermés.");fin();return l.terminer()
 }
 function json(s,cle,historique){
   let data;
   try{data=JSON.parse(s)}catch{throw Error("JSON incomplet ou invalide.")}
   // JSON.parse garde la dernière occurrence d'une propriété. Refuser ce cas silencieux.
   const stack=[];
   for(const m of s.matchAll(/"(?:\\.|[^"\\])*"|[{}\[\]]/g)){
     const token=m[0];
     if(token==="{"||token==="["){
       stack.push(token==="{"?new Set():null);test(stack.length<=100,"Imbrication JSON excessive.")
     }else if(token==="}"||token==="]")stack.pop();
     else if(stack.at(-1)){
       let k=m.index+token.length;while(k<s.length&&/\s/.test(s[k]))k++;
       if(s[k]===":"){
         const name=JSON.parse(token),set=stack.at(-1);
         test(!set.has(name),"Clé JSON dupliquée.");set.add(name);
       }
     }
   }
   if(Array.isArray(data)){
     const l=lignes("JSON",cle,historique);let order=null;
     for(const r of data){
       test(r&&typeof r==="object"&&!Array.isArray(r),"Un objet par ligne JSON est requis.");
       const keys=Object.keys(r).sort();
       if(order===null){order=keys;l.config(keys)}
       test(order.length===keys.length&&order.every((k,i)=>keys[i]===k),"Colonnes hétérogènes dans le JSON.");
       l.ligne(keys.map(k=>r[k]))
     }
     return l.terminer()
   }
   if(data&&data.serie==="ascenseurs"&&!cle){
     const x=data.debut?.equipements,l=data.changements,j=jeu("JSON Train Nomade",true);
     test(x&&typeof x==="object"&&!Array.isArray(x)&&Array.isArray(l),"Format quotidien inattendu.");
     for(const [k,v] of Object.entries(x)){
       test(v&&typeof v==="object"&&!Array.isArray(v),"Équipement invalide.");
       ajout(j,uuid(k),type(v.type),"",texte(v.libelle),false)
     }
     for(const v of l){
       test(Array.isArray(v)&&v.length===5,"Événement quotidien invalide.");ajout(j,uuid(v[1]))
     }
     return j
   }
   throw Error("Fournissez un tableau JSON complet ou le fichier quotidien Train Nomade, pas une page de résultats.")
 }
 function xml(s){
   test(!/<!DOCTYPE|<!ENTITY/.test(s),"Déclarations XML non prises en charge.");
   const doc=new DOMParser().parseFromString(s,"application/xml"),root=doc.documentElement;
   test(!doc.querySelector("parsererror"),"XML invalide.");
   const ns=root.namespaceURI;
   const enfants=(n,k)=>Array.from(n.children).filter(x=>x.namespaceURI===ns&&x.localName===k);
   const tous=k=>Array.from(doc.getElementsByTagNameNS(ns,k));
   function seul(n,k,option=false){
     const v=enfants(n,k);
     test(v.length===1||(!v.length&&option),"Champ absent ou dupliqué : "+k+".");return v[0]
   }
   const val=(n,k,opt=false)=>texte(seul(n,k,opt)?.textContent);
   let j;
   if(ns===SN&&root.localName==="Siri"){
     j=jeu("SIRI-FM");const sd=seul(root,"ServiceDelivery"),fm=seul(sd,"FacilityMonitoringDelivery");
     test(val(sd,"ProducerRef")==="SNCF-GC"&&!tous("ErrorCondition").length&&["","true","1"].includes(val(sd,"Status",true))&&["true","1"].includes(val(fm,"Status")),"SIRI en erreur ou producteur non reconnu.");
     const t=val(sd,"ResponseTimestamp"),u=val(fm,"ResponseTimestamp");
     test([t,u].every(z=>/(Z|[+-]\d\d:\d\d)$/.test(z))&&Date.parse(t)===Date.parse(u),"Dates SIRI invalides ou divergentes.");
     for(const item of enfants(fm,"FacilityCondition")){
       const [id,ty]=reference(val(item,"FacilityRef"),true);
       test(["unknown","available","notAvailable"].includes(val(seul(item,"FacilityStatus"),"Status")),"État SIRI non pris en charge.");
       ajout(j,id,ty)
     }
     test(tous("FacilityCondition").length===j.lignes,"Structure SIRI non reconnue.")
   }else if(ns===NT&&root.localName==="PublicationDelivery"){
     j=jeu("NeTEx");const gares=new Set();
     const t=val(root,"PublicationTimestamp");
     test(val(root,"ParticipantRef")==="SNCF-GC"&&/(Z|[+-]\d\d:\d\d)$/.test(t)&&Number.isFinite(Date.parse(t)),"Document NeTEx non reconnu.");
     for(const g of tous("StopPlace")){
       const a=(g.getAttribute("id")||"").split(":");
       test(a.length===5&&["FR","MC"].includes(a[0])&&a[2]==="monomodalStopPlace"&&a[4]==="LOC","Gare NeTEx non reconnue.");
       const gid=uuid(a[3]);test(!gares.has(gid),"Gare dupliquée.");gares.add(gid);
       for(const bloc of enfants(g,"equipmentPlaces"))for(const p of enfants(bloc,"EquipmentPlace")){
         const eq=seul(p,"placeEquipments");test(eq.children.length,"Emplacement vide.");
         for(const e of eq.children){
           const [id,ty]=reference(e.getAttribute("id"),true);
           test(e.namespaceURI===ns&&e.localName===ty&&e.getAttribute("status")==="active","Type ou statut NeTEx non reconnu.");
           ajout(j,id,ty,gid,val(e,"Name",true))
         }
       }
     }
     test(j.lignes===genres.reduce((n,k)=>n+tous(k).length,0),"Structure NeTEx non reconnue.")
   }else throw Error("XML non reconnu. Utilisez les profils SNCF Gares & Connexions.");
   test([...j.elements.values()].some(e=>e.genre==="LiftEquipment"),"Aucun ascenseur dans l’export XML.");
   return j
 }
 function lire(s,cle="",historique=false){
   s=s.replace(/^\uFEFF/,"").replace(/^[\r\n]+|[\r\n]+$/g,"");cle=cle.trim();
   test(s.trim()&&!s.includes("\0"),"Fichier vide ou format non textuel.");
   const initial=s.trimStart()[0];
   if(initial==="<")test(!cle&&!historique,"Le type XML n’accepte pas les options de tableau.");
   const j=initial==="<"?xml(s):["[","{"].includes(initial)?json(s,cle,historique):csv(s,cle,historique);
   test(j.elements.size,"Aucun identifiant. Comparaison non effectuée.");return j
 }
 function bilan(j){
   const v=[...j.elements.values()];
   return {format:j.format,lignes:j.lignes,uuid:v.length,repetitions:j.lignes-v.length,historique:j.historique,
     types_renseignes:v.filter(e=>e.genre).length,gares_renseignees:v.filter(e=>e.gare).length,sha256:j.sha256}
 }
 function comparer(a,b){
   test(a.elements.size&&b.elements.size,"Deux inventaires non vides sont nécessaires.");
   const compte={a:bilan(a),b:bilan(b),communs:0,absents_b:0,seulement_b:0,types_comparables:0,types_differents:0,gares_comparables:0,gares_differentes:0};
   for(const [k,j] of [["a",a],["b",b]]){
     const n=[...j.elements.values()].filter(x=>x.hors).length;
     if(n)compte[k].hors_gare=n
   }
   const details=[];
   for(const k of [...new Set([...a.elements.keys(),...b.elements.keys()])].sort()){
     const x=a.elements.get(k),y=b.elements.get(k),m=[];
     if(!y){m.push("absent_b");compte.absents_b++}
     else if(!x){m.push("seulement_b");compte.seulement_b++}
     else{
       compte.communs++;
       if(x.genre&&y.genre){compte.types_comparables++;if(x.genre!==y.genre){compte.types_differents++;m.push("type_different")}}
       if(x.gare&&y.gare){compte.gares_comparables++;if(x.gare!==y.gare){compte.gares_differentes++;m.push("gare_differente")}}
       else if(x.hors&&y.gare||y.hors&&x.gare){
         m.push("rattachement_modifie");compte.rattachements_modifies=(compte.rattachements_modifies||0)+1
       }
     }
     if(m.length)details.push({uuid:k,ecart:m.join("|"),type_a:x?.genre||"",type_b:y?.genre||"",
       gare_uuid_a:x?.gare||"",gare_uuid_b:y?.gare||"",libelle_a:x?.libelle||"",libelle_b:y?.libelle||""})
   }
   compte.uuid_a_verifier=details.length;compte.conclusion=details.length?"a_verifier":"aucun_ecart_detecte";
   compte.limites=note;return {compte,details}
 }
 function exporter(lignes){
   function cell(s){s=String(s??"");if(/^\s*[=+@-]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'}
   return "\ufeff"+[cols,...lignes.map(x=>cols.map(k=>x[k]))].map(r=>r.map(cell).join(";")).join("\r\n")+"\r\n"
 }
 async function fichier(f,cle="",hist=false){
   test(f&&f.size&&f.size<=MAX,"Fichier vide ou taille supérieure à 36 Mio.");
   let octets=new Uint8Array(await f.arrayBuffer());
   if(octets[0]===31&&octets[1]===139){
     test(typeof DecompressionStream==="function","Décompressez d’abord ce fichier Gzip.");
     const reader=f.stream().pipeThrough(new DecompressionStream("gzip")).getReader(),chunks=[];let n=0;
     try{
       for(;;){
         const {done,value}=await reader.read();if(done)break;
         n+=value.length;test(n<=MAX,"Plus de 36 Mio après décompression.");chunks.push(value)
       }
     }finally{await reader.cancel().catch(()=>{})}
     octets=new Uint8Array(n);let p=0;for(const c of chunks){octets.set(c,p);p+=c.length}
   }
   let txt;
   try{txt=new TextDecoder("utf-8",{fatal:true}).decode(octets)}catch{throw Error("Fichier non UTF-8. Exportez-le à nouveau en UTF-8.")}
   const j=lire(txt,cle,hist);
   if(globalThis.crypto?.subtle){
     const raw=await crypto.subtle.digest("SHA-256",octets);
     j.sha256=Array.from(new Uint8Array(raw),u=>u.toString(16).padStart(2,"0")).join("")
   }
   return j
 }
 return {cols,note,lire,bilan,comparer,exporter,fichier}
})();
if(typeof module!=="undefined"&&module.exports)module.exports=Presence;
