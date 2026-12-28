"""Check historical CLI behavior, track the evidence still awaiting human review."""

import difflib
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "contracts"
REQUIRED = {
    "full_self_hosting",
    "supported_platforms",
    "stable_specification",
    "independent_security_audit",
}


def verify(launcher, version):
    expected = "".join(
        (CONTRACTS / name).read_text(encoding="utf-8")
        for name in ("demos-0.3.0a4.txt", "meter-0.4.0a1.txt")
    )
    actual = subprocess.run(
        [*launcher, "demo", "all"],
        check=True,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        text=True,
        timeout=180,
    ).stdout
    if actual != expected:
        delta = difflib.unified_diff(
            expected.splitlines(),
            actual.splitlines(),
            fromfile="contract",
            tofile="demo all",
            lineterm="",
        )
        raise SystemExit("\n".join(delta))
    review = json.loads((CONTRACTS / "review.json").read_text(encoding="utf-8"))
    if review["version"] != version or set(review["evidence"]) != REQUIRED:
        raise SystemExit("review version or scope differs")
    missing = []
    for name, evidence in review["evidence"].items():
        if evidence is None:
            missing.append(name)
            continue
        path = (CONTRACTS / evidence["file"]).resolve()
        if (
            not path.is_relative_to(CONTRACTS)
            or not path.is_file()
            or path.stat().st_size == 0
            or hashlib.sha256(path.read_bytes()).hexdigest() != evidence["sha256"]
        ):
            raise SystemExit("missing or changed evidence for " + name)
    return {
        "matched_demos": actual.count("──\n"),
        "stdout_sha256": hashlib.sha256(actual.encode()).hexdigest(),
        "evidence_complete": not missing,
        "open": missing,
        "review": "Manual assessment required. File presence cannot certify a release.",
    }


if __name__ == "__main__":
    cli = [sys.executable, "-m", "titus"]
    version = subprocess.check_output([*cli, "--version"], cwd=ROOT, text=True).strip().split()[-1]
    print(json.dumps(verify(cli, version), indent=2))
