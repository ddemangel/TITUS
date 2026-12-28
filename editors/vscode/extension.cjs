const vscode = require("vscode");
const path = require("node:path");

function activate(context) {
  for (const command of ["run", "check", "build", "verify"]) {
    const action = vscode.commands.registerCommand("titus." + command, async () => {
      const doc = vscode.window.activeTextEditor?.document;
      if (!vscode.workspace.isTrusted || !doc || doc.languageId !== "titus" ||
          doc.uri.scheme !== "file" || !doc.uri.fsPath.endsWith(".titus")) {
        return vscode.window.showErrorMessage("TITUS requires a trusted local .titus file.");
      }
      if (doc.isDirty && !(await doc.save())) return;
      const exe = vscode.workspace.getConfiguration("titus").get("executable", "titus");
      const source = doc.uri.fsPath;
      const args = [command === "verify" ? "check" : command, source];
      if (command === "verify") args.push("--json");
      if (command === "build") args.push("-o",source.slice(0,-6)+(process.platform==="win32"?".exe":""));
      const execution = new vscode.ProcessExecution(exe, args, {cwd:path.dirname(source)});
      const task = new vscode.Task({type:"titus",command,file:source},
        vscode.workspace.getWorkspaceFolder(doc.uri) || vscode.TaskScope.Global,
        command + " " + path.basename(source), "TITUS", execution, []);
      await vscode.tasks.executeTask(task);
    });
    context.subscriptions.push(action);
  }
}
module.exports = {activate};
