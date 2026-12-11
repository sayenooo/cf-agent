"""Budget-controlled, preregistered multi-model evaluation on historical practice."""
import argparse
import hashlib
import itertools
import json
import random
from pathlib import Path
from .benchmark import ROOT, validate, trial, aggregate, render, render_study, write, Live
from .ablation import analyze
from .budget import Budget, money, positive
from .statistics_eval import confidence, compare_models
from .training import public_api

def validate_plan(plan,tasks):
    models=plan["models"]
    if not isinstance(models,list) or not 1<=len(models)<=5 or any(not isinstance(m,str) or not m.strip() for m in models) or len(set(models))!=len(models):
        raise ValueError("Specify 1–5 distinct model IDs")
    n,k,r=plan["n"],plan["k"],plan["repairs"]
    if any(type(v) is not int for v in (n,k,r)) or not 1<=k<=n<=10 or not 0<=r<=5:
        raise ValueError("Invalid candidate budget")
    if plan["language"] not in ("cpp","kotlin") or not .1<=plan["timeout"]<=10:
        raise ValueError("Invalid language or timeout")
    budget=plan["budget"]
    if set(budget["rates_per_million"])!=set(models):
        raise ValueError("Provide exactly one rate pair per model")
    for m in models:
        for key in ("input","output"):
            if not money(budget["rates_per_million"][m][key]):
                raise ValueError("Enter current positive token prices")
    initial=len(tasks)*n*len(models)
    reserve=positive(budget["reserve_input_tokens"],"reserve_input_tokens")+positive(budget["max_output_tokens"],"max_output_tokens")
    worst_calls=initial*(1+r)
    worst_usd=sum((money(budget["rates_per_million"][m]["input"])*budget["reserve_input_tokens"]+
                   money(budget["rates_per_million"][m]["output"])*budget["max_output_tokens"])*len(tasks)*n*(1+r)/1000000 for m in models)
    fits=(worst_calls<=positive(budget["max_calls"],"max_calls") and worst_calls*reserve<=positive(budget["max_tokens"],"max_tokens") and worst_usd<=money(budget["max_usd"]))
    return {"models":models,"tasks":len(tasks),"initial_calls":initial,"maximum_calls":worst_calls,
            "maximum_reserved_tokens":worst_calls*reserve,"maximum_estimated_usd":str(worst_usd),
            "full_worst_case_fits":fits,"note":"Configured token reservations and user-supplied rates; not a provider billing guarantee."}

def report_text(result):
    lines=["# Multi-model evaluation","","Only complete matched grids are reported. Finite public historical tasks, not judge acceptance.","",
           "| Model | Pass@1 | Pass@k | Final success | Repair lift |","|---|---:|---:|---:|---:|"]
    def cell(ci):
        est=ci["estimate"]
        if ci["low"] is None:return f"{est:.1%} (CI unavailable)"
        return f"{est:.1%} [{ci['low']:.1%}, {ci['high']:.1%}]"
    for model,r in result["models"].items():
        c=r["confidence"]
        lines.append("| "+model.replace("|","\\|")+" | "+" | ".join(cell(c[k]) for k in ("pass_at_1","pass_at_k","final_pass","repair_lift"))+" |")
    lines.extend(["","## Paired differences (second minus first)",""])
    for c in result["comparisons"]:
        lines.append("- "+c["second"]+" vs "+c["first"]+": final pass difference "+cell(c["confidence"]["final_pass"]))
    lines.extend(["","## Budget accounting", "", f"Calls: {result['budget']['calls']}; accounted tokens: {result['budget']['accounted_tokens']}; estimated USD: {result['budget']['estimated_usd']}.", "", "## Method and limits",
                  "95% percentile bootstrap resamples whole task clusters (5,000 repetitions; fixed seed). Intervals reflect variation over this curated task set, not independent token samples or all programming tasks. Degenerate intervals may be misleading; fewer than five clusters receive no interval. Pairwise comparisons are descriptive and not adjusted for multiplicity.",
                  "Same tasks, candidate count, language, repair budget and local runner. Model calls are interleaved in a fixed seeded order. The repair policy sees development failures only. Public tasks may be memorized.",
                  "Token prices are supplied by the user and are not a provider invoice.",""])
    return "\n".join(lines)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan",type=Path,required=True)
    p.add_argument("--manifest",type=Path,default=ROOT/"benchmarks"/"practice_v2.json")
    p.add_argument("--out",type=Path)
    p.add_argument("--execute",action="store_true")
    p.add_argument("--practice",action="store_true")
    a=p.parse_args()
    plan=json.loads(a.plan.read_text(encoding="utf-8"))
    raw=a.manifest.read_bytes()
    tasks=validate(json.loads(raw))
    preview=validate_plan(plan,tasks)
    print(json.dumps(preview,indent=2))
    if not a.execute:
        return 0
    if not a.practice or not a.out or not preview["full_worst_case_fits"]:
        p.error("Execution requires --practice, fresh --out and full worst-case budget")
    contests=public_api("contest.list",gym="false")
    finished={c["id"] for c in contests if c.get("phase")=="FINISHED"}
    from .core import parse_problem
    if any(parse_problem(t["url"])[0] not in finished for t in tasks):
        p.error("Every contest must be verified finished")
    a.out.mkdir(parents=True)
    write(a.out/"plan.json",plan)
    write(a.out/"manifest.json",json.loads(raw))
    write(a.out/"provenance.json",{"manifest_sha256":hashlib.sha256(raw).hexdigest(),
         "plan_sha256":hashlib.sha256(a.plan.read_bytes()).hexdigest(),"bootstrap_seed":2026,"order_seed":2026,"bootstrap_reps":5000})
    budget=Budget(plan["budget"],a.out/"budget.jsonl")
    rows={m:[] for m in plan["models"]}
    try:
        providers={m:Live(m,budget) for m in plan["models"]}
        rng=random.Random(2026)
        for t in tasks:
            for i in range(plan["n"]):
                order=list(plan["models"])
                rng.shuffle(order)
                for m in order:
                    j=plan["models"].index(m)
                    rows[m].append(trial(t,i,plan["language"],providers[m],a.out/f"model-{j}"/t["id"]/str(i),plan["repairs"],plan["timeout"]))
                    write(a.out/"trials.json",rows)
        result={"models":{},"comparisons":[],"budget":budget.summary()}
        for m,r in rows.items():
            result["models"][m]={"metrics":aggregate(r,plan["k"],plan["repairs"]),
                "confidence":confidence(r,plan["k"]),"ablation":analyze(r,tasks)}
        for m1,m2 in itertools.combinations(rows,2):
            result["comparisons"].append({"first":m1,"second":m2,"confidence":compare_models(rows[m1],rows[m2],plan["k"])})
        write(a.out/"comparison.json",result)
        (a.out/"report.md").write_text(report_text(result),encoding="utf-8")
    except BaseException as e:
        write(a.out/"incomplete.json",{"error_type":type(e).__name__,"completed":{m:len(r) for m,r in rows.items()},"budget":budget.summary()})
        raise
    return 0

if __name__=="__main__":
    raise SystemExit(main())
