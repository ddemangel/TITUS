"use strict";
const $=id=>document.getElementById(id);
const code=$("code"), sample=$("sample"), run=$("run"), badge=$("badge");
const defaults=SAMPLES;
defaults.blank='print "Bonjour TITUS"\n';
const incidents=new Set(["stock","budget","agent","outbox","status"]);
const tips={
 stock:["Une commande, trois livraisons","Une commande de deux articles arrive trois fois. Le bloc once reconnaît son identifiant. Dans la version corrigée, remplace le dernier order-42 par order-43 pour simuler une seconde commande."],
 budget:["Peut-on se fier au solde ?","L’application dispose de 100 crédits. A puis B demandent 70 chacun, puis A revient. Le solde seul masque les tâches ajoutées sans débit. Essaie 40 dans les deux versions. Ce budget fictif fonctionne sans IA."],
 agent:["Quelle action est autorisée ?","L’opérateur signe une publication de test. Vérifier la destination demandée bloque la production. Le bloc once écarte la répétition. Seule la file locale est simulée, aucune publication ne part."],
 outbox:["Que reste-t-il après un échec ?","La route manque à la première tentative. Le bloc annule le colis avec son envoi. Au retour de la route, une relance suffit. L’envoi est mis en file, aucun transporteur n’est appelé."],
 status:["Un colis livré peut-il reculer ?","La troisième notification est plus ancienne. Le numéro de révision protège l’état du colis. Remplace la révision 2 par 4 dans les deux versions et relance."],
 orders:["Deux ou vingt carnets ?","La signature porte sur deux carnets. La commande modifiée est refusée. Le chiffre 1 indique qu’une seule ligne est enregistrée. Remplace 20 par 2 pour voir ce qui change."],
 sign:["Changer un seul caractère","Remplace 1000 par 10 dans le second message. Les deux vérifications devraient alors donner True. Observe aussi l’affichage de la clé privée."],
 encrypt:["Envoyer un autre message","Change le texte entre guillemets. Insère print envelope pour afficher le message chiffré. Relance le programme pour comparer deux enveloppes."],
 shop:["Interroger SQLite","Donne le nom Bob au dernier appel de search. Observe la différence entre le nom d’un utilisateur et une chaîne qui ressemble à une requête."],
 data:["Un aller-retour entre formats","Modifie une quantité ou le nom du premier article. La virgule du nom reste dans le même champ. Vérifie le total après conversion."],
 math:["Modifier la série","Change la borne de range. La borne supérieure est exclue. Essaie aussi fib(10) et observe le résultat de la récursion."],
 lists:["Travailler avec les listes","Modifie le nombre de carrés demandés à fill. Observe aussi comment alias et names partagent les mêmes changements."],
 users:["Manipuler un enregistrement","Modifie le nom, puis les champs de l’objet. Observe comment une fonction agit sur le même enregistrement."],
 blank:["Ta première fonction","Écris function double(n) puis, sur la ligne suivante avec deux espaces, return n * 2. Termine sans retrait par print double(21)."]
};
const workerText=WORKER_SOURCE;
const runtime=RUNTIME_PAYLOAD;
const drafts={};
let worker,busy=false,ready=false,timeout,first=true,selected="",errorLine=0,lastCode="";
const keyword=new Set("once UPDATE SET DELETE AND CASE WHEN THEN ELSE END for each in if else return print and or not true false allow type function sql try catch use database read write network key listen SELECT FROM WHERE INSERT INTO VALUES CREATE TABLE INTEGER TEXT NOT NULL DROP IF EXISTS ORDER BY".split(" "));
function color(s) {
  const frag=document.createDocumentFragment();
  function add(text,kind) {
    if(!kind) {frag.append(text); return;}
    const b=document.createElement("b"); b.className=kind; b.textContent=text;frag.append(b);
  }
  let i=0;
  while(i<s.length) {
    const start=i,c=s[i++];
    if(c==='"' || c==="'"){
      while(i<s.length && s[i]!=="\n") {
        if(s[i++]===c){if(s[i]!==c)break; i++;}
      }
      add(s.slice(start,i),"s");
    }else if(c==="#"){
      while(i<s.length && s[i]!=="\n") i++;
      add(s.slice(start,i),"c");
    }else if(/[a-z_0-9]/i.test(c)){
      while(i<s.length && /[a-z_0-9]/i.test(s[i])) i++;
      const word=s.slice(start,i);
      add(word, keyword.has(word)?"k":/\d/.test(c)?"n":s[i]==="("?"fn":"");
    }else add(c);
  }
  $("paint").replaceChildren(frag);
}
function scroll(){
  $("paint").style.transform="translate("+(-code.scrollLeft)+"px,"+(-code.scrollTop)+"px)";
  $("numbers").style.transform="translateY("+(-code.scrollTop)+"px)";
}
function position(){
  const before=code.value.slice(0,code.selectionStart).split("\n");
  $("position").textContent="Ligne "+before.length+", col. "+(before.at(-1).length+1);
}
function repaint(){
  const lines=code.value.split("\n");
  color(code.value);
  const numbers=$("numbers");
  numbers.textContent=Array.from(lines,(_,i)=>i+1).join("\n");
  if(errorLine && errorLine<=lines.length) {
    const line=document.createElement("span");line.className="err";line.textContent=errorLine;
    const all=numbers.textContent.split("\n");
    numbers.replaceChildren(...[all.slice(0,errorLine-1).join("\n")+(errorLine>1?"\n":""),line,"\n"+all.slice(errorLine).join("\n")]);
  }
  $("size").textContent=lines.filter(x=>x.trim()).length+" lignes non vides";
  if(selected==="orders"){
    $("tip").textContent=code.value.includes('[order, "42 | 2 carnets"]')?
      "Le même message et sa signature arrivent deux fois. Les deux lignes sont acceptées. Pour empêcher un doublon en production, une application doit aussi contrôler l’identifiant de commande." : tips.orders[1];
  }
  $("change").hidden=selected!=="orders"||(!code.value.includes("20 carnets") && !code.value.includes('[order, "42 | 2 carnets"]'));
  $("change").textContent=code.value.includes("20 carnets")?"Essayer avec 2 carnets":"Revenir à 20 carnets";
  scroll();position();
}
function status(text,kind=""){
  badge.className=kind;badge.textContent=text;
}
function clear(){
  errorLine=0;$("jump").hidden=true;$("result").textContent="";$("timing").textContent="";
  $("reference").textContent="";$("otherOutput").hidden=true;$("currentLabel").hidden=true;
  status(busy?"Calcul en cours":ready?"Prêt à exécuter":"Initialisation du moteur…");
}
function edit(){
  first=false;clear();repaint();
}
function choose(before=false){
  if(selected) drafts[selected]=code.value;
  selected=sample.value+(before?"-before":"");
  $("versions").hidden=!incidents.has(sample.value);
  $("before").setAttribute("aria-pressed",String(before));
  $("after").setAttribute("aria-pressed",String(!before));
  code.value=drafts[selected]??defaults[selected];
  code.setSelectionRange(0,0);code.scrollTop=0;code.scrollLeft=0;
  $("name").textContent=selected.startsWith("local")?sample.selectedOptions[0].textContent:selected+".titus";
  [$("title").textContent,$("tip").textContent]=tips[sample.value]||tips.blank;
  clear();repaint();
}
function setRunning(value){
  $("before").disabled=value;$("after").disabled=value;
  busy=value;run.classList.toggle("stop",value);
  $("verb").textContent=value?"Arrêter":"Exécuter";
  $("icon").setAttribute("href",value?"#square":"#play");
  sample.disabled=value;$("change").disabled=value;$("reset").disabled=value;$("import").disabled=value;
}
function launch(){
  if(busy){interrupt("Exécution arrêtée");return;}
  if(!ready)return;
  clear();setRunning(true);lastCode=code.value;
  const pair=sample.value+(selected===sample.value?"-before":"");
  const other=incidents.has(sample.value)?(drafts[pair]??defaults[pair]):undefined;
  status("Calcul en cours…");worker.postMessage({code:lastCode,other});
  timeout=setTimeout(()=>interrupt("Délai de 12 secondes atteint"),12000);
}
function interrupt(text){
  clearTimeout(timeout);worker.terminate();setRunning(false);boot();status(text,"err");
}
function complete({out,error,ms,other}){
  clearTimeout(timeout);setRunning(false);
  if(lastCode!==code.value){clear();return;}
  $("timing").textContent=ms.toLocaleString("fr-FR",{maximumFractionDigits:1})+" ms";
  $("result").textContent=error?out+error:(out||"Aucune sortie");
  if(other){
    const before=selected.endsWith("-before");
    $("otherOutput").hidden=false;$("currentLabel").hidden=false;
    const label=(el,early)=>{
      el.textContent=early?"Avant":"Avec correction";el.classList.toggle("early",early);
    };
    label($("currentLabel"),before);label($("otherLabel"),!before);
    $("results").append(before?$("otherOutput"):$("activeOutput"));
    $("reference").textContent=other.error?other.out+other.error:(other.out||"Aucune sortie");
  }
  const problem=error||other?.error;
  status(problem?(error?"Erreur dans le programme":"Erreur dans l’autre version"):other?"✓ Deux programmes exécutés":"✓ Exécution terminée",problem?"err":"ok");
  const line=error.match(/^line (\d+)/);
  if(line){errorLine=Number(line[1]);$("jump").textContent="Aller à la ligne "+errorLine;$("jump").hidden=false;repaint();}
}
function failed(text){
  clearTimeout(timeout);setRunning(false);ready=false;run.disabled=true;
  $("state").textContent="Moteur indisponible";status("Erreur de chargement","err");
  $("result").textContent=text;
}
function boot(){
  ready=false;run.disabled=true;
  $("state").textContent="Chargement local";$("engine").className="";
  const url=URL.createObjectURL(new Blob([workerText],{type:"text/javascript"}));
  worker=new Worker(url);
  worker.onerror=e=>failed(e.message||"Relance la page dans un navigateur récent.");
  worker.onmessage=({data})=>{
    if(data.fatal){failed(data.error);return;}
    if(data.ready) {
      URL.revokeObjectURL(url);
      ready=true;run.disabled=false;$("engine").className="ready";$("state").textContent="Moteur local";
      if(first){first=false;launch();}
      else if(badge.className!=="err")status("Prêt à exécuter");
      return;
    }
    complete(data);
  };
  worker.postMessage(runtime);
}
function pick(before){
  first=false;choose(before);
  const base=sample.value;
  if(incidents.has(base) && [base,base+"-before"].every(k=>drafts[k]===undefined || drafts[k]===defaults[k])){
    if(ready)launch();else first=true;
  }
}
sample.onchange=()=>pick(false);
$("before").onclick=()=>pick(true);
$("after").onclick=()=>pick(false);
code.oninput=edit;code.onscroll=scroll;code.onselect=position;code.onkeyup=position;code.onclick=position;
code.onkeydown=e=>{
  if(e.key==="Tab"&&!e.shiftKey){e.preventDefault();code.setRangeText("  ",code.selectionStart,code.selectionEnd,"end");edit();}
  if(e.key==="Enter"&&!e.ctrlKey&&!e.metaKey){
    const row=code.value.slice(0,code.selectionStart).split("\n").at(-1);
    let spaces=row.match(/^ */)[0];
    if(/^(if |for |function |type |else$|try$|catch )/.test(row.trim()) || row.trim().endsWith(" sql") || /^(?:\w+\s*=\s*)?once\s*\(/.test(row.trim()))spaces+="  ";
    if(spaces){e.preventDefault();code.setRangeText("\n"+spaces,code.selectionStart,code.selectionEnd,"end");edit();}
  }
};
document.addEventListener("keydown",e=>{if((e.metaKey||e.ctrlKey)&&e.key==="Enter"&&!$("help").open){e.preventDefault();launch();}});
run.onclick=launch;
$("guide").onclick=()=>$("help").showModal();
$("jump").onclick=()=>{
  const lines=code.value.split("\n");const start=lines.slice(0,errorLine-1).reduce((a,b)=>a+b.length+1,0);
  code.focus();code.setSelectionRange(start,start+(lines[errorLine-1]||"").length);
  code.scrollTop=Math.max(0,(errorLine-3)*parseFloat(getComputedStyle(code).lineHeight));position();
};
$("change").onclick=()=>{
  code.value=code.value.includes("20 carnets")?code.value.replace("20 carnets","2 carnets"):code.value.replace('[order, "42 | 2 carnets"]','[order, "42 | 20 carnets"]');
  edit();launch();
};
$("reset").onclick=()=>{code.value=defaults[selected];code.setSelectionRange(0,0);code.scrollTop=code.scrollLeft=0;edit();};
$("download").onclick=()=>{
  const link=document.createElement("a");link.download=$("name").textContent;
  link.href=URL.createObjectURL(new Blob([code.value],{type:"text/plain;charset=utf-8"}));
  link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
$("import").onclick=()=>$("file").click();
$("file").onchange=async e=>{
  const file=e.target.files[0];if(!file)return;e.target.value="";
  if(file.size>65536||!file.name.endsWith(".titus")){status("Fichier .titus de 64 Kio maximum","err");return;}
  const value=await file.text();const id="local"+Object.keys(defaults).length;
  defaults[id]=value;sample.add(new Option(file.name,id));sample.value=id;first=false;choose();
};
if(incidents.has(location.hash.slice(1))||location.hash==="#orders")sample.value=location.hash.slice(1);
choose();boot();
