# TITUS • Local tools

Install the local VSIX from the Extensions panel and open a trusted folder with a saved .titus file. Set titus.executable in your user settings to the full executable path if TITUS is installed in a virtual environment. In the Command Palette, search for TITUS and choose Run file, Check native subset or Build native executable. Check and Build accept the native subset. Use Run for JSON, CSV, HTTP and file operations.

Type titus-once, titus-orders, titus-signature, titus-encrypt or titus-jsoncsv for a complete example. A run saves the active document and starts a process in its folder. No background execution. Experimental tools for TITUS 0.7.0.

**Verify portable file** runs a trusted example through the TITUS interpreter, CPython bytecode, generated Python and the TITUS source recovered through Python and Rust. It requires the Python installation of TITUS. To build and execute native code and Rust as well, run `titus verify file.titus` in a terminal with the toolchains installed.

## Package the extension locally

With Node.js, npm and the VS Code extension packaging tool `vsce` installed, run the following commands from the repository root. The resulting local extension has its own version. No Marketplace access is required to install the VSIX in VS Code.

```bash
node editors/vscode/test.cjs
cd editors/vscode
vsce package --no-dependencies --allow-missing-repository --pre-release -o ../titus-language-0.7.0.vsix
```
