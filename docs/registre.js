// Aucune requête : les lignes utiles du manifeste sont intégrées à la page.
(() => {
  const jours = JSON.parse(document.querySelector("#serie").textContent);
  const titres = document.documentElement.lang === "fr";
  const t = (fr,en) => titres ? fr : en;
  const zone = document.querySelector("#affiche");
  const boutons = Array.from(document.querySelectorAll(".days button"));
  const n = x => Number(x).toLocaleString(t("fr-FR","en-GB"));
  function choisir(b) {
    for(const autre of boutons) autre.setAttribute("aria-pressed", String(b===autre));
    const r=jours[b.dataset.jour];
    zone.querySelector("h3").textContent=b.dataset.titre;
    zone.querySelector("#jour").hidden=!r;
    zone.querySelector("#manquant").hidden=!!r;
    if(!r) return;
    const set=(id,texte)=>document.getElementById(id).textContent=texte;
    set("totalA",n(r.a));set("totalB",n(r.b));set("difference",n(r.a-r.b));
    set("effectif", t(r.h.length+" extraits SNCF · "+r.n+" relevés déclarés dans le fichier quotidien",
                        r.h.length+" SNCF snapshots · "+r.n+" readings reported in the daily file"));
    set("apres", t("Après filtrage : "+n(r.att)+" UUID attendus. Écart : "+n(r.reste)+".",
                   "After filtering: "+n(r.att)+" IDs expected. Difference: "+n(r.reste)+"."));
    set("passages", t("Entrées : "+n(r.entrees)+" · Sorties : "+n(r.sorties),
                       "Entries: "+n(r.entrees)+" · Exits: "+n(r.sorties)));
    const fichiers=document.getElementById("fichiers");
    fichiers.replaceChildren();
    for(const [titre,url] of [...r.h,["Train Nomade · JSON",r.q],[t("Annuaire · CSV","Directory · CSV"),r.ann]]){
      const lien=document.createElement("a");
      lien.href=url;lien.textContent=titre;lien.rel="noreferrer";fichiers.append(lien," ");
    }
  }
  for(const [i,b] of boutons.entries()){
    b.onclick=()=>choisir(b);
    b.onkeydown=e=>{
      const pas={ArrowRight:1,ArrowLeft:-1,ArrowDown:9,ArrowUp:-9}[e.key];
      if(pas && boutons[i+pas]){
        e.preventDefault();boutons[i+pas].focus();choisir(boutons[i+pas]);
      }
    };
  }
  const exemple = document.getElementById("montrer24");
  exemple.hidden=false;
  exemple.onclick=()=>{
    const jour = boutons.find(b=>b.dataset.jour==="2026-11-24");
    choisir(jour);jour.focus({preventScroll:true});
    document.querySelector(".band").scrollIntoView({block:"center"});
  };
  choisir(boutons[boutons.length-1]);
})();
