"""Task-cluster bootstrap and paired comparisons for complete balanced studies."""
import math
import random
from collections import defaultdict
from statistics import mean

def groups(rows):
    by=defaultdict(list)
    seen=set()
    for r in rows:
        key=(r["task"],r["sample"])
        if key in seen:
            raise ValueError("Duplicate trial")
        seen.add(key)
        by[r["task"]].append(r)
    return dict(by)

def task_values(rows,k):
    from .benchmark import pass_at_k
    out={}
    for task,g in groups(rows).items():
        n=len(g)
        c=sum(r["initial"]["holdout"]["passed"] for r in g)
        f=sum(r["final"]["holdout"]["passed"] for r in g)
        out[task]={"pass_at_1":c/n,"pass_at_k":pass_at_k(n,c,k),
                   "final_pass":f/n,"repair_lift":(f-c)/n}
    return out

def interval(values,seed=2026,reps=5000):
    if len(values)<5:
        return {"estimate":mean(values) if values else None,"low":None,"high":None,
                "tasks":len(values),"reason":"Fewer than five task clusters"}
    rng=random.Random(seed)
    n=len(values)
    xs=sorted(mean(rng.choices(values,k=n)) for _ in range(reps))
    return {"estimate":mean(values),"low":xs[math.floor(.025*(reps-1))],
            "high":xs[math.ceil(.975*(reps-1))],"tasks":n,
            "degenerate":len(set(values))==1}

def confidence(rows,k,seed=2026,reps=5000):
    v=task_values(rows,k)
    return {name:interval([v[t][name] for t in sorted(v)],seed,reps)
            for name in ("pass_at_1","pass_at_k","final_pass","repair_lift")}

def compare_models(a,b,k,seed=2026,reps=5000):
    x,y=task_values(a,k),task_values(b,k)
    if set(x)!=set(y) or { (r["task"],r["sample"]) for r in a }!={ (r["task"],r["sample"]) for r in b }:
        raise ValueError("Models must have matching complete trial grids")
    return {name:interval([y[t][name]-x[t][name] for t in sorted(x)],seed,reps)
            for name in ("pass_at_1","pass_at_k","final_pass","repair_lift")}
