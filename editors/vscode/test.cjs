// Verify registration, trust checks and CLI invocation through a small VS Code host double.
const assert=require("node:assert/strict");
const path=require("node:path"),Module=require("node:module"),fs=require("node:fs");
const commands={}, tasks=[], errors=[];
const fixture=path.resolve(__dirname,"../../titus/apps/orders/main.titus");
const doc={languageId:"titus",uri:{scheme:"file",fsPath:fixture},isDirty:false};
const vscode={
  workspace:{isTrusted:true,getWorkspaceFolder:()=>undefined,getConfiguration:()=>({get:()=>process.env.TEST_TITUS || "titus"})},
  window:{activeTextEditor:{document:doc},showErrorMessage:m=>errors.push(m)},
  commands:{registerCommand:(name,fn)=>commands[name]=fn},
  ProcessExecution:class {constructor(exe,args,opts){Object.assign(this,{exe,args,opts});}},
  Task:class {constructor(def,scope,name,source,proc){this.proc=proc;}},
  TaskScope:{Global:1},tasks:{executeTask:async t=>tasks.push(t)}
};
const original=Module._load;
Module._load=(n,...a)=>n==="vscode"?vscode:original(n,...a);
const extension=require("./extension.cjs");
Module._load=original;
const context={subscriptions:[]};
extension.activate(context);
(async()=>{
 assert.equal(context.subscriptions.length,3);
 for(const cmd of ["run","check","build"]) {
   await commands["titus."+cmd]();
   const proc=tasks.at(-1).proc;
   assert.deepEqual(proc.args,[cmd,fixture]);
   if(cmd!=="build" && process.env.TEST_TITUS) {
     const out=require("node:child_process").execFileSync(proc.exe,proc.args,proc.opts).toString();
     assert(out.includes(cmd==="run"?"2 carnets":"passed"));
   }
 }
 vscode.workspace.isTrusted=false;
 await commands["titus.run"]();assert.equal(errors.length,1);assert.equal(tasks.length,3);
 vscode.workspace.isTrusted=true;doc.isDirty=true;doc.save=async()=>false;
 await commands["titus.run"]();assert.equal(tasks.length,3);
 for(const file of ["syntax.json","language.json","snippets.json","package.json"])JSON.parse(fs.readFileSync(path.join(__dirname,file)));
 console.log("PASS VS Code host double • three commands, trusted workspace, save cancellation, JSON assets");
})().catch(err=>{console.error(err);process.exitCode=1;});
