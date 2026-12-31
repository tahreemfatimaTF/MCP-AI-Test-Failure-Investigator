"""Scan project files and all commits for secrets, personal data, internal URLs and denylisted names.

Also rejects real test artefacts (traces, screenshots, HAR files), credential files, MCP client
configuration, and any log that is not on the server allowlist and marked [SYNTHETIC].

Private terms (for example a company name) go in the untracked .scan-denylist file, one per line.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mcp_server import ALLOWED_LOGS  # noqa: E402

ALLOWED = {p.relative_to(ROOT).as_posix() for p in ALLOWED_LOGS.values()}
PATTERNS = {
    "token": r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-\w{8,}",
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY",
    "assigned secret": r"(?i)(password|passwd|secret|api_?key|token)\s*[:=]\s*['\"][^'\"]{6,}",
    "email": r"\b[\w.+-]+@(?!users\.noreply\.github\.com)[\w-]+\.[A-Za-z]{2,}\b(?<!noreply@anthropic\.com)",
    "user path": r"(?i)[a-z]:[\\/]+users[\\/]+\w+|/(home|Users)/\w+",
    "internal url": r"(?i)https?://(10\.\d|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|[\w.-]+\.(internal|local|corp|intranet|lan)\b)",
}
FORBIDDEN_FILES = re.compile(
    r"(?i)(\.(zip|har|trace|png|jpe?g|gif|webp|webm|mp4|pem|key|pfx)$|(^|/)\.env|secrets\.toml$"
    r"|(^|/)\.?mcp[\w-]*\.json$|claude_desktop_config|playwright-report/|test-results/)")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8", "replace")


def main() -> int:
    patterns = dict(PATTERNS)
    denylist = ROOT / ".scan-denylist"
    terms = [t.strip() for t in denylist.read_text(encoding="utf-8").splitlines() if t.strip()] if denylist.exists() else []
    if terms:
        patterns["denylisted term"] = "(?i)" + "|".join(map(re.escape, terms))
    files = [f for f in git("ls-files", "-co", "--exclude-standard", "-z").split("\0") if f and (ROOT / f).is_file()]
    sources = {f: (ROOT / f).read_text(encoding="utf-8", errors="replace") for f in files}
    has_commits = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True).returncode == 0
    if has_commits:
        sources["commit history"] = git("log", "--all", "-p", "--format=%an <%ae>%n%cn <%ce>%n%B")
    hits = [(where, name) for where, text in sources.items() for name, p in patterns.items() if re.search(p, text)]
    history = git("log", "--all", "--name-only", "--format=").splitlines() if has_commits else []
    hits += [(f, "forbidden file type") for f in sorted({*files, *history}) if f and FORBIDDEN_FILES.search(f)]
    hits += [(f, "log that is not allowlisted and synthetic") for f in files if f.endswith(".log")
             and (f not in ALLOWED or not sources[f].startswith("[SYNTHETIC]"))]
    for where, name in hits:
        print(f"FOUND {name} in {where}")
    print(f"Scanned {len(files)} files, commits: {'yes' if has_commits else 'none yet'}, "
          f"private terms: {len(terms)}, findings: {len(hits)}")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
