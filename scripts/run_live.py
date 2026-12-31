"""Run two live scenarios against the MCP server and local Ollama; save the real output."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from investigator import investigate  # noqa: E402

# Run one after the other so that model timings are not distorted by contention.
runs = [investigate(log_id) for log_id in ("checkout_pool_timeout", "login_stale_element")]
output = {"recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "runs": runs}
(ROOT / "results" / "live_results.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
for run in runs:
    print(run["log_id"], run["timing"], json.dumps(run["analysis"], indent=2))
