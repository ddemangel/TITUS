// Optional integration check. Run with vscode-textmate and vscode-oniguruma on NODE_PATH.
const assert=require("node:assert/strict"), fs=require("node:fs"),path=require("node:path");
const vs=require("vscode-textmate"), onig=require("vscode-oniguruma");
const root=path.resolve(__dirname,"..");
async function main(){
  await onig.loadWASM(fs.readFileSync(require.resolve("vscode-oniguruma/release/onig.wasm")));
  const registry=new vs.Registry({
    onigLib:Promise.resolve({createOnigScanner:src=>new onig.OnigScanner(src),
      createOnigString:str=>new onig.OnigString(str)}),
    loadGrammar:async name=>name==="source.titus"?
      vs.parseRawGrammar(fs.readFileSync(path.join(root,"editors/vscode/syntax.json"),"utf8"),"syntax.json"):null
  });
  const grammar=await registry.loadGrammar("source.titus"), scopes=new Set();
  for(const entry of ["examples","titus/apps"]){
    for(const f of fs.readdirSync(path.join(root,entry),{recursive:true}).filter(x=>x.endsWith(".titus"))){
      let state=vs.INITIAL;
      for(const line of fs.readFileSync(path.join(root,entry,f),"utf8").split("\n")){
        const r=grammar.tokenizeLine(line,state);state=r.ruleStack;
        for(const t of r.tokens)scopes.add(t.scopes.at(-1));
      }
    }
  }
  for(const scope of ["keyword.control","keyword.other.sql","constant.numeric","string.quoted.double","support.function","variable.other.member","comment.line.number-sign"]){
    assert(scopes.has(scope+".titus"),scope);
  }
  registry.dispose();
  console.log("PASS VS Code TextMate and Oniguruma • examples and application sources");
}
main().catch(e=>{console.error(e);process.exitCode=1;});
