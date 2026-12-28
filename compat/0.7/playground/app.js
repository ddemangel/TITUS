import { ml_dsa65 } from "@noble/post-quantum/ml-dsa.js";
import { ml_kem768 } from "@noble/post-quantum/ml-kem.js";
import initSqlJs from "sql.js";
import wasmBinary from "sql.js/dist/sql-wasm-browser.wasm";

const $ = (id) => document.getElementById(id);
const buttons = Array.from(document.querySelectorAll("[data-tab]"));
const enc = new TextEncoder();
const utf8 = (text) => enc.encode(text);
const bool = (value) => (value ? "True" : "False");
const concat = (a, b) => {
  const bytes = new Uint8Array(a.length + b.length);
  bytes.set(a);
  bytes.set(b, a.length);
  return bytes;
};
let fr = true,
  mode = "sign",
  source = "",
  revision = 0,
  sqlite;
const tr = (a, b) => (fr ? a : b);
function content() {
  return {
    sign: {
      label: "Signature",
      tag: "ML-DSA-65",
      title: tr("Le message a-t-il changé ?", "Has the message changed?"),
      info: tr(
        "Signez le premier texte, puis vérifiez les deux avec la même signature. Un seul caractère modifié suffit à changer le résultat.",
        "Sign the first text and verify both with the same signature. Even one changed character makes a difference.",
      ),
      a: tr("Ordre à signer", "Order to sign"),
      b: tr("Ordre à vérifier", "Order to verify"),
      defaults: fr
        ? ["Payer 10 € à Alice", "Payer 1 000 € à Alice"]
        : ["Pay Alice €10", "Pay Alice €1,000"],
      action: tr("Signer et vérifier", "Sign and verify"),
      hint: tr(
        "Essayez deux textes identiques, puis ajoutez un espace au second.",
        "Try two identical texts, then add a space to the second one.",
      ),
    },
    encrypt: {
      label: tr("Chiffrement", "Encryption"),
      tag: "ML-KEM-768 + AES-256-GCM",
      title: tr(
        "Un message pour un destinataire",
        "A message for one recipient",
      ),
      info: tr(
        "ML-KEM établit un secret partagé. AES-GCM chiffre le texte et en vérifie l’intégrité lors de la lecture.",
        "ML-KEM establishes a shared secret. AES-GCM encrypts the text and checks its integrity on decryption.",
      ),
      a: tr("Message", "Message"),
      defaults: [
        tr("Rendez-vous à Menton à 18 h.", "Meet me in Menton at 6 pm."),
        " ",
      ],
      action: tr("Chiffrer et déchiffrer", "Encrypt and decrypt"),
      hint: tr(
        "Relancez sans modifier le texte. Une nouvelle clé et un nouvel aléa produisent un autre résultat chiffré.",
        "Run it twice. A fresh key and fresh randomness change the ciphertext each time.",
      ),
    },
    shop: {
      label: tr("Requête SQL", "SQL query"),
      tag: "SQLite · bind",
      title: tr("Que reçoit la base ?", "What reaches the database?"),
      info: tr(
        "La table contient Alice et Bob. TITUS transmet la valeur de {name} séparément à SQLite. Essayez un nom, puis une saisie qui ressemble à du SQL.",
        "The table holds Alice and Bob. TITUS sends {name} to SQLite as a separate value. Try a name, then an input that looks like SQL.",
      ),
      a: tr("Nom recherché", "Name to look up"),
      defaults: ["' OR '1'='1", ""],
      action: tr("Lancer la recherche", "Run query"),
      hint: tr(
        "Les apostrophes restent des données. Le bouton de test reprend l’exemple du projet.",
        "Quotes remain data. The test button uses the project's original example.",
      ),
    },
  }[mode];
}

function quote(s) {
  const cleaned = s
    .replaceAll("\u0000", "")
    .replace(/[\u000B\u000C\u001C-\u001E\u0085\u2028\u2029]/gu, " ");
  return (
    '"' +
    cleaned.replaceAll('"', '""').replaceAll("{", "{{").replaceAll("}", "}}") +
    '"'
  );
}
function textInput(el) {
  return el.value.replace(
    /[\u0000\u000B\u000C\u001C-\u001E\u0085\u2028\u2029]/gu,
    " ",
  );
}
function example() {
  const a = quote(textInput($("first"))),
    b = quote(textInput($("second")));
  if (mode === "sign")
    return [
      "keys = signing_keys()",
      "order = " + a,
      "other = " + b,
      "",
      "proof = sign(order, keys.private)",
      "print verify(order, proof, keys.public)",
      "print verify(other, proof, keys.public)",
      "print keys.private",
    ];
  if (mode === "encrypt")
    return [
      "keys = encryption_keys()",
      "message = " + a,
      "",
      "box = encrypt(message, keys.public)",
      "print box",
      "print decrypt(box, keys.private)",
      "print keys.private",
    ];
  return [
    'allow database ":memory:"',
    'db = database(":memory:")',
    "db sql",
    "  CREATE TABLE users (name TEXT NOT NULL)",
    "db sql",
    "  INSERT INTO users VALUES ('Alice'), ('Bob')",
    "",
    "name = " + a,
    "rows = db sql",
    "  SELECT name FROM users WHERE name = {name}",
    "print len(rows)",
  ];
}
function span(parent, klass, value) {
  const el = document.createElement("span");
  el.className = klass;
  el.textContent = value;
  parent.append(el);
}
function display() {
  revision++;
  const lines = example();
  source = lines.join("\n") + "\n";
  $("code").replaceChildren();
  lines.forEach((s, i) => {
    const row = document.createElement("div");
    row.className = "line";
    span(row, "num", String(i + 1));
    const code = document.createElement("code");
    for (const t of s.matchAll(
      /"(?:""|[^"])*"|'(?:''|[^'])*'|\b[a-zA-Z_]+\b|./gu,
    )) {
      const word = t[0];
      const cls = "\"'".includes(word[0])
        ? "str"
        : [
              "allow",
              "sql",
              "print",
              "SELECT",
              "FROM",
              "WHERE",
              "INSERT",
              "INTO",
              "VALUES",
              "CREATE",
              "TABLE",
              "NOT",
              "NULL",
              "TEXT",
            ].includes(word)
          ? "kw"
          : s[t.index + word.length] === "("
            ? "fn"
            : "";
      span(code, cls, word);
    }
    row.append(code);
    $("code").append(row);
  });
  $("result").textContent = tr(
    "Paramètres modifiés. Relancez le test.",
    "Inputs changed. Run again to update the result.",
  );
  $("status").className = "wait";
  $("status").textContent = tr("En attente", "Pending");
  $("go").disabled = false;
}

async function derive(secret, label) {
  const key = await crypto.subtle.importKey("raw", secret, "HKDF", false, [
    "deriveKey",
  ]);
  return crypto.subtle.deriveKey(
    { name: "HKDF", hash: "SHA-256", salt: new Uint8Array(32), info: label },
    key,
    { name: "AES-GCM", length: 256 },
    false,
    ["encrypt", "decrypt"],
  );
}
async function measure(tab, a, b) {
  if (tab === "sign") {
    const keys = ml_dsa65.keygen();
    try {
      const signature = ml_dsa65.sign(utf8(a), keys.secretKey);
      const verify = (s) =>
        bool(ml_dsa65.verify(signature, utf8(s), keys.publicKey));
      return [
        tr("Ordre original     ", "Original order    ") + verify(a),
        tr("Second ordre       ", "Second order      ") + verify(b),
        tr("Clé privée         ", "Private key       ") + "<secret>",
      ];
    } finally {
      keys.secretKey.fill(0);
    }
  }
  if (tab === "encrypt") {
    const keys = ml_kem768.keygen();
    const { cipherText, sharedSecret } = ml_kem768.encapsulate(keys.publicKey);
    const recipient = ml_kem768.decapsulate(cipherText, keys.secretKey);
    try {
      const label = utf8("TITUS/1:ML-KEM-768+HKDF-SHA256+AES-256-GCM");
      const iv = crypto.getRandomValues(new Uint8Array(12));
      const params = {
        name: "AES-GCM",
        iv,
        additionalData: concat(label, cipherText),
        tagLength: 128,
      };
      const boxed = await crypto.subtle.encrypt(
        params,
        await derive(sharedSecret, label),
        utf8(a),
      );
      const plain = await crypto.subtle.decrypt(
        params,
        await derive(recipient, label),
        boxed,
      );
      const recovered = new TextDecoder().decode(plain);
      if (recovered !== a) throw new Error("round trip");
      const hex = [...cipherText.slice(0, 12)]
        .map((v) => v.toString(16).padStart(2, "0"))
        .join("");
      return [
        tr("Extrait       ", "Excerpt       ") + "titus1." + hex + "…",
        tr("Déchiffré     ", "Decrypted     ") + recovered,
        tr("Clé privée    ", "Private key   ") + "<secret>",
      ];
    } finally {
      keys.secretKey.fill(0);
      sharedSecret.fill(0);
      recipient.fill(0);
    }
  }
  sqlite ??= initSqlJs({ wasmBinary });
  const SQL = await sqlite,
    db = new SQL.Database();
  try {
    db.run("CREATE TABLE users (name TEXT NOT NULL)");
    db.run("INSERT INTO users VALUES ('Alice'), ('Bob')");
    const stmt = db.prepare("SELECT name FROM users WHERE name = ?");
    const names = [];
    try {
      stmt.bind([a]);
      while (stmt.step()) names.push(stmt.get()[0]);
    } finally {
      stmt.free();
    }
    return [
      "SELECT name FROM users WHERE name = ?",
      tr("Valeur liée    ", "Bound value    ") + JSON.stringify(a),
      tr("Lignes         ", "Rows           ") +
        names.length +
        (names.length ? "  →  " + names.join(", ") : ""),
    ];
  } finally {
    db.close();
  }
}

async function run() {
  const id = ++revision;
  $("go").disabled = true;
  $("status").textContent = "…";
  try {
    const lines = await measure(
      mode,
      textInput($("first")),
      textInput($("second")),
    );
    if (id !== revision) return;
    $("status").className = "";
    $("status").textContent = tr("✓ Exécuté", "✓ Completed");
    $("result").textContent = lines.join("\n");
  } catch (error) {
    if (id !== revision) return;
    $("status").textContent = tr("Erreur", "Error");
    $("result").textContent = tr(
      "Opération indisponible. Utilisez un navigateur récent en HTTPS ou ouvrez le fichier HTML localement.",
      "Operation unavailable. Use a recent browser over HTTPS or open the HTML file locally.",
    );
    console.error(error);
  } finally {
    if (id === revision) $("go").disabled = false;
  }
}

function render(reset = true) {
  document.documentElement.lang = fr ? "fr" : "en";
  const c = content();
  const labels = {
    hero: tr("La sécurité en quelques lignes.", "Security in a few lines."),
    subtitle: tr(
      "Modifiez les valeurs, lancez le test et emportez le code TITUS.",
      "Change the inputs, run the test and take the TITUS code with you.",
    ),
    lang: tr("EN", "FR"),
    install: tr("Installer TITUS", "Install TITUS"),
    local: tr("Exécution locale", "Runs locally"),
    title: c.title,
    tag: c.tag,
    info: c.info,
    labelA: c.a,
    labelB: c.b || "",
    hint: c.hint,
    filename: mode + ".titus",
    term: tr("Résultat", "Output"),
    more: tr("Fonctionnement ↗", "How it works ↗"),
    disclosure: tr(
      "Cette démo exécute trois scénarios en JavaScript et WebAssembly sur votre appareil. Téléchargez le code pour l’exécuter avec TITUS.",
      "This demo runs three scenarios locally in JavaScript and WebAssembly. Download the source to run it with TITUS.",
    ),
    helpText: tr(
      "Depuis le dossier du projet décompressé, avec Python 3.11 ou plus récent sur macOS ou Linux, lancez ces commandes.",
      "From the unpacked project on macOS or Linux, use Python 3.11 or later and run these commands.",
    ),
    commands:
      "python3 -m venv .venv\nsource .venv/bin/activate\npython -m pip install .\ntitus examples/" +
      mode +
      ".titus",
    helpNext: tr(
      "Pour rejouer vos propres valeurs, téléchargez le fichier et passez son chemin à la commande titus. Le guide français détaille la compilation native.",
      "To replay your inputs, download the file and pass its path to titus. The manual also covers native compilation.",
    ),
    creditsText: tr(
      "Les calculs ML-DSA et ML-KEM utilisent Noble. Web Crypto fournit HKDF et AES-GCM. SQLite tourne en mémoire avec sql.js. Le code affiché est généré pour TITUS. La démo ne lit aucun fichier de clés et ne conserve pas vos valeurs. Utilisez des données fictives.",
      "Noble computes ML-DSA and ML-KEM. Web Crypto supplies HKDF and AES-GCM. SQLite runs in memory using sql.js. The displayed source is generated for TITUS. The demo reads no key files and saves no inputs. Use sample data.",
    ),
  };
  Object.entries(labels).forEach(([id, text]) => ($(id).textContent = text));
  $("lang").lang = fr ? "en" : "fr";
  buttons.forEach((btn, i) => {
    btn.setAttribute("aria-pressed", String(mode === btn.dataset.tab));
    btn.querySelector("span").textContent = [
      "Signature",
      tr("Chiffrement", "Encryption"),
      tr("Requête SQL", "SQL query"),
    ][i];
  });
  for (const [id, title] of Object.entries({
    go: c.action,
    reset: tr("Réinitialiser", "Reset"),
    download: tr("Télécharger", "Download"),
    copy: tr("Copier", "Copy"),
  })) {
    $(id).querySelector("span").textContent = title;
    $(id).title = title;
    $(id).setAttribute("aria-label", title);
  }
  if (reset) {
    $("first").value = c.defaults[0];
    $("second").value = c.defaults[1];
  }
  $("secondrow").hidden = mode !== "sign";
  $("options").replaceChildren();
  function choice(label, fn) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label;
    button.onclick = () => {
      fn();
      display();
      run();
    };
    $("options").append(button);
  }
  if (mode === "sign")
    choice(tr("Rendre les textes identiques", "Match both texts"), () => {
      $("second").value = $("first").value;
    });
  if (mode === "shop")
    for (const [title, value] of [
      ["Alice", "Alice"],
      ["Bob", "Bob"],
      [tr("Tester l’injection", "Try injection"), c.defaults[0]],
    ])
      choice(title, () => {
        $("first").value = value;
      });
  display();
  run();
}
buttons.forEach((btn) => {
  btn.onclick = () => {
    mode = btn.dataset.tab;
    render();
  };
});
$("inputs").onsubmit = (e) => {
  e.preventDefault();
  run();
};
$("inputs").oninput = display;
$("lang").onclick = () => {
  fr = !fr;
  render(false);
};
$("reset").onclick = () => render();
$("download").onclick = () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([source], { type: "text/plain;charset=utf-8" }),
  );
  a.download = mode + ".titus";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
};
$("copy").onclick = async () => {
  const label = $("copy").querySelector("span");
  try {
    await navigator.clipboard.writeText(source);
    label.textContent = tr("Copié", "Copied");
  } catch {
    window.prompt(tr("Copier le code", "Copy code"), source);
  }
  setTimeout(() => {
    label.textContent = tr("Copier", "Copy");
  }, 1400);
};
for (const id of ["install", "more"]) {
  $(id).onclick = () => {
    $("help").hidden = id !== "install";
    $("credits").hidden = id !== "more";
    $("modalTitle").textContent = $(id).textContent.replace(" ↗", "");
    $("modal").showModal();
  };
}
$("close").onclick = () => $("modal").close();
render();
