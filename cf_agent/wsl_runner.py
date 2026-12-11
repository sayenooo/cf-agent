"""Explicit trusted-code WSL runner. NOT a sandbox or a Docker fallback."""
import json
import os
import platform
import shutil
import subprocess
from pathlib import Path
from .testing import TestingError, CompilationError, language_for, MAX_CASES, MAX_INPUT

DRIVER=Path(__file__).with_name("sandbox_driver.py")

def in_wsl():
    if platform.system()!="Linux":
        return False
    try:
        return "microsoft" in Path("/proc/sys/kernel/osrelease").read_text().lower()
    except OSError:
        return False

def prefix():
    if in_wsl():
        return []
    if os.name=="nt" and shutil.which("wsl.exe"):
        distro=os.environ.get("CF_AGENT_WSL_DISTRO","")
        if distro.startswith("-") or any(c in distro for c in "\r\n\0"):
            raise TestingError("Invalid WSL distribution name")
        return ["wsl.exe",*(["--distribution",distro] if distro else []),"--exec"]
    raise TestingError("WSL unavailable. Install Ubuntu with wsl --install or run inside WSL.")

def probe(command,seconds=8):
    try:
        r=subprocess.run(command,capture_output=True,timeout=seconds,check=False)
        return r.returncode==0,r.stdout.decode("utf-8",errors="replace").strip()[:500]
    except (OSError,subprocess.TimeoutExpired):
        return False,""

def diagnose():
    data={"docker":False,"wsl":False,"python":False,"cpp":False,"kotlin":False,"java":False}
    if shutil.which("docker"):
        data["docker"]=probe(["docker","info","--format","{{.ServerVersion}}"])[0]
    try:
        p=prefix()
        ok,out=probe(p+["python3","-I","-c","import json,shutil;print(json.dumps({k:bool(shutil.which(v)) for k,v in [('python','python3'),('cpp','g++'),('kotlin','kotlinc'),('java','java')]}))"])
        if ok:
            tools=json.loads(out)
            data.update({k:bool(tools[k]) for k in ("python","cpp","kotlin","java")})
            data["wsl"]=True
    except (TestingError,ValueError,KeyError,TypeError):
        pass
    data["kotlin"]=data["kotlin"] and data["java"]
    return data

def run_trusted(source,inputs,timeout=3.0,*,confirmed=False):
    if confirmed is not True:
        raise TestingError("WSL runs only manually reviewed, trusted code; explicit confirmation required")
    source=Path(source)
    if not 1<=len(inputs)<=MAX_CASES or not .1<=timeout<=10:
        raise TestingError("Invalid case count or timeout")
    if any(not isinstance(x,str) or len(x.encode("utf-8"))>MAX_INPUT for x in inputs):
        raise TestingError("Each input must be UTF-8 text of at most 64 KiB")
    if source.stat().st_size>256*1024:
        raise TestingError("Source exceeds 256 KiB")
    p=prefix()
    # Driver and its children run as the WSL user. They are not isolated from
    # the filesystem or network. Remove inherited API credentials as a precaution.
    driver="import os\nfor k in list(os.environ):\n if any(x in k.upper() for x in ('KEY','TOKEN','SECRET','PASSWORD','CREDENTIAL')): os.environ.pop(k,None)\n"+DRIVER.read_text(encoding="utf-8")
    request=json.dumps({"language":language_for(source),"source":source.read_text(encoding="utf-8"),"inputs":inputs,"timeout":timeout})
    env={k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ("KEY","TOKEN","SECRET","PASSWORD","CREDENTIAL")) and k.upper()!="WSLENV"}
    try:
        r=subprocess.run(p+["python3","-I","-c",driver],input=request.encode("utf-8"),
                         capture_output=True,timeout=90+len(inputs)*(timeout+1),env=env)
    except subprocess.TimeoutExpired as e:
        raise TestingError("WSL wall-clock timeout; check for remaining trusted processes") from e
    except OSError as e:
        raise TestingError("WSL/Python unavailable; run diagnostics") from e
    if r.returncode:
        raise TestingError("WSL runner failed; install required compiler and Python. Run diagnostics.")
    try:
        report=json.loads(r.stdout)
        if report["compile"]["status"]!="OK":
            raise CompilationError("Compilation failed: "+report["compile"]["stderr"][-2000:])
        cases=report["results"]
        if len(cases)!=len(inputs) or any(c["status"] not in ("OK","TLE","RE","OLE") or not isinstance(c["stdout"],str) or not isinstance(c["stderr"],str) for c in cases):
            raise ValueError("Invalid report")
        return cases
    except (ValueError,KeyError,TypeError) as e:
        raise TestingError("Invalid WSL report") from e

def trusted_runner(confirmed):
    if confirmed is not True:
        raise TestingError("Confirm trusted code before using WSL")
    return lambda source,inputs,timeout=3:run_trusted(source,inputs,timeout,confirmed=True)

if __name__=="__main__":
    print(json.dumps(diagnose(),indent=2))
