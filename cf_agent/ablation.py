"""Paired analysis on identical initial candidates; no new model requests."""
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

def rate(n,d):
    return n/d if d else None

def paired(rows):
    n=len(rows)
    a=sum(bool(r["initial"]["holdout"]["passed"]) for r in rows)
    b=sum(bool(r["final"]["holdout"]["passed"]) for r in rows)
    gains=sum(not r["initial"]["holdout"]["passed"] and r["final"]["holdout"]["passed"] for r in rows)
    losses=sum(r["initial"]["holdout"]["passed"] and not r["final"]["holdout"]["passed"] for r in rows)
    calls=[c for r in rows for c in r["calls"] if c["kind"]=="repair"]
    usage=[c["usage"] for c in calls if c["usage"] is not None]
    # Exact two-sided McNemar test; descriptive only when trials cluster by task.
    d=gains+losses
    p=min(1.0,2*sum(math.comb(d,i) for i in range(min(gains,losses)+1))/2**d) if d else 1.0
    return {"tasks":len({r["task"] for r in rows}),"candidates":n,
            "baseline_passes":a,"repaired_passes":b,"baseline_rate":rate(a,n),
            "repaired_rate":rate(b,n),"delta_pp":100*(b-a)/n if n else None,
            "gains":gains,"regressions":losses,"unchanged":n-gains-losses,
            "repair_calls":len(calls),"extra_model_ms":sum(c["ms"] for c in calls),
            "extra_tokens":sum(u["total_tokens"] for u in usage) if usage and len(usage)==len(calls) else None,
            "repair_calls_with_usage":len(usage),"mcnemar_descriptive_p":p}

def analyze(rows,tasks):
    meta={t["id"]:t for t in tasks}
    topics=defaultdict(list);difficulty=defaultdict(list)
    seen=set()
    for r in rows:
        k=(r["task"],r["sample"])
        if k in seen or r["task"] not in meta:
            raise ValueError("Duplicate or unknown trial")
        seen.add(k)
        t=meta[r["task"]]
        topics[t.get("topic","unknown")].append(r)
        difficulty[t.get("difficulty","unclassified")].append(r)
    return {"overall":paired(rows),"by_topic":{k:paired(v) for k,v in sorted(topics.items())},
            "by_difficulty":{k:paired(v) for k,v in sorted(difficulty.items())},
            "note":"Same initial candidates and holdout cases. No-feedback baseline reuses initial evaluation. Repair feedback uses development only. McNemar p is descriptive; trials within tasks may be dependent."}

def list_reports(root):
    """Only completed reports in the dedicated local benchmark directory."""
    root=Path(root)
    if not root.is_dir(): return []
    reports=[]
    for d in sorted(root.iterdir(),key=lambda p:p.name):
        if not d.is_dir() or d.is_symlink() or (d/"incomplete.json").exists(): continue
        try:
            def read(name):
                p=d/name
                if p.is_symlink() or p.stat().st_size>8*1024*1024:
                    raise ValueError("Unexpected report file")
                return json.loads(p.read_text(encoding="utf-8"))
            config=read("config.json")
            metrics=read("metrics.json")
            ablation=read("ablation.json")
            if config.get("mode") not in ("fixture","live") or not isinstance(ablation.get("overall"),dict):
                continue
            reports.append({"id":d.name,"config":config,"metrics":metrics,"ablation":ablation})
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            continue
        if len(reports)>=30: break
    return reports


def list_studies(root):
    """Read completed v0.9 studies, never start a model request."""
    root=Path(root)
    if not root.is_dir():
        return []
    items=[]
    for d in sorted(root.iterdir(),key=lambda p:p.name,reverse=True):
        if not d.is_dir() or d.is_symlink() or (d/"incomplete.json").exists():
            continue
        try:
            p=d/"comparison.json"
            if p.is_symlink() or p.stat().st_size>8*1024*1024:
                continue
            data=json.loads(p.read_text(encoding="utf-8"))
            models=data["models"]
            if not isinstance(models,dict) or not 1<=len(models)<=5:
                continue
            if any(not isinstance(v["confidence"],dict) or not isinstance(v["metrics"],dict) for v in models.values()):
                continue
            items.append({"id":d.name,"models":models,"comparisons":data["comparisons"],"budget":data["budget"]})
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            continue
        if len(items)>=20:
            break
    return items
