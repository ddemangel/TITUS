# Extension locale TITUS

Ouvrir un dossier de confiance puis une source `.titus`. Cette extension JavaScript s’exécute dans l’hôte VS Code et appelle directement le binaire configuré dans `titus.executable`. Utiliser un chemin absolu et conserver le dossier `lib` de la distribution. Pour un essai depuis les sources, ouvrir ce dossier dans VS Code comme extension en développement.

Les commandes exécutent, contrôlent ou compilent le document enregistré. La commande **Check diagnostics as JSON** demande `check --json` et montre le résultat dans la tâche. Une compilation vise un nom voisin sans extension sous POSIX ou un fichier `.exe` sous Windows. TITUS refuse d’écraser une sortie existante.

Le test `node editors/vscode/test.cjs` simule les services de l’éditeur. Définir `TEST_TITUS` avec le chemin absolu du binaire pour lancer également les contrôles et l’exemple de commandes sur Linux. L’éditeur et Node sont facultatifs pour TITUS.
