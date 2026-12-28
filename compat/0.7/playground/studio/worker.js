import { ml_dsa65 } from "@noble/post-quantum/ml-dsa.js";
import { ml_kem768 } from "@noble/post-quantum/ml-kem.js";
import { gcm } from "@noble/ciphers/aes.js";
import { hkdf } from "@noble/hashes/hkdf.js";
import { sha256 } from "@noble/hashes/sha2.js";
import { bytesToHex, hexToBytes, concatBytes } from "@noble/hashes/utils.js";

const utf8 = s => new TextEncoder().encode(s);
const label = utf8("TITUS/1:ML-KEM-768+HKDF-SHA256+AES-256-GCM");
const prefix = "titus1.";
const keys = [];
function raw(text, size) {
  if (text.length !== size * 2 || text.toLowerCase() !== text) throw Error("encoding");
  return hexToBytes(text);
}
function aead(secret, kem, iv, text, seal) {
  const key = hkdf(sha256, secret, undefined, label, 32);
  try {
    const cipher = gcm(key, iv, concatBytes(label, kem));
    return seal ? cipher.encrypt(text) : cipher.decrypt(text);
  } finally { key.fill(0); secret.fill(0); }
}
self.titusPQ = {
  generate(kind) { return keys.push((kind === "dsa" ? ml_dsa65 : ml_kem768).keygen()) - 1; },
  publicKey(id) { return bytesToHex(keys[id].publicKey); },
  sign(text,id) { return bytesToHex(ml_dsa65.sign(utf8(text), keys[id].secretKey)); },
  verify(text,sig,pub) {
    try { return ml_dsa65.verify(raw(sig,3309), utf8(text), raw(pub,1952)); }
    catch { return false; }
  },
  encrypt(text, pub) {
    const {cipherText,sharedSecret} = ml_kem768.encapsulate(raw(pub,1184));
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const box = aead(sharedSecret,cipherText,iv,utf8(text),true);
    return prefix + bytesToHex(concatBytes(cipherText,iv,box));
  },
  decrypt(text, id) {
    if (!text.startsWith(prefix) || text.length < 2239) throw Error("packet");
    const packet=raw(text.slice(prefix.length), (text.length-prefix.length)/2);
    const kem=packet.subarray(0,1088), iv=packet.subarray(1088,1100);
    const secret=ml_kem768.decapsulate(kem,keys[id].secretKey);
    return new TextDecoder("utf-8",{fatal:true,ignoreBOM:true}).decode(aead(secret,kem,iv,packet.subarray(1100),false));
  }
};
let evaluate;
async function setup({assets, files, bridge, lock}) {
  const unpack = async (data) => {
    const bytes=Uint8Array.from(atob(data), c => c.charCodeAt(0));
    const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
    return new Uint8Array(await new Response(stream).arrayBuffer());
  };
  const local = {};
  await Promise.all(Object.keys(assets).map(async name => {local[name]=await unpack(assets[name]);}));
  async function module(name) {
    const url=URL.createObjectURL(new Blob([local[name]], {type:"text/javascript"}));
    try { return await import(url); } finally { URL.revokeObjectURL(url); }
  }
  const {loadPyodide}=await module("pyodide.mjs");
  const {default:createPyodideModule}=await module("pyodide.asm.mjs");
  // Only serve the two embedded runtime resources. No fallback to a remote URL.
  self.fetch=async (url) => {
    const path=new URL(url).pathname.slice(1);
    if(!["pyodide.asm.wasm","python_stdlib.zip"].includes(path)) throw Error("offline");
    const type=path.endsWith("wasm") ? "application/wasm" : "application/zip";
    return new Response(local[path], {headers: {"Content-Type":type}});
  };
  const py=await loadPyodide({indexURL:"https://titus.invalid/",createPyodideModule,lockFileContents:lock});
  py.FS.mkdirTree("/home/pyodide/titus");
  for (const [file,code] of Object.entries(files)) py.FS.writeFile("/home/pyodide/titus/"+file,code);
  py.runPython(bridge);
  evaluate=py.globals.get("evaluate");
  for (const k in local) delete local[k];
}
self.onmessage=async({data})=>{
  try {
    if(data.assets) {await setup(data); postMessage({ready:true}); return;}
    if(data.code.length>65536) throw Error("Limit: 64 KiB");
    const start=performance.now();
    const result=JSON.parse(evaluate(data.code));
    if(data.other!==undefined) result.other=JSON.parse(evaluate(data.other));
    postMessage({...result,ms:performance.now()-start});
  } catch(e) {postMessage({fatal:true,error:String(e).slice(-600)});}
  finally { for(const key of keys)key.secretKey.fill(0); keys.length=0; }
};
