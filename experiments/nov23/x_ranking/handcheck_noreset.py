"""Case 3 (inner loop of nested_delay_notd2_1, SIZE - c) with the reset statement removed."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, sys
sys.path.insert(0, _REPO + "/experiments/nov23/x_ranking")
import tools
code = open("handcheck/case3.c").read()
assert code.count("    __r_seen = 0;\n") == 1
code = code.replace("    __r_seen = 0;\n", "    /* reset removed */\n", 1)
open("handcheck/case3_noreset.c", "w").write(code)
BOUNDS = [1, 2, 5, 10, 20, 21, 50]
es = {k: tools.esbmc(code, k, 30, save=f"handcheck/case3_noreset_esbmc_k{k}.txt")["verdict"] for k in BOUNDS}
ua = tools.uautomizer(code, 120, save="handcheck/case3_noreset_ua.txt")
r = {"case": "3_noreset", "expr": "SIZE - c", "note": "reset removed: must fail on 2nd entry", "esbmc": es, "ua": ua}
print(json.dumps(r)); open("handcheck/summary_noreset.json", "w").write(json.dumps(r) + "\n")
