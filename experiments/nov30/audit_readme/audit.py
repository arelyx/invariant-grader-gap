import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, re, collections, glob
B=_REPO+'/'
def jl(p):
    out=[]
    for i,l in enumerate(open(p)):
        l=l.strip()
        if l: out.append(json.loads(l))
    return out
inst=json.load(open(B+'data/instances.json'))
ids=[x['id'] for x in inst]; assert len(set(ids))==len(ids)
RX=re.compile(r'counter\s*\+\+\s*\)?\s*<\s*(\d+)')
caps={}; multi=0
for x in inst:
    m=RX.findall(x['original_program'])
    if m:
        s=set(int(v) for v in m)
        if len(s)>1: multi+=1; print('MULTI caps',x['id'],s)
        caps[x['id']]=[int(v) for v in m]
kept=set(i for i in ids if i not in caps)
capfirst={i:v[0] for i,v in caps.items()}
cap20=set(i for i,v in capfirst.items() if v>=20)
cap20max=set(i for i,v in caps.items() if max(v)>=20)
cap20min=set(i for i,v in caps.items() if min(v)>=20)
trips=json.load(open(B+'experiments/nov23/x_trips/trips_final.json'))
more=set(i for i,v in trips.items() if v.get('10')=='more')
print('loops',len(ids),'capped',len(caps),'kept',len(kept),'cap>=20 (first)',len(cap20),'max',len(cap20max),'min',len(cap20min),'more@10',len(more), 'trips keys',len(trips), 'missing from trips',len(set(ids)-set(trips)), 'extra', len(set(trips)-set(ids)))
print('cap values among >=20:',collections.Counter(capfirst[i] for i in cap20))
print('trips@10 values:',collections.Counter(v.get('10') for v in trips.values()))
print('cap20 & more:',len(cap20&more),'of',len(cap20))
print('kept status@10:',collections.Counter(trips.get(i,{}).get('10','MISSING') for i in kept))
sets=[('all',set(ids)),('kept259',kept),('cap>=20',cap20),('more155',more)]

def cheapmap(paths):
    d=collections.defaultdict(dict); dup=0; conflict=0
    for p in paths:
        for r in jl(p):
            k=int(r['k'])
            if k in d[r['cid']]:
                dup+=1
                if d[r['cid']][k]!=r['verdict']: conflict+=1
            d[r['cid']][k]=r['verdict']   # last wins
    return d,dup,conflict

def cells(wrong, cheap, label):
    # wrong: list of (cid, instance)
    out=[]
    for name,S in sets:
        w=[c for c,i in wrong if i in S]
        a=[c for c in w if cheap.get(c,{}).get(10)=='ACCEPT']
        nok=[c for c in w if 10 not in cheap.get(c,{})]
        out.append('%s: %d of %d (no k=10 row: %d)'%(name,len(a),len(w),len(nok)))
    print(label,' | '.join(out))

# ---- base models
tot=[]; totcheap={}
for tag in ['llama32_1b_f16','qwen25coder15_f16','qwen3_17b_f16']:
    R=B+'experiments/nov23/x_lake/results/'
    cand=jl(R+'cand_%s.jsonl'%tag)
    cids=[c['cid'] for c in cand]; assert len(set(cids))==len(cids),tag
    cheap,dup,conf=cheapmap([R+'cheap_%s.jsonl'%tag])
    full={}; fdup=0
    for r in jl(R+'full_%s.jsonl'%tag):
        k=(r['instance'],r['invariant'])
        if k in full and full[k]!=r['full_correct']: fdup+=1
        full[k]=r['full_correct']
    f2={}
    for r in jl(R+'full2x_%s.jsonl'%tag):
        f2[(r['instance'],r['invariant'])]=r['full_correct_2x']
    valid=[c for c in cand if c.get('valid') and c.get('invariant') is not None]
    wrong=[]; nover=0; main=0; rerun=0
    for c in valid:
        k=(c['instance'],c['invariant'])
        a=full.get(k); b=f2.get(k)
        if a=='FALSE': main+=1
        elif b=='FALSE': rerun+=1
        if a=='FALSE' or b=='FALSE': wrong.append((c['cid'],c['instance']))
        if a is None: nover+=1
    print('\n',tag,'cands',len(cand),'valid',len(valid),'wrong',len(wrong),'(main',main,'rerun-only',rerun,') valid w/o full row',nover,'cheap dup',dup,'conflict',conf,'full conflicting dup',fdup,
          'full verdicts',collections.Counter(full.values()),'2x',collections.Counter(f2.values()))
    cells(wrong,cheap,tag)
    tot+=wrong; totcheap.update(cheap)
cells(tot,totcheap,'\nBASE TOTAL')

# ---- 11 Nov
G=B+''
cand=[]
for p in sorted(glob.glob(G+'data/candidates*.jsonl')): cand+=jl(p)
cids=[c['cid'] for c in cand]; print('\nnov11 cands',len(cand),'unique cids',len(set(cids)),collections.Counter((c['batch'],c['model']) for c in cand))
full={}
for p in sorted(glob.glob(G+'results/full_*.jsonl')):
    for r in jl(p): full[(r['instance'],r['invariant'])]=r['full_correct']
cheap,dup,conf=cheapmap(sorted(glob.glob(G+'results/cheap_*.jsonl')))
print('cheap files',sorted(glob.glob(G+'results/cheap_*.jsonl')),'dup',dup,'conf',conf)
retry={}
for r in jl(B+'experiments/nov23/x_undecided/retry.jsonl'): retry[(r['instance'],r['invariant'])]=r['retry_verdict']
print('retry verdicts',collections.Counter(retry.values()))
ptr=set(r['cid'] for r in jl(B+'experiments/nov23/x_pointer/the23.jsonl')); print('ptr',len(ptr), 'in cands', len(ptr&set(cids)))
wrong=[]; wrong_noptr_excl=[]; main=0; rr=0; undec=0
for c in cand:
    if not c.get('valid') or c.get('invariant') is None: continue
    k=(c['instance'],c['invariant'])
    a=c.get('full_correct') if c['batch']=='single' else full.get(k)
    if a is None and c['batch']=='single': a=full.get(k)
    b=retry.get(k)
    isw = a=='FALSE' or b=='FALSE'
    if a=='FALSE': main+=1
    elif b=='FALSE': rr+=1
    if isw:
        wrong_noptr_excl.append((c['cid'],c['instance']))
        if c['cid'] not in ptr: wrong.append((c['cid'],c['instance']))
print('main FALSE',main,'rerun-only FALSE',rr,'wrong incl ptr',len(wrong_noptr_excl),'excl ptr',len(wrong))
cells(wrong,cheap,'NOV11 (ptr set aside)')
cells(wrong_noptr_excl,cheap,'NOV11 (ptr kept, for reference)')
acc=[(c,i) for c,i in wrong if cheap.get(c,{}).get(10)=='ACCEPT']
print('accepted-wrong instances:',collections.Counter(i for c,i in acc))
