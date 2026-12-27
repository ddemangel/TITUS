import { build } from "esbuild";
import { createHash } from "node:crypto";
import { gzipSync } from "node:zlib";
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
const read = f=>readFileSync(f,"utf8");
const {outputFiles} = await build({entryPoints:["studio/worker.js"],bundle:true,format:"esm",write:false,
  target:"es2022",minify:true,legalComments:"inline"});
const files = {};
for(const name of ["__init__", "_version", "syntax", "interpreter", "packages", "values", "data", "sql"])
  files[name+".py"]=read("../titus/"+name+".py");
files["crypto.py"]=read("studio/crypto.py");
const base="node_modules/pyodide/";
const assets={};
for(const name of ["pyodide.mjs","pyodide.asm.mjs","pyodide.asm.wasm","python_stdlib.zip"])
  assets[name]=gzipSync(readFileSync(base+name),{level:9}).toString("base64");
const payload={files,assets,bridge:read("studio/bridge.py"),lock:JSON.parse(read(base+"pyodide-lock.json"))};
const samples={orders:read("../titus/apps/orders/main.titus")};
for (const name of ["sign","encrypt","shop","math","lists","users"]) samples[name]=read("../examples/"+name+".titus");
for(const example of ["stock","budget","agent","outbox","status"]){
  samples[example]=read("../titus/apps/"+example+"/main.titus");
  samples[example+"-before"]=read("../titus/apps/"+example+"/before.titus");
}
samples.data=read("studio/data.titus");
const script = read("studio/ui.js")
  .replace("WORKER_SOURCE",()=>JSON.stringify(outputFiles[0].text))
  .replace("RUNTIME_PAYLOAD",()=>JSON.stringify(payload))
  .replace("SAMPLES",()=>JSON.stringify(samples))
  .replaceAll("</script","<\\/script");
const digest=createHash("sha256").update(script).digest("base64");
const licenses=["@noble/post-quantum","@noble/ciphers","@noble/hashes","@noble/curves"]
  .map(name=>name+"\n"+read("node_modules/"+name+"/LICENSE"))
  .concat([read("../LICENSE"),read("studio/MPL-2.0.txt"),read("studio/PSF.txt")]).join("\n\n")
  .replaceAll("&","&amp;").replaceAll("<","&lt;");
const html=read("studio/index.html").replace("DIGEST",digest).replace("STYLESHEET",()=>read("studio/styles.css"))
  .replace("CREDITS",()=>licenses).replace("SCRIPT_BODY",()=>script);
mkdirSync("../site",{recursive:true});
writeFileSync("../site/studio.html",html);
writeFileSync("../titus/studio.html",html);
console.log("TITUS Studio • "+Buffer.byteLength(html)+" bytes");
const checkout=read("studio/shop.js")
  .replace("COUNTER_SOURCE",()=>JSON.stringify(read("../titus/apps/shop/counter.titus")))
  .replace("WORKER_SOURCE",()=>JSON.stringify(outputFiles[0].text))
  .replace("RUNTIME_PAYLOAD",()=>JSON.stringify(payload)).replaceAll("</script","<\\/script");
const storefront=read("studio/shop.html")
  .replace("DIGEST",createHash("sha256").update(checkout).digest("base64"))
  .replace("CREDITS",()=>licenses).replace("SCRIPT_BODY",()=>checkout);
writeFileSync("../site/shop.html",storefront);
writeFileSync("../TITUS-Boutique.html",storefront);
