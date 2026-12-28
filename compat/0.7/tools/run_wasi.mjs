// Run a trusted TITUS WASI build. No project directory or environment is exposed.
import { readFile } from "node:fs/promises";
import { WASI } from "node:wasi";
if (process.argv.length !== 3) throw new Error("Usage: node tools/run_wasi.mjs program.wasm");
const wasi = new WASI({ version: "preview1", args: [], env: {}, preopens: {} });
const mod = await WebAssembly.compile(await readFile(process.argv[2]));
const instance = await WebAssembly.instantiate(mod, wasi.getImportObject());
process.exitCode = wasi.start(instance);
