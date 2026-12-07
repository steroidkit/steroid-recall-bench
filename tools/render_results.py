"""Render a results page: report template + report_data.json -> RESULTS.html (no model calls).

  python -m tools.render_results --template report/template-0.4.4.html --data results/0.4.4/report_data.json --out results/0.4.4/RESULTS.html
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    data = json.dumps(json.loads(Path(a.data).read_text()), separators=(",", ":")).replace("</", "<\\/")   # safe inside <script>
    tpl = Path(a.template).read_text()
    assert tpl.count("__DATA__") == 1
    Path(a.out).write_text(tpl.replace("__DATA__", data))
    print("wrote", a.out)
