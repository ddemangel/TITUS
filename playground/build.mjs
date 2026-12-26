import { build } from "esbuild";
import { createHash } from "node:crypto";
import { readFileSync, mkdirSync, writeFileSync } from "node:fs";
const read = (path) => readFileSync(path, "utf8");
const { outputFiles } = await build({
  entryPoints: ["app.js"],
  bundle: true,
  format: "iife",
  write: false,
  target: "es2022",
  minify: true,
  legalComments: "inline",
  loader: { ".wasm": "binary" },
});
const script = outputFiles[0].text.replaceAll("</script", "<\\/script");
const digest = createHash("sha256").update(script).digest("base64");
const licenses = [
  "sql.js",
  "@noble/post-quantum",
  "@noble/curves",
  "@noble/hashes",
]
  .map((name) => name + "\n" + read("node_modules/" + name + "/LICENSE"))
  .join("\n\n")
  .replaceAll("&", "&amp;")
  .replaceAll("<", "&lt;");
const html = read("template.html")
  .replace("SCRIPT_HASH", digest)
  .replace(
    "LOGO_BYTES",
    readFileSync("../assets/titus.webp").toString("base64"),
  )
  .replace("APP_STYLE", () => read("style.css"))
  .replace("THIRD_PARTY", () => licenses)
  .replace("APP_SCRIPT", () => script);
mkdirSync("../site", { recursive: true });
writeFileSync("../site/index.html", html);
console.log("TITUS offline lab built • " + Buffer.byteLength(html) + " bytes");
