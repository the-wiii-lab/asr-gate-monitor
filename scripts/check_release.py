"""Check the source distribution in a Git checkout or a clean extracted archive."""
import csv
import itertools
from pathlib import Path
import re
import subprocess
import tomllib
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
FILES = set("""
.gitattributes
.github/ISSUE_TEMPLATE/reproduction.md
.github/workflows/check.yml
.gitignore
CITATION.cff
CONTRIBUTING.md
Cargo.lock
Cargo.toml
LICENSE
README.md
REPRODUCING.md
docs/stream.svg
examples/replay.rs
examples/stream.rs
examples/witness.rs
experiments/geometry.py
experiments/requirements.txt
experiments/synthetic.py
results/synthetic.csv
scripts/check_release.py
scripts/stream_figure.py
src/lib.rs
tests/no_alloc.rs
tests/public_api.rs
""".split())
SKIP = {".git", ".venv", "__pycache__", "target"}


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def files():
    if (ROOT / ".git").exists():
        data = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        return set(data.decode("utf-8").rstrip("\0").split("\0"))
    return {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*")
            if p.is_file() and not SKIP.intersection(p.relative_to(ROOT).parts)}


def check_links(path, text):
    links = re.findall(r'\]\(([^)]+)\)|(?:src|href)="([^"]+)"', text)
    for markdown, html in links:
        url = markdown or html
        if url.startswith(("https://github.com/", "https://raw.githubusercontent.com/")):
            continue
        dest, _, anchor = url.partition("#")
        target = (path.parent / dest).resolve() if dest else path
        require(target.is_relative_to(ROOT) and target.relative_to(ROOT).as_posix() in FILES,
                f"Broken or external link in {path.name}: {url}")
        if anchor:
            headings = re.findall(r"^#+ (.+)$", target.read_text(encoding="utf-8"), re.MULTILINE)
            require(anchor in {h.lower().replace(" ", "-") for h in headings},
                    f"Missing heading in {url}")


def check_chart():
    allowed = {"svg", "title", "desc", "rect", "g", "text", "path", "polyline", "circle"}
    for node in ElementTree.parse(ROOT / "docs/stream.svg").iter():
        require(node.tag.rsplit("}", 1)[-1] in allowed, "Unexpected SVG element")
        for key, value in node.attrib.items():
            require(not key.lower().startswith("on") and "href" not in key.lower()
                    and "url(" not in value.lower(), "Unexpected SVG attribute")


def check_results():
    with (ROOT / "results/synthetic.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    scenarios = ("iid", "predictable", "A1", "A2", "A3", "A4", "A5")
    pairs = itertools.product(scenarios, ("M1", "M2", "M3", "M4"))
    require([(row["scenario"], row["method"]) for row in rows] == list(pairs),
            "Unexpected scenario or method")
    for row in rows:
        alarms = int(row["alarms"])
        require(int(row["streams"]) == 400 and 0 <= alarms <= 400 and
                float(row["rate_pct"]) == alarms / 4, "Inconsistent alarm counts")


def main():
    actual = files()
    require(actual == FILES, f"Distribution differs from manifest: {sorted(actual ^ FILES)}")
    for name in sorted(actual):
        path = ROOT / name
        require(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(ROOT)
                and path.stat().st_size < 500_000, f"Unexpected file: {name}")
        text = path.read_text(encoding="utf-8")
        require("\0" not in text and not re.search(
            r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|[A-Za-z]:[\\/]Users[\\/]|"
            r"-----BEGIN [^-\n]*PRIVATE KEY|(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{20,}",
            text), f"Inspect {name} for sensitive information")
        if path.suffix == ".md":
            check_links(path, text)
        if path.suffix == ".py":
            compile(text, name, "exec")
    package = tomllib.loads((ROOT / "Cargo.toml").read_text(encoding="utf-8"))["package"]
    citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8").splitlines()
    require(package["license"] == "MIT" and "license: MIT" in citation and
            (ROOT / "LICENSE").read_text(encoding="utf-8").startswith("MIT License\n"),
            "Inconsistent license")
    for key, field in (("version", "version"), ("repository", "repository-code")):
        require(f'{field}: "{package[key]}"' in citation, f"Check {field} in CITATION.cff")
    check_chart()
    check_results()
    print(f"Checked {len(actual)} files, local links, chart, metadata and 28 synthetic rows.")


if __name__ == "__main__":
    main()
