/* Injecté uniquement dans une copie de contrôle, avec les fichiers publics figés. */
(async()=>{
 const $=i=>document.getElementById(i),p=Presence,errors=[];
 let count=0;
 function ok(x,msg){count++;if(!x)errors.push(msg)}
 function refuse(s,msg){let e;try{p.lire(s)}catch(err){e=err}ok(e instanceof Error,msg)}
 function emit(id,evt="change"){$(id).dispatchEvent(new Event(evt,{bubbles:true}))}
 const I="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",J="00000000-0000-0000-0000-000000000000",K="11111111-2222-3333-4444-555555555555";
 function file(s,k){return new File([s],k+".csv")}
 function drop(k,f){
    const t=new DataTransfer();t.items.add(f);
    $("zone"+k).dispatchEvent(new DragEvent("drop",{dataTransfer:t,bubbles:true,cancelable:true}))
 }
 function select(k,f){
    const t=new DataTransfer();t.items.add(f);
    $("f"+k).files=t.files;emit("f"+k)
 }
 async function wait(){
   if(!$("resultats").hidden||!$("erreur").hidden)return;
   await new Promise(resolve=>{
     const observer=new MutationObserver(()=>{
       if(!$("resultats").hidden||!$("erreur").hidden){observer.disconnect();resolve()}
     });
     observer.observe($("rapport"),{attributes:true,subtree:true,attributeFilter:["hidden"]})
   })
 }
 try{
    ok(document.documentElement.scrollWidth<=document.documentElement.clientWidth+1,"débordement initial");
    ok($("liste").children.length===5&&$("mode").textContent.includes("Exemple"),"exemple affiché");
    ok($("action").textContent.includes("code UIC")&&$("titreResultat").textContent.includes("hors périmètre"),"explication du cas de décembre");
    const imports=[];
    const blobs=[];
    const save=URL.createObjectURL;
    URL.createObjectURL=b=>{blobs.push(b);return "blob:test"};
    HTMLAnchorElement.prototype.click=function(){imports.push(this.download)};
    $("recherche").value="3088";emit("recherche","input");ok($("liste").children.length===1,"filtre par numéro");
    $("download").click();
    ok(imports[0].includes("exemple")&&blobs[0].size>30,"export exemple");
    ok((await blobs[0].text()).trim().split("\n").length===2,"filtre CSV");
    $("essais").open=true;
    $("cas-juin").click();await wait();
    ok($("liste").children.length===16&&$("mode").textContent.includes("15 juin")&&$("sources").hidden,"rejouer juin");
    ok($("origineCas").querySelectorAll("a").length===2&&$("origineCas").textContent.includes("00 h 12"),"sources des essais");
    ok(document.documentElement.scrollWidth<=document.documentElement.clientWidth+1,"essais adaptatifs");
    ok(!$("action").textContent.includes("Train Nomade"),"pas de règle de décembre sur les autres fichiers");
    $("json").click();
    const ej=JSON.parse(await blobs.at(-1).text());
    ok(ej.exemple&&ej.compte.rattachements_modifies===14&&ej.sources.length===2&&imports.at(-1).includes("15-06"),"export juin rejoué");
    $("cas-midi").click();await wait();
    ok($("erreur").textContent.includes("5 à la fois OK et KO")&&$("resultats").hidden,"rejouer midi");
    $("cas-soir").click();await wait();
    ok($("titreResultat").textContent==="Aucun écart détecté"&&$("mode").textContent.includes("soir"),"rejouer soir");
    $("cas-dec").click();await wait();
    ok($("liste").children.length===5&&$("mode").textContent.includes("Archives relues")&&!$("sources").hidden,"rejouer décembre");
    $("cas-soir").click();$("cas-juin").click();await wait();
    ok($("liste").children.length===16&&$("cas-juin").getAttribute("aria-pressed")==="true","deux essais rapides");
    $("essais").open=false;
    $("vider").click();ok($("resultats").hidden&&$("liste").children.length===0,"effacement");
    for(const [x,msg] of [["id","sans données"],["uuid\nab","clé courte"],["id\n"+I+"\n"+I.toUpperCase(),"doublon"],
                         ['id\n"'+I,"guillemets"],["id;ID\n"+I+";"+I,"double en-tête"],["id\n"+I+";extra","longueur"],
                         ["id;genre\n"+I+";voiture","type inconnu"],["id;uuid\n"+I+";"+K,"ambiguïté"],
                         ['[{"id":"'+I+'","id":"'+J+'"}]',"double propriété"],['[{"id":"'+I+'","\\u0069d":"'+J+'"}]',"clé échappée"],
                         ['[{"id":"'+I+'"},{"uuid":"'+J+'"}]',"colonnes"],["{}","enveloppe non reconnue"],
                         ["<!DOCTYPE foo><foo/>","doctype"],["<a/>","xml inconnu"]])refuse(x,msg);
    const cit=p.lire('\ufeffid\tlibelle\tgareid\r\n'+I+'\t"Hall ""Bas""\n Étage"\t\r\n');
    ok(cit.elements.get(I).libelle==='Hall "Bas"\n Étage',"CSV cité");
    const hist=p.lire("uuid\n"+I+"\n"+I.toUpperCase(),"",true);
    ok(hist.elements.size===1&&hist.lignes===2,"journal");
    ok(p.lire("id;uuid\n"+I+";"+J,"uuid").elements.has(J),"clé explicite");
    const obj=p.lire("FacilityRef,id_gare\nSNCF-GC:LiftEquipment:"+I+":LOC,"+J);
    const v=p.comparer(obj,p.lire(JSON.stringify([{id:I,type:"escalier_mecanique",gareid:K}])));
    ok(v.details[0].ecart==="type_different|gare_differente"&&v.compte.uuid_a_verifier===1,"conflit double");
    ok(p.exporter([{libelle_a:" =2+2"}]).includes("' =2+2"),"formule neutralisée");
    const fichiers={},ensembles={};
    for(const [k,s] of Object.entries(fixtures)){
      const buffer=Uint8Array.from(atob(s),x=>x.charCodeAt(0));
      fichiers[k]=new File([buffer],k+".gz");
      if(k.startsWith("conflit")){
        for(const h of [false,true]){
          let err=null;try{await p.fichier(fichiers[k],"",h)}catch(e){err=e.message}
          ok(err?.includes("1508 lignes, 1503 UUID distincts, 5 répétés dont 5 à la fois OK et KO"),k+" : historique "+h)
        }
        continue
      }
      ensembles[k]=await p.fichier(fichiers[k]);
      ok(ensembles[k].elements.size>2500,k+" : import");
    }
    const ex=JSON.parse($("exemple").textContent),{csv,source,quotidien,siri,netex,horaire}=ensembles;
    const r=p.comparer(source,csv),t=p.comparer(quotidien,csv),u=p.comparer(siri,netex);
    ok(JSON.stringify(ex.details)===JSON.stringify(r.details),"égalité Python-JavaScript des lignes");
    ok(JSON.stringify(ex.compte)===JSON.stringify(r.compte),"égalité Python-JavaScript du bilan");
    ok(!t.details.length&&t.compte.types_comparables===2578,"JSON et CSV quotidien");
    ok(u.compte.absents_b===5&&u.compte.types_comparables===2578,"XML");
    ok(u.details.every((x,j)=>x.uuid===ex.details[j].uuid),"mêmes cinq absents");
    ok(!p.comparer(siri,horaire).details.length,"horaire et SIRI");
    ok(p.comparer(horaire,netex).compte.gares_comparables===2578,"comparaison gares");
    const jc=p.comparer(ensembles.juin0,ensembles.juin6);
    ok(jc.compte.communs===2648&&jc.compte.rattachements_modifies===14&&jc.compte.gares_differentes===2,"séparation des changements entre clés et HORS_GARE");
    ok(jc.details.filter(q=>q.ecart==="rattachement_modifie").every(q=>!q.gare_uuid_a&&q.gare_uuid_b),"HORS_GARE non transformé en UUID");
    drop("a",fichiers.juin0);drop("b",fichiers.juin6);await wait();
    ok($("liste").children.length===16&&$("liste").textContent.includes("HORS_GARE"),"cas du 15 juin");
    $("type").value="gare_differente";emit("type");
    ok($("liste").children.length===2&&$("liste").textContent.includes("206db9cc-"),"deux changements de gare");
    $("type").value="rattachement_modifie";emit("type");ok($("liste").children.length===14,"14 HORS_GARE vers une clé");
    drop("b",fichiers.conflit_json);await wait();
    ok($("resultats").hidden&&$("erreur").textContent.includes("5 à la fois OK et KO"),"alerte du 7 août et aucun résultat résiduel");
    $("vider").click();
    drop("a",fichiers.source);ok($("resultats").hidden,"initialisation à un fichier");
    select("b",fichiers.csv);await wait();
    ok(!$("resultats").hidden&&$("sources").hidden&&$("liste").children.length===5,"deux fichiers réels");
    $("json").click();const tele=JSON.parse(await blobs.at(-1).text());
    ok(tele.compte.absents_b===5&&tele.exemple===false,"bilan téléchargé");
    $("type").value="seulement_b";emit("type");
    ok($("download").disabled&&$("liste").children.length===0,"filtre vide");
    const long="id;libelle\n"+Array.from({length:42},(_,i)=>(i+10000000)+"-0000-0000-0000-000000000000;"+(i===0?"<img onerror=x>":"X".repeat(140))).join("\n");
    select("a",file(long,"data"));select("b",file("id\n"+K,"test"));await wait();
    ok($("liste").children.length===25&&!$("pager").hidden,"pagination");
    ok(!$("liste").querySelector("img")&&$("liste").textContent.includes("<img onerror=x>"),"texte non exécuté");
    ok(document.documentElement.scrollWidth<=document.documentElement.clientWidth+1,"débordement libellé");
    $("next").click();ok($("liste").children.length===18,"page suivante");
    select("a",file("id\n"+K+"\n"+K,"double"));await wait();
    ok(!$("erreur").hidden&&$("resultats").hidden&&$("liste").children.length===0,"pas de résultat résiduel");
    $("hista").checked=true;emit("hista");await wait();
    ok($("titreResultat").textContent==="Aucun écart détecté"&&$("erreur").hidden,"journal autorisé");
    const fn=p.fichier;let enCours;
    p.fichier=(...args)=>(enCours=fn(...args));
    select("b",fichiers.csv);$("demo").click();await enCours;await Promise.resolve();
    p.fichier=fn;
    ok($("mode").textContent.includes("Exemple")&&$("liste").children.length===5,"comparaison annulée");
    URL.createObjectURL=save;
 }catch(e){errors.push(e.message+" "+String(e.stack).slice(0,320))}
 const rep=document.createElement("pre");rep.style.cssText="margin:15px;white-space:pre-wrap;overflow-wrap:anywhere";
 rep.textContent=(errors.length?"ÉCHEC":"OK")+" — "+count+" contrôles, "+errors.length+" échecs. Largeur "+document.documentElement.clientWidth+" px.\n"+errors.join("\n");
 document.body.replaceChildren(rep);window.scrollTo(0,0)
})();
