# hash Wonda-preprocessed code and a sample query for every instance (to compare insight vs lake)
import sys, json, hashlib
sys.path.insert(0, sys.argv[1])
import paths, queries
out = {}
for i in json.load(open(paths.DATA / "instances.json")):
    p = queries.build_program(i["original_program"])
    q = queries.correctness_query(p, i["marker"], "x >= 0")
    out[i["id"]] = hashlib.md5((p.pp_code + "\0" + q).encode()).hexdigest()
json.dump(out, sys.stdout)
