"use strict";
const $=id=>document.getElementById(id);
const model=COUNTER_SOURCE;
const workerText=WORKER_SOURCE;
const url=URL.createObjectURL(new Blob([workerText],{type:"text/javascript"}));
const worker=new Worker(url);
let sku="A5",qty=2,ready=false,busy=false,actions=[];
const euro=n=>(n/100).toFixed(2).replace(".",",")+" €";
function code(){
  return model.replace('sku = "A5"', 'sku = "' +sku+'"').replace("quantity = 2","quantity = "+qty)
    .replace('actions = ["send", "send", "send", "edit"]',"actions = "+JSON.stringify(actions.length ? actions : ["send"]));
}
function draw(){
 const ordered=actions.length>0;
 $("qty").textContent=qty;
 $("book").setAttribute("aria-pressed",sku==="A5");
 $("pen").setAttribute("aria-pressed",sku==="B2");
 $("selection").textContent=sku==="A5"?"Carnet A5":"Stylo B2";
 $("order").textContent=ordered?"Commande signée · WEB-42":"Signer et commander · "+euro((sku==="A5"?650:180)*qty);
 $("order").disabled=ordered||!ready||busy;
 $("minus").disabled=ordered||qty<=1;
 $("plus").disabled=ordered||qty>=3;
 $("book").disabled=$("pen").disabled=ordered;
 $("reset").disabled=busy;
 $("retry").disabled=$("edit").disabled=busy||!ordered||actions.length>=15||!ready;
 $("code").textContent=code();
}
const labels={applied:"Enregistrée",replay:"Doublon ignoré",invalid:"Signature refusée",rejected:"Stock insuffisant"};
const hints={applied:"Une seule commande en base. Essaie maintenant de renvoyer la même commande deux fois.",replay:"Le bloc once a reconnu WEB-42. Le stock et le montant n’ont pas changé.",invalid:"La quantité reçue ne correspond plus au message signé. La vérification a arrêté la commande avant l’écriture.",rejected:"Le stock ne permet pas cette réservation."};
function fail(message){
 ready=false;busy=false;$("state").textContent="Erreur";$("alert").textContent=message;draw();
}
worker.onerror=e=>fail(e.message||"Recharge la page dans un navigateur récent.");
worker.onmessage=({data})=>{
 if(data.error||data.fatal)return fail(data.error||data.fatal);
 if(data.ready){URL.revokeObjectURL(url);ready=true;$("state").textContent="Moteur local prêt";draw();return;}
 const output=data.out.trim().split("\n"),nums=output.splice(-4).map(Number);
 if(nums.length!==4||!nums.every(Number.isFinite)||output.length!==actions.length||output.some(x=>!Object.hasOwn(labels,x)))return fail("Résultat inattendu.");
 const [books,pens,sales,total]=nums;
 $("books").textContent=books+" en stock";$("pens").textContent=pens+" en stock";
 $("sales").textContent=sales;$("total").textContent=euro(total);
 $("history").replaceChildren();
 output.forEach((value,i)=>{
   const line=document.createElement("div");line.className="entry "+value;
   line.textContent="Envoi "+(i+1)+(actions[i]==="edit"?" · "+qty+" → "+(qty+1):"");
   const detail=document.createElement("span");detail.textContent=labels[value];
   line.appendChild(detail);$("history").prepend(line);
 });
 $("hint").textContent=hints[output.at(-1)];
 busy=false;draw();
};
function send(...next){
 if(!ready||busy)return;actions.push(...next);busy=true;draw();worker.postMessage({sku,qty,actions});
}
$("book").onclick=()=>{sku="A5";draw()};$("pen").onclick=()=>{sku="B2";draw()};
$("plus").onclick=()=>{qty++;draw()};$("minus").onclick=()=>{qty--;draw()};
$("order").onclick=()=>send("send");$("retry").onclick=()=>send("send","send");$("edit").onclick=()=>send("edit");
$("reset").onclick=()=>{
 actions=[];$("history").replaceChildren();$("hint").textContent="Choisis l’article et la quantité pour un nouvel essai.";
 $("sales").textContent="0";$("total").textContent=euro(0);
 $("books").textContent="10 en stock";$("pens").textContent="15 en stock";draw();
};
$("copy").onclick=async()=>{
 try{await navigator.clipboard.writeText(code());$("copy").textContent="Copié";}
 catch{const s=window.getSelection();s.selectAllChildren($("code"));$("copy").textContent="Texte sélectionné";}
 setTimeout(()=>$("copy").textContent="Copier",1800);
};
draw();
worker.postMessage({init:true});
