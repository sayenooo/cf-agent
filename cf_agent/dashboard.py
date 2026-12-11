"""Local-only dashboard. Never expose this server to the public Internet."""
import argparse
import hmac
import json
import os
import secrets
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from .core import parse_problem, require_practice, statement, solve
from .repair import synthesize, revise, approve, verify_review, build_suite, repair_loop, write_json, read_json
from .training import training_report
from .storage import Store
from .ablation import list_reports, list_studies
from .testing import check_samples, MAX_CASES, TestingError, CompilationError
from .wsl_runner import diagnose, trusted_runner
from .night import NightQueue

STATIC = Path(__file__).with_name("web")
ASSETS = ("oracle", "generator", "validator")
LIMIT = 2 * 1024 * 1024


def text_field(data, key, limit=262144, empty=False):
    if not isinstance(data, dict):
        raise ValueError("Expected an object")
    value = data.get(key, "")
    if not isinstance(value, str) or len(value.encode()) > limit or (not empty and not value.strip()):
        raise ValueError("Invalid " + key)
    return value


def number(data, key, default, low, high):
    v = data.get(key, default)
    if type(v) is not int or not low <= v <= high:
        raise ValueError("Invalid " + key)
    return v


def samples_field(value):
    if not isinstance(value, list) or not 1 <= len(value) <= MAX_CASES:
        raise ValueError("Provide 1–200 official samples")
    return [{"input":text_field(s,"input",65536,True),"output":text_field(s,"output",65536,True)} for s in value]


class Workspace:
    def __init__(self, root):
        self.root = Path(root)
        self.store = Store(self.root)
        self.directory = None
        active=self.store.active()
        if active:
            self.store.get(active)
            self.directory=self.root/active
        self.reviewed_workspace = None
        self.lock = threading.Lock()
        self.language = "kotlin"
        self.model = os.getenv("OPENAI_MODEL", "")
        self.night = NightQueue(self.root.parent/"night")

    def current(self):
        if self.directory is None:
            raise ValueError("Load a problem first")
        return self.directory

    def practice(self, data, url):
        cid, _ = parse_problem(url)
        require_practice(cid, data.get("practice") is True)

    def dispatch(self, action, data):
        if not isinstance(data, dict):
            raise ValueError("Expected a JSON object")
        if not self.lock.acquire(blocking=False):
            raise ValueError("Another operation is running")
        try:
            result=self.perform(action,data)
            if action in ("solve","samples","repair"):
                sid=self.current().name
                language=data.get("language","kotlin")
                source=result.get("code",data.get("code",""))
                draft=self.store.get(sid)["draft"]
                draft.update(language=language,code=source)
                for k in ("timeout","count","seed","repairs"):
                    if type(data.get(k)) is int:
                        draft[k]=data[k]
                self.store.save(sid,draft)
                self.store.record(sid,action,language,source,result)
            return result
        finally:
            self.lock.release()

    def perform(self, action, data):
        if action=="night-start": return self.night.start(data)
        if action=="night-status": return self.night.status()
        if action=="night-stop": return self.night.stop()
        if action=="night-result": return self.night.result(data.get("task"))
        if action=="diagnostics":
            return diagnose()
        if action=="benchmarks":
            return {"reports":list_reports(self.root.parent/"benchmarks"),"studies":list_studies(self.root.parent/"studies")}
        if action == "training":
            report=training_report(data.get("handle","dearsaya"),data.get("target"),data.get("topic",""))
            self.store.snapshot(report)
            return report
        if action=="sessions":
            return {"sessions":self.store.list(),"active":self.store.active(),"training":self.store.latest_snapshot()}
        if action=="restore":
            sid=data.get("id")
            row=self.store.get(sid)
            d=self.root/sid
            if not d.is_dir():
                raise ValueError("Workspace files missing")
            self.store.select(sid)
            self.directory=d
            self.reviewed_workspace=None
            return self.restore_data(row)
        if action in ("save-draft","runs","execution"):
            d=self.current()
            if data.get("workspace")!=d.name:
                raise ValueError("Workspace changed or expired; reload this problem")
            if action=="runs":
                return {"runs":self.store.runs(d.name)}
            if action=="execution":
                return self.store.execution(d.name,number(data,"id",0,1,2**53-1))
            draft={"code":text_field(data,"code",empty=True),"language":data.get("language","kotlin")}
            if draft["language"] not in ("cpp","kotlin"):
                raise ValueError("Unknown language")
            draft.update({k:text_field(data,k,empty=True) for k in ASSETS})
            for k,default,low,high in (("timeout",3,1,10),("count",20,1,MAX_CASES),("seed",42,0,2**53-201),("repairs",0,0,5)):
                draft[k]=number(data,k,default,low,high)
            self.store.save(d.name,draft)
            return {"saved":True}
        if action == "load":
            url = text_field(data, "url", 2048)
            self.practice(data, url)
            if data.get("manual") is True:
                txt = text_field(data, "statement")
                samples = samples_field(data.get("samples"))
            else:
                txt, samples = statement(url)
                samples = samples_field(samples)
            d = self.root / uuid.uuid4().hex
            d.mkdir(parents=True)
            write_json(d/"problem.json", {"url":url})
            write_json(d/"samples.json",samples)
            (d/"statement.txt").write_text(txt,encoding="utf-8")
            self.store.register(d.name,url)
            self.reviewed_workspace=None
            self.directory=d
            return {"statement":txt,"samples":samples,"workspace":d.name,"url":url}
        d = self.current()
        if data.get("workspace") != d.name:
            raise ValueError("Workspace changed or expired; reload this problem")
        self.practice(data,read_json(d/"problem.json")["url"])
        language=data.get("language","kotlin")
        if language not in ("cpp","kotlin"):
            raise ValueError("Unknown language")
        txt=(d/"statement.txt").read_text(encoding="utf-8")
        if action in ("solve","prepare") and not self.model:
            raise ValueError("Set OPENAI_MODEL and OPENAI_API_KEY locally, then restart")
        if action=="solve":
            result=solve(txt,self.model,language)
            write_json(d/"solution.json",result)
            return result
        if action=="prepare":
            assets=synthesize(self.model,txt)
            draft=self.store.get(d.name)["draft"]
            draft.update({k:assets[k] for k in ASSETS})
            self.store.save(d.name,draft)
            return assets
        if action=="review":
            if data.get("reviewed") is not True:
                raise ValueError("Review oracle, generator and validator first")
            assets={k:text_field(data,k) for k in ASSETS}
            for k,v in assets.items():
                (d/(k+".py")).write_text(v,encoding="utf-8")
            approve(d)
            self.reviewed_workspace=d.name
            draft=self.store.get(d.name)["draft"]
            draft.update(assets)
            self.store.save(d.name,draft)
            return {"reviewed":True}
        if action not in ("samples","repair"):
            raise ValueError("Unknown action")
        backend=data.get("backend","docker")
        if backend not in ("docker","wsl"):
            raise ValueError("Unknown testing backend")
        if backend=="wsl" and action!="samples":
            raise ValueError("Automatic repair and stress in the dashboard require Docker")
        runner=trusted_runner(data.get("trusted_code")) if backend=="wsl" else None
        code=text_field(data,"code")
        timeout=number(data,"timeout",3,1,10)
        run=d/"executions"/uuid.uuid4().hex
        run.mkdir(parents=True)
        source=run/("Main.kt" if language=="kotlin" else "main.cpp")
        source.write_text(code,encoding="utf-8")
        if action=="samples":
            try:
                results=check_samples(source,read_json(d/"samples.json"),run/"counterexamples",timeout,**({"runner":runner} if runner else {}))
            except CompilationError as e:
                return {"status":"CE","backend":backend,"diagnostic":str(e),"results":[]}
            return {"status":"LOCAL_PASS" if all(r["verdict"]=="PASS" for r in results) else "FAILED",
                    "backend":backend,"results":results,"counterexamples":evidence(run/"counterexamples")}
        if self.reviewed_workspace != d.name:
            raise ValueError("Review assets again after restoring a workspace")
        verify_review(d)
        for k in ASSETS:
            if text_field(data,k)!=(d/(k+".py")).read_text(encoding="utf-8"):
                raise ValueError("Assets changed: review them again")
        count=number(data,"count",20,1,MAX_CASES)
        seed=number(data,"seed",42,0,2**53-201)
        attempts=number(data,"repairs",2,0,5)
        if attempts and not self.model:
            raise ValueError("Set OPENAI_MODEL or choose zero repairs for stress-only testing")
        for name in ("oracle.py","generator.py","validator.py","samples.json","statement.txt","problem.json"):
            (run/name).write_bytes((d/name).read_bytes())
        suite=build_suite(run,count,seed,timeout)
        write_json(run/"suite.json",suite)
        result=repair_loop(run,suite,language,code,lambda c,f:revise(self.model,language,txt,c,f),attempts,timeout)
        final=run/f"attempt-{result['attempt']}"
        history=read_json(run/"history.json")
        for item in history:
            revision=run/f"attempt-{item['attempt']}"/"revision.json"
            if revision.is_file():
                item["diagnosis"]=read_json(revision).get("diagnosis","")
        failures=[]
        for i in range(result["attempt"]+1):
            for item in evidence(run/f"attempt-{i}"):
                failures.append(dict(item,attempt=i))
        return {"status":result["status"],"summary":result,"history":history,
                "code":(final/source.name).read_text(encoding="utf-8"),"counterexamples":failures[:30]}

    def restore_data(self,row):
        d=self.current()
        draft=row["draft"]
        # Never silently reuse approval after a restart.
        return {"workspace":d.name,"url":row["url"],"draft":draft,
                "statement":(d/"statement.txt").read_text(encoding="utf-8"),
                "samples":read_json(d/"samples.json"),"runs":self.store.runs(d.name)}


def evidence(folder):
    found=[]
    for p in sorted(folder.glob("*/report.json"))[:30]:
        found.append({"label":p.parent.name,"report":read_json(p),
                      **{k:(p.parent/(k+".txt")).read_text(encoding="utf-8")[:12000]
                         for k in ("input","expected","actual")}})
    return found


class Handler(BaseHTTPRequestHandler):
    timeout = 15  # Bound slow local HTTP request reads.

    def log_message(self,*args):
        pass

    def send(self,status,content,kind):
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(content)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(content)

    def reply(self,status,data):
        self.send(status,json.dumps(data,ensure_ascii=False).encode(),"application/json; charset=utf-8")

    def allowed_host(self):
        return self.headers.get("Host") in {self.server.authority}

    def do_GET(self):
        if not self.allowed_host():
            return self.reply(403,{"error":"Invalid host"})
        if self.path=="/api/config":
            return self.reply(200,{"token":self.server.token,"model_configured":bool(self.server.workspace.model and os.getenv("OPENAI_API_KEY")),
                                   "default_backend":"wsl" if os.getenv("CF_AGENT_DEFAULT_BACKEND")=="wsl" else "docker",
                                   "auto_diagnose":os.getenv("CF_AGENT_DEFAULT_BACKEND")=="wsl"})
        files={"/":("index.html","text/html"),"/app.css":("app.css","text/css"),"/app.js":("app.js","text/javascript")}
        if self.path not in files:
            return self.reply(404,{"error":"Not found"})
        file,kind=files[self.path]
        self.send(200,(STATIC/file).read_bytes(),kind+"; charset=utf-8")

    def do_POST(self):
        if (not self.allowed_host() or self.headers.get("Origin")!="http://"+self.server.authority
                or not hmac.compare_digest(self.headers.get("X-CF-Token","").encode("utf-8"),self.server.token.encode("utf-8"))
                or self.headers.get("Content-Type","").split(";")[0]!="application/json"):
            return self.reply(403,{"error":"Invalid local request"})
        try:
            if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) != 1:
                return self.reply(400,{"error":"Invalid request framing"})
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=LIMIT:
                return self.reply(413,{"error":"Invalid request size"})
            if self.path not in {"/api/"+a for a in ("load","solve","samples","prepare","review","repair","training","sessions","restore","save-draft","runs","execution","benchmarks","diagnostics","night-start","night-status","night-stop","night-result")}:
                return self.reply(404,{"error":"Not found"})
            data=json.loads(self.rfile.read(size))
            result=self.server.workspace.dispatch(self.path[5:],data)
            return self.reply(200,result)
        except (ValueError,TestingError,KeyError,TypeError) as e:
            return self.reply(400,{"error":str(e)[:1000]})
        except Exception as e:
            # Do not expose SDK messages, headers, filesystem or secrets.
            return self.reply(502,{"error":"Operation failed ("+type(e).__name__+"). Check local API/Docker configuration."})


def make_server(port=8765, root=Path("runs/web")):
    server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    server.authority=f"127.0.0.1:{server.server_port}"
    server.token=secrets.token_urlsafe(32)
    server.workspace=Workspace(root)
    return server


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--open-browser",action="store_true")
    a=p.parse_args()
    with make_server(a.port) as server:
        print("Open http://"+server.authority+" (local practice only)")
        if a.open_browser:
            import webbrowser
            webbrowser.open("http://"+server.authority)
        server.serve_forever()


if __name__=="__main__":
    main()
