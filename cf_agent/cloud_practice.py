"""One bounded cloud practice batch: generation, Docker evaluation and repair.
No Codeforces submissions, no active contests, no recurring paid jobs.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
from .benchmark import ROOT, DEFAULT, Fixture, Live, trial, validate, aggregate, render, render_study, write
from .ablation import analyze
from .budget import Budget, money
from .core import parse_problem
from .training import public_api
from .study import validate_plan

def configuration(model,count,language,repairs,max_usd,input_rate,output_rate):
    if not isinstance(model,str) or not model.strip() or len(model)>150:
        raise ValueError("Set model ID")
    if type(count) is not int or not 1<=count<=31 or type(repairs) is not int or not 0<=repairs<=2:
        raise ValueError("Choose 1–31 tasks and 0–2 repairs")
    if language not in ("cpp","kotlin"):
        raise ValueError("Choose cpp or kotlin")
    if not money(max_usd) or not money(input_rate) or not money(output_rate):
        raise ValueError("Positive budget and current token rates required")
    calls=count*(repairs+1)
    return {"models":[model],"language":language,"n":1,"k":1,"repairs":repairs,"timeout":3,
            "budget":{"max_calls":calls,"max_tokens":calls*(32768+4096),"max_usd":str(max_usd),
                      "reserve_input_tokens":32768,"max_output_tokens":4096,
                      "rates_per_million":{model:{"input":str(input_rate),"output":str(output_rate)}}}}

def run_batch(out,tasks,config,provider,budget=None):
    rows=[]
    write(out/"config.json",config)
    write(out/"manifest.json",{"tasks":tasks})
    try:
        for task in tasks:
            row=trial(task,0,config["language"],provider,out/task["id"],config["repairs"],config["timeout"])
            rows.append(row)
            write(out/"trials.json",rows)
            if budget:
                write(out/"budget-summary.json",budget.summary())
        metrics=aggregate(rows,1,config["repairs"])
        study=analyze(rows,tasks)
        write(out/"metrics.json",metrics)
        write(out/"ablation.json",study)
        (out/"report.md").write_text(render(metrics,config)+"\n## Paired repair\n\n"+render_study(study),encoding="utf-8")
        return metrics
    except BaseException as exc:
        write(out/"incomplete.json",{"error_type":type(exc).__name__,"completed_tasks":len(rows),
              "budget":budget.summary() if budget else None})
        raise

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode",choices=("fixture","live"),default="fixture")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--count",type=int,default=3)
    p.add_argument("--offset",type=int,default=0)
    p.add_argument("--language",choices=("cpp","kotlin"),default="cpp")
    p.add_argument("--repairs",type=int,default=1)
    p.add_argument("--practice",action="store_true")
    p.add_argument("--authorize-paid",action="store_true")
    p.add_argument("--max-usd",default="0")
    p.add_argument("--input-rate",default="0")
    p.add_argument("--output-rate",default="0")
    a=p.parse_args()
    if a.mode=="fixture":
        raw=DEFAULT.read_bytes()
        tasks=validate(json.loads(raw))
        if a.count!=3 or a.offset!=0 or a.language!="cpp" or a.repairs!=1:
            p.error("Fixture uses three tasks, C++ and one repair")
        config={"mode":"fixture","model":"deterministic fixture","language":"cpp","repairs":1,"timeout":3,"n":1,"k":1}
        provider=Fixture()
        budget=None
    else:
        if not a.practice or not a.authorize_paid:
            p.error("Explicit independent practice and paid request authorization required")
        raw=(ROOT/"benchmarks"/"practice_v2.json").read_bytes()
        all_tasks=validate(json.loads(raw))
        if not 0<=a.offset<len(all_tasks) or not 1<=a.count<=len(all_tasks)-a.offset:
            p.error("Choose a valid task range")
        tasks=all_tasks[a.offset:a.offset+a.count]
        model=os.environ.get("OPENAI_MODEL","")
        plan=configuration(model,a.count,a.language,a.repairs,a.max_usd,a.input_rate,a.output_rate)
        preview=validate_plan(plan,tasks)
        print(json.dumps(preview,indent=2))
        if not preview["full_worst_case_fits"]:
            p.error("Worst-case reservation exceeds the specified budget")
        if not os.environ.get("OPENAI_API_KEY"):
            p.error("Configure OPENAI_API_KEY in the job secret")
        contests=public_api("contest.list",gym="false")
        finished={c["id"] for c in contests if c.get("phase")=="FINISHED"}
        if any(parse_problem(t["url"])[0] not in finished for t in tasks):
            p.error("All contests must be independently verified finished")
        config={"mode":"live","model":model,"language":a.language,"repairs":a.repairs,"timeout":3,"n":1,"k":1,
                "offset":a.offset,"plan":plan}
    a.out.mkdir(parents=True)
    config["manifest_sha256"]=hashlib.sha256(raw).hexdigest()
    if a.mode=="live":
        budget=Budget(plan["budget"],a.out/"budget.jsonl")
        try:
            provider=Live(model,budget)
        except Exception as e:
            write(a.out/"incomplete.json",{"error_type":type(e).__name__,"completed_tasks":0})
            print("Provider initialization failed:",type(e).__name__)
            return 2
    try:
        result=run_batch(a.out,tasks,config,provider,budget)
        print(json.dumps(result,indent=2))
        return 0
    except Exception as e:
        # Do not print SDK exception content, keys, request or response headers.
        print("Practice batch incomplete:",type(e).__name__)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
