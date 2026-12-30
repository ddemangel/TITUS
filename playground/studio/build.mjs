import { build } from "esbuild"
import { createHash } from "node:crypto"
import { readFileSync, writeFileSync, copyFileSync } from "node:fs"
const read = p => readFileSync(p,"utf8")
const worker = await build({entryPoints:["studio/worker.js"],bundle:true,format:"iife",write:false,
  target:"es2022",minify:true,legalComments:"inline",loader:{".wasm":"binary"}})
const script = read("studio/shop.js")
  .replace("COUNTER_SOURCE",()=>JSON.stringify(read("../titus/apps/shop/counter.titus")))
  .replace("WORKER_SOURCE",()=>JSON.stringify(worker.outputFiles[0].text))
  .replaceAll("</script","<\\/script")
const digest = createHash("sha256").update(script).digest("base64")
const credits = ["sql.js","@noble/post-quantum","@noble/curves","@noble/hashes"]
  .map(name=>name+"\n"+read("node_modules/"+name+"/LICENSE")).join("\n\n")
  .replaceAll("&","&amp;").replaceAll("<","&lt;")
const html = read("studio/shop.html").replace("DIGEST",digest)
  .replace("CREDITS",()=>credits).replace("SCRIPT_BODY",()=>script)
writeFileSync("../site/shop.html",html)
copyFileSync("../site/index.html","../site/studio.html")
