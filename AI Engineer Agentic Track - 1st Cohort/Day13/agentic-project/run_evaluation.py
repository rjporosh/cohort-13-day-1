"""Run both evaluation suites and produce one combined JSON report."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def run_script(filename):
    proc = subprocess.run([sys.executable, str(ROOT / filename)], capture_output=True, text=True)
    try:
        report = json.loads(proc.stdout)
    except json.JSONDecodeError:
        report = {"suite": filename, "error": "Could not parse suite output",
                  "stdout": proc.stdout[-3000:], "stderr": proc.stderr[-3000:],
                  "exit_code": proc.returncode}
    return report

def main():
    deterministic = run_script("eval_deterministic.py")
    probabilistic = run_script("eval_probabilistic.py")
    d_score = float(deterministic.get("score", 0))
    p_score = float(probabilistic.get("score", 0))
    combined_score = (d_score + p_score) / 2
    report = {
        "deterministic": deterministic,
        "probabilistic": probabilistic,
        "combined": {
            "score": round(combined_score, 4),
            "percentage": round(combined_score * 100, 2),
            "passed": bool(deterministic.get("passed") == deterministic.get("total")
                           and probabilistic.get("passed") == probabilistic.get("total")),
            "formula": "(deterministic_score + probabilistic_score) / 2"
        }
    }
    output = ROOT / "evaluation_report.json"
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"\\nSaved combined report: {output}")
    return 0 if report["combined"]["passed"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
