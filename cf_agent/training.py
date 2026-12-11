"""Public Codeforces practice analytics. No authentication, submissions or model calls."""
import re
import time
import threading
from collections import Counter, defaultdict
from datetime import datetime, timezone
from .core import api

PAGE = 500
MAX_PAGES = 20
FAILURES = {"WRONG_ANSWER","TIME_LIMIT_EXCEEDED","MEMORY_LIMIT_EXCEEDED","RUNTIME_ERROR","COMPILATION_ERROR","PRESENTATION_ERROR","IDLENESS_LIMIT_EXCEEDED"}
FOUNDATIONS = ("implementation","math","greedy","brute force","binary search","sortings")
LOCK = threading.Lock()
LAST = None
CACHE = {}


def public_api(method, **params):
    global LAST
    with LOCK:
        now = time.monotonic()
        if LAST is not None:
            time.sleep(max(0, 2.1-(now-LAST)))
        try:
            return api(method, **params)
        finally:
            LAST = time.monotonic()


def key(problem):
    cid, index = problem.get("contestId"), problem.get("index")
    if type(cid) is int and cid > 0 and isinstance(index,str) and re.fullmatch(r"[A-Z][0-9]*",index):
        return cid,index
    return None


def history(handle, fetch=public_api):
    records={}
    for page in range(MAX_PAGES):
        batch=fetch("user.status",handle=handle,**{"from":page*PAGE+1,"count":PAGE})
        if not isinstance(batch,list):
            raise ValueError("Unexpected submission response")
        for s in batch:
            records[s["id"]]=s
        if len(batch)<PAGE:
            return list(records.values()),True
    return list(records.values()),False


def summarize(user, submissions, rating_history, complete):
    attempted={}
    solved=set()
    verdicts=Counter()
    days=defaultdict(lambda:{"submissions":0,"accepted":0})
    for s in submissions:
        v=s.get("verdict") or "PENDING"
        verdicts[v]+=1
        ts=s.get("creationTimeSeconds")
        if type(ts) is int:
            day=datetime.fromtimestamp(ts,timezone.utc).date().isoformat()
            days[day]["submissions"]+=1
            days[day]["accepted"]+=v=="OK"
        p=s.get("problem",{})
        k=key(p)
        if k is None or v not in FAILURES|{"OK"}:
            continue
        row=attempted.setdefault(k,{"problem":p,"failures":0})
        if v=="OK":
            solved.add(k)
        else:
            row["failures"]+=1
    topics=defaultdict(lambda:{"attempted":0,"solved":0,"unresolved":0,"failed_submissions":0})
    for k,row in attempted.items():
        for tag in set(row["problem"].get("tags",[])):
            if tag.startswith("*"): continue
            t=topics[tag]
            t["attempted"]+=1
            t["solved"]+=k in solved
            t["unresolved"]+=k not in solved
            t["failed_submissions"]+=row["failures"]
    tags=[dict(v,tag=k,solve_rate=round(100*v["solved"]/v["attempted"])) for k,v in topics.items()]
    tags.sort(key=lambda t:(-t["unresolved"],-t["attempted"],t["tag"]))
    weak=[t["tag"] for t in tags if t["attempted"]>=3 and t["unresolved"]>=2 and t["solve_rate"]<60]
    recent=sorted(submissions,key=lambda s:(s.get("creationTimeSeconds",0),s["id"]),reverse=True)[:20]
    recent=[{"id":s["id"],"problem":s.get("problem",{}).get("name","Unknown"),
             "verdict":s.get("verdict") or "PENDING","language":s.get("programmingLanguage",""),
             "time":s.get("creationTimeSeconds"),"url":problem_url(key(s.get("problem",{})))} for s in recent]
    return {"handle":user["handle"],"rating":user.get("rating"),"max_rating":user.get("maxRating"),
            "rank":user.get("rank"),"history_complete":complete,
            "submissions":len(submissions),"accepted_submissions":verdicts["OK"],
            "distinct_attempted":len(attempted),"distinct_solved":len(solved),
            "verdicts":dict(verdicts),"topics":tags,"focus_topics":weak,
            "activity":[dict(v,date=k) for k,v in sorted(days.items())[-60:]],
            "ratings":[{"time":r["ratingUpdateTimeSeconds"],"rating":r["newRating"],
                        "contest":r.get("contestName","")} for r in rating_history][-100:],
            "recent":recent,"coverage_note":"Public submissions only; contest problem IDs with terminal verdicts. Tags overlap."}, solved, attempted


def problem_url(k):
    return f"https://codeforces.com/problemset/problem/{k[0]}/{k[1]}" if k else None


def recommend(summary, solved, attempted, problems, finished, target=None, topic="", limit=12):
    if target is None:
        ratings=[row["problem"].get("rating") for k,row in attempted.items() if k in solved]
        ratings=sorted(x for x in ratings if type(x) is int)
        target=summary["rating"] or (ratings[len(ratings)//2] if ratings else 800)
    target=max(800,min(3500,round(target/100)*100))
    focus=set(summary["focus_topics"] or FOUNDATIONS)
    candidates=[]
    seen=set()
    for p in problems:
        k=key(p); rating=p.get("rating"); tags=set(p.get("tags",[]))
        if (not k or k in solved or k in seen or k[0] not in finished or type(rating) is not int
            or not target-200<=rating<=target+300 or "*special" in tags or "interactive" in tags
            or (topic and topic not in tags)):
            continue
        seen.add(k)
        match=sorted(tags&focus)
        priority=0 if k in attempted else 1
        score=(priority,0 if match else 1,abs(rating-target),rating,k)
        candidates.append((score,{"name":p.get("name","Unknown"),"id":f"{k[0]}{k[1]}","rating":rating,
                                  "tags":sorted(tags),"url":problem_url(k),
                                  "reason":"Retry previously attempted problem" if priority==0 else
                                  "Practice "+", ".join(match[:2]) if match else "Rating-aligned practice",
                                  "previously_attempted":k in attempted}))
    candidates.sort(key=lambda x:x[0])
    # Avoid a single dominant topic in the first set, then fill remaining slots.
    picked=[]; deferred=[]; buckets=Counter()
    for _,p in candidates:
        group=next((t for t in p["tags"] if t in focus),p["tags"][0] if p["tags"] else "other")
        if buckets[group]>=3:
            deferred.append(p);continue
        picked.append(p);buckets[group]+=1
        if len(picked)==limit: break
    return target,(picked+deferred)[:limit]


def catalog(fetch=public_api):
    now=time.monotonic()
    cached=CACHE.get("catalog")
    if cached and now-cached[0]<900:
        return cached[1]
    contests=fetch("contest.list",gym="false")
    finished={c["id"] for c in contests if c.get("phase")=="FINISHED"}
    problems=fetch("problemset.problems")["problems"]
    result=(problems,finished)
    CACHE["catalog"]=(now,result)
    return result


def training_report(handle="dearsaya",target=None,topic="",fetch=public_api,load_catalog=None):
    if not isinstance(handle,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{3,24}",handle):
        raise ValueError("Invalid Codeforces handle")
    if target is not None and (type(target) is not int or not 800<=target<=3500):
        raise ValueError("Target rating must be 800–3500")
    if not isinstance(topic,str) or len(topic)>60:
        raise ValueError("Invalid topic")
    user=fetch("user.info",handles=handle)[0]
    submissions,complete=history(handle,fetch)
    ratings=fetch("user.rating",handle=handle)
    summary,solved,attempted=summarize(user,submissions,ratings,complete)
    problems,finished=(load_catalog or (lambda:catalog(fetch)))()
    target,items=recommend(summary,solved,attempted,problems,finished,target,topic)
    summary.update(target_rating=target,recommendations=items,
                   recommendation_note=("Unsolved in retrieved history; older submissions may be missing." if not complete else
                                        "Excludes solved problem IDs in retrieved public history."),
                   generated_at=datetime.now(timezone.utc).isoformat())
    return summary
