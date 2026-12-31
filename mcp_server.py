"""MCP server (stdio) exposing read-only tools over allowlisted synthetic data."""
import json
import re
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

DATA = Path(__file__).resolve().parent / "data"
KB_FILE = DATA / "knowledge_base.json"

# The only log files the server can open. Callers pass a key, never a path.
ALLOWED_LOGS = {
    "checkout_pool_timeout": DATA / "logs" / "checkout_pool_timeout.log",
    "login_stale_element": DATA / "logs" / "login_stale_element.log",
    "invoice_timezone": DATA / "logs" / "invoice_timezone.log",
}
STOPWORDS = {"the", "and", "for", "with", "not", "was", "are", "from", "test", "error", "fail", "info", "warn"}

mcp = MCPServer("test-failure-investigator", log_level="WARNING")


def tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z]{3,}|\d{3}", text.lower())} - STOPWORDS


@mcp.tool()
def list_failure_logs() -> dict[str, Any]:
    """List the ids of the synthetic failure logs that can be retrieved."""
    return {"log_ids": sorted(ALLOWED_LOGS)}


@mcp.tool()
def get_failure_log(log_id: str) -> dict[str, Any]:
    """Return one allowlisted synthetic test failure log as numbered lines."""
    path = ALLOWED_LOGS.get(log_id)
    if path is None:
        raise ToolError("log_id is not on the allowlist")
    lines = path.read_text(encoding="utf-8").splitlines()
    return {"log_id": log_id, "lines": [{"ref": f"L{n}", "text": t} for n, t in enumerate(lines, 1)]}


@mcp.tool()
def search_knowledge_base(query: str, limit: int = 2) -> dict[str, Any]:
    """Rank troubleshooting articles by keyword overlap with the query."""
    wanted = tokens(query[:4000])
    scored = []
    for article in json.loads(KB_FILE.read_text(encoding="utf-8")):
        score = len(wanted & tokens(f"{article['title']} {article['symptoms']}"))
        if score:
            scored.append({**article, "score": score})
    scored.sort(key=lambda a: (-a["score"], a["id"]))
    return {"articles": scored[: max(1, min(limit, 5))]}


if __name__ == "__main__":
    mcp.run("stdio")
