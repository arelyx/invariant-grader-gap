import json
C={json.loads(l)['cid']:json.loads(l) for l in open('check/check30_candidates.jsonl')}
ch={}
for l in open('check/cheap_check.jsonl'):
    r=json.loads(l); ch.setdefault(r['cid'],{})[r['k']]=(r['verdict'],r['seconds'],r.get('carried',False))
fu={(r['instance'],r['invariant']):r for r in map(json.loads,open('check/full_check.jsonl'))}
mis=0; n=0
for cid,c in C.items():
    e=ch.get(cid,{}); got=''.join(e[k][0][0] if k in e else '?' for k in (1,2,5,10,20,50))
    rec=''.join(c['rec_cheap'][str(k)][0] for k in (1,2,5,10,20,50))
    f=fu.get((c['instance'],c['invariant']))
    fg=f['full_correct'] if f else '?'
    bad = got!=rec or (f is not None and fg!=c['rec_full'])
    mis+=bad; n+= f is not None
    print(c['group'][:8], rec, got, c['rec_full'], fg, f['t_correct'] if f else '', 'MISMATCH' if bad else '')
print('UA finished', n, 'of 30; mismatches', mis)
