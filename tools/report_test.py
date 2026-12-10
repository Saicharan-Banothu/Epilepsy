"""Builds a realistic simulated play history and writes both PDF reports (structure-checked).

Run: .venv/Scripts/python.exe tools/report_test.py OUTDIR [--empty]
"""
import datetime
import os
import random
import re
import sys

from testkit import app  # noqa: E402
from ca import reports, exercises as ex  # noqa: E402
from ca.cognitive import catalog  # noqa: E402

out = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(out, exist_ok=True)
empty = "--empty" in sys.argv
rng = random.Random(4)
sv = app.save
sv["player_name"] = "Pixel"
cog = app.cog

if not empty:
    from sim_history import simulate
    simulate(app, rng)

for kind, fn in (("parent", reports.parent_pdf), ("therapist", reports.therapist_pdf)):
    data = fn(app)
    path = os.path.join(out, f"{kind}{'_empty' if empty else ''}.pdf")
    open(path, "wb").write(data)
    # structure checks: header, xref offsets point at objects, trailer
    assert data.startswith(b"%PDF-1.4"), "bad header"
    m = re.search(rb"startxref\n(\d+)\n%%EOF", data)
    assert m, "no startxref"
    xref = int(m.group(1))
    assert data[xref:xref + 4] == b"xref", "startxref does not point at xref"
    offs = [int(x) for x in re.findall(rb"(\d{10}) 00000 n", data)]
    for i, o in enumerate(offs):
        assert data[o:o + len(f"{i + 1} 0 obj")] == f"{i + 1} 0 obj".encode(), f"object {i + 1} offset wrong"
    pages = len(re.findall(rb"/Type /Page /Parent", data))
    print(f"{kind}: {len(data) // 1024} KB, {pages} pages, {len(offs)} objects -> {path}")
print("OK")
