"use strict";
(()=>{
 const $=id=>document.getElementById(id);
 const cotes=["a","b"],noms={a:"Fichier A",b:"Fichier B"};
 const N=x=>x.toLocaleString("fr-FR"), normal=x=>x.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase();
 const lib={absent_b:"Absent de B",seulement_b:"Nouveau dans B",type_different:"Type différent",gare_differente:"Gare différente",rattachement_modifie:"Avec ou sans gare"};
 const ex=JSON.parse($("exemple").textContent),taille=25;
 let pieces={},resultat=null,demo=false,version=0,page=0;
 const cas={
   dec:["d1","d2","27 déc. 2026","27-12"],
   juin:["j1","j2","15 juin 2026","15-06"],
   midi:["a1","a2","7 août 2026 · midi","07-08-midi"],
   soir:["a1","a3","7 août 2026 · soir","07-08-soir"]
 };
 let archives=null,essai="";
 function quitterExemple(){
   essai="";$("origineCas").hidden=true;$("origineCas").replaceChildren();
   for(const k of Object.keys(cas))$("cas-"+k).setAttribute("aria-pressed","false")
 }
 function noeud(kind,str,cls=""){const e=document.createElement(kind);e.textContent=str;if(cls)e.className=cls;return e}
 function sub(id,txt){$(id).textContent=txt}
 function dire(txt,err=false){
   $("resultats").hidden=true;$("erreur").hidden=!err;
   sub("erreur",err?txt:"");sub("message",err?"":txt);resultat=null;
   for(const k of ["liste","traces","chiffres"])$(k).replaceChildren();
   for(const k of ["noms","action","nb","titreResultat","contexte"])sub(k,"")
 }
 function filtrer(){
   const s=normal($("recherche").value.trim()),type=$("type").value;
   return resultat.details.filter(x=>(!type||x.ecart.split("|").includes(type))&&(!s||normal(Object.values(x).join(" ")).includes(s)))
 }
 function afficherListe(){
   if(!resultat)return;
   const rows=filtrer(),total=resultat.details.length,n=rows.length;
   const lo=page*taille,hi=Math.min(lo+taille,n);
   $("liste").replaceChildren();
   $("filtres").hidden=total===0;$("pager").hidden=n<=taille;
   $("prev").disabled=page===0;$("next").disabled=hi>=n;
   $("download").disabled=!n;
   sub("download",n===total?"Écarts CSV":"CSV filtré ("+N(n)+")");
   sub("nb",!total?"Aucune différence détectée sur les champs comparables.":!n?"Aucun résultat pour ce filtre.":(n>taille?"Lignes "+N(lo+1)+" à "+N(hi)+" sur "+N(n)+" · ":"")+N(n)+" sur "+N(total)+" UUID à vérifier.");
   for(const x of rows.slice(lo,hi)){
      const item=noeud("article","","item"),head=noeud("div","","rowhead");
      for(const m of x.ecart.split("|"))head.append(noeud("span",lib[m],"tag"));
      head.append(noeud("strong",x.libelle_a||x.libelle_b||"Équipement sans libellé"));
      item.append(head,noeud("code",x.uuid));
      if(x.ecart.includes("rattachement_modifie"))item.append(noeud("p",(x.gare_uuid_a?"B":"A")+" : mention HORS_GARE dans l’export horaire."));
      if(x.libelle_a&&x.libelle_b&&x.libelle_b!==x.libelle_a)item.append(noeud("p","Libellé B : "+x.libelle_b));
      if(x.type_a||x.type_b)item.append(noeud("p","Type · "+[x.type_a&&"A : "+x.type_a,x.type_b&&"B : "+x.type_b].filter(Boolean).join(" / ")));
      if(x.gare_uuid_a||x.gare_uuid_b)item.append(noeud("p","UUID de gare · "+[x.gare_uuid_a&&"A : "+x.gare_uuid_a,x.gare_uuid_b&&"B : "+x.gare_uuid_b].filter(Boolean).join(" / ")));
      $("liste").append(item)
   }
 }
 function presenter(r,estEx){
   dire("");resultat=r;demo=estEx;page=0;$("type").value="";$("recherche").value="";
   const c=r.compte,nb=c.uuid_a_verifier;
   $("resultats").hidden=false;$("sources").hidden=!demo;$("trace").open=false;
   sub("titreResultat",demo?"5 identifiants hors périmètre":nb?N(nb)+" identifiant"+(nb>1?"s":"")+" à vérifier":"Aucun écart détecté");
   $("mode").classList.toggle("demo",demo);sub("mode",demo?"Exemple réel · 27 déc. 2026":"Vos fichiers · résultat local");
   $("chiffres").replaceChildren();
   for(const [label,x,alerte] of [["Référence A",c.a.uuid,false],["Inventaire B",c.b.uuid,false],["Absents de B",c.absents_b,true],["Nouveaux dans B",c.seulement_b,true]]){
     const tile=noeud("div","",x&&alerte?"attention":"");tile.append(noeud("strong",N(x)),document.createTextNode(label));$("chiffres").append(tile)
   }
   sub("action",demo?"Ces cinq ascenseurs figurent chez la SNCF, mais pas dans le fichier de Train Nomade. Leurs trois identifiants de gare manquent dans l’annuaire SNCF. Train Nomade exige une gare identifiée avec un code UIC. Ici, on compare les deux fichiers sans appliquer ce filtre.":!c.communs?"Aucun identifiant en commun. Vérifiez la colonne choisie, la période et le périmètre des deux sources.":nb?"Vérifiez la période et le périmètre. Conservez les UUID sans correspondance à part, avec leur source et leur date. Un ajout ou un retrait peut être légitime.":"Les mêmes UUID sont présents. Ce contrôle ne garantit ni la fraîcheur, ni la localisation, ni l’état réel des équipements.");
   sub("contexte","A : "+r.noms.a+" · B : "+r.noms.b);
   if(c.rattachements_modifies)sub("action","Identifiant de gare modifié : "+N(c.gares_differentes)+". Passages entre HORS_GARE et un identifiant de gare : "+N(c.rattachements_modifies)+". Ne pas traiter HORS_GARE comme un identifiant. Vérifiez le périmètre et les dates.");
   const detail=!c.types_comparables&&!c.gares_comparables?"Seuls les identifiants sont comparables.":N(c.types_comparables)+" types et "+N(c.gares_comparables)+" rattachements de gare comparables.";
   sub("noms",N(c.communs)+" UUID communs · "+detail+" "+(c.a.historique||c.b.historique?"Historique : toute apparition compte, y compris une sortie.":""));
   for(const k of cotes){
     const f=c[k],p=noeud("p","");
     p.append(noeud("strong",k.toUpperCase()+" · "+r.noms[k]),document.createTextNode(" — "+f.format+" · "+N(f.lignes)+" enregistrements · "+N(f.repetitions)+" répétitions · "+N(f.uuid)+" UUID distincts."));
     if(f.sha256)p.append(document.createElement("br"),noeud("code","SHA-256 : "+f.sha256));
     $("traces").append(p)
   }
   $("traces").append(noeud("p","Empreinte du contenu décompressé, si la fonction est disponible. "+N(c.types_differents)+" différences de type, "+N(c.gares_differentes)+" différences de gare. "+c.limites));
   afficherListe()
 }
 function raz(exemple){
   quitterExemple();
   version++;pieces={};demo=exemple;
   for(const k of cotes){
     $("f"+k).value="";$("cle"+k).value="";$("hist"+k).checked=false;$("options"+k).open=false;
     sub("nom"+k,"Glissez un fichier ici");sub("sous"+k,"CSV, JSON, XML ou Gzip")
   }
   $("recherche").value="";$("type").value="";
   if(exemple)presenter(ex,true);else dire("Choisissez une référence A et un inventaire B pour afficher les écarts.")
 }
 async function lancer(){
   quitterExemple();
   demo=false;const appel=++version;
   if(!pieces.a||!pieces.b){
      dire(!pieces.a&&!pieces.b?"Sélectionnez deux fichiers.":"Ajoutez le fichier "+(!pieces.a?"A de référence.":"B à contrôler."));return
   }
   dire("Lecture locale et contrôle des identifiants…");
   const lots={},n={};
   for(const k of cotes){
     try{
       const f=pieces[k];n[k]=f.name;
       lots[k]=await Presence.fichier(f,$("cle"+k).value,$("hist"+k).checked);
       if(appel!==version)return;
     }catch(e){if(appel===version)dire(noms[k]+" — "+String(e.message).slice(0,320),true);return}
   }
   if(appel===version)presenter({...Presence.comparer(lots.a,lots.b),noms:n},false)
 }
 async function rejouer(k){
   raz(false);
   const appel=version,[u,v,jour]=cas[k];
   essai=k;$("cas-"+k).setAttribute("aria-pressed","true");
   dire("Relecture des deux archives du "+jour+"…");
   try{
     archives??=JSON.parse($("archives").textContent);
     const choix=[archives[u],archives[v]],lots=[],orig=$("origineCas");
     orig.hidden=false;
     for(const [i,d] of choix.entries()){
       const a=noeud("a",d.titre);
       a.href=d.url;a.target="_blank";a.rel="noopener noreferrer";
       orig.append(i?" · B : ":"Sources originales · A : ",a)
     }
     for(const d of choix){
       const f=new File([Uint8Array.from(atob(d.donnees),z=>z.charCodeAt(0))],"archive.gz");
       const m=await Presence.fichier(f);
       if(appel!==version)return;
       if(m.sha256&&/^[a-f0-9]{64}$/.test(m.sha256)&&m.sha256!==d.sha256)throw Error("Empreinte de fichier différente.");
       lots.push(m)
     }
     const r={...Presence.comparer(...lots),noms:{a:choix[0].titre,b:choix[1].titre},sources:choix.map(d=>d.url),
              attribution:k==="dec"?ex.attribution:ex.attribution.slice(0,1),cas:jour};
     presenter(r,k==="dec");
     demo=true;$("mode").classList.add("demo");sub("mode","Archives relues · "+jour);
     if(k==="soir")sub("action","Le matin et le soir, les deux extraits ont le même périmètre et les mêmes clés de gare. Comparez plutôt les extraits du matin et de midi : des identifiants peuvent manquer dans un fichier intermédiaire.");
   }catch(e){
     if(appel!==version)return;
     dire("Archives du "+jour+" — "+String(e.message).slice(0,340),true)
   }
 }
 for(const k of Object.keys(cas))$("cas-"+k).onclick=()=>rejouer(k);
 function choisir(k,file){
   if(!file)return;
   pieces[k]=file;sub("nom"+k,file.name);sub("sous"+k,N(file.size)+" octets · local");
   lancer()
 }
 for(const k of cotes){
   const f=$("f"+k),box=$("zone"+k);
   f.addEventListener("change",()=>{choisir(k,f.files[0]);f.value=""});
   $("cle"+k).addEventListener("input",lancer);$("hist"+k).addEventListener("change",lancer);
   for(const ev of ["dragover","dragenter"])box.addEventListener(ev,e=>{e.preventDefault();box.classList.add("drag")});
   box.addEventListener("dragleave",()=>box.classList.remove("drag"));
   box.addEventListener("drop",e=>{
     e.preventDefault();box.classList.remove("drag");
     if(e.dataTransfer?.files.length!==1){
       quitterExemple();
       version++;delete pieces[k];sub("nom"+k,"Glissez un fichier ici");sub("sous"+k,"CSV, JSON, XML ou Gzip");
       dire("Déposez un seul fichier à la fois dans la zone "+k.toUpperCase()+".",true);return
     }
     choisir(k,e.dataTransfer.files[0])
   })
 }
 for(const ev of ["dragover","drop"])window.addEventListener(ev,e=>e.preventDefault());
 function enregistrer(texte,mime,suffixe){
   const url=URL.createObjectURL(new Blob([texte],{type:mime})),a=document.createElement("a");
   a.download="quaiclair-"+(demo?"exemple-"+cas[essai||"dec"][3]+"-2026-":"")+suffixe;a.href=url;
   document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2000)
 }
 $("download").onclick=()=>{if(resultat)enregistrer(Presence.exporter(filtrer()),"text/csv;charset=utf-8","ecarts.csv")};
 $("json").onclick=()=>{if(resultat)enregistrer(JSON.stringify({exemple:demo,...resultat},null,2),"application/json","comparaison.json")};
 $("imprimer").onclick=()=>window.print();
 $("demo").onclick=()=>raz(true);$("vider").onclick=()=>raz(false);
 $("recherche").oninput=$("type").onchange=()=>{page=0;afficherListe()};
 for(const [id,d] of [["prev",-1],["next",1]])$(id).onclick=()=>{page+=d;afficherListe();$("titreListe").scrollIntoView({block:"start"})};
 const demande=location.hash.slice(1);
 if(Object.prototype.hasOwnProperty.call(cas,demande)){
   $("essais").open=true;
   rejouer(demande).then(()=>{if(essai===demande)$("essais").scrollIntoView({block:"start"})})
 }else raz(true)
})();
