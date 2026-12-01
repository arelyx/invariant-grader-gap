import json,collections,glob,sys
for p in sorted(glob.glob('out/*.jsonl')):
    rs=[json.loads(l) for l in open(p)]
    s=sorted(r['seconds'] for r in rs)
    print(p,len(rs),dict(collections.Counter(r['verdict'] for r in rs)),'median s',s[len(s)//2] if s else None)
