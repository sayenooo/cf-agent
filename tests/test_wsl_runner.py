import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from cf_agent.wsl_runner import run_trusted
from cf_agent.testing import TestingError
from cf_agent.dashboard import Workspace

class WSLTests(unittest.TestCase):
    def test_explicit_trust(self):
        with patch("cf_agent.wsl_runner.subprocess.run") as run:
            with self.assertRaises(TestingError):
                run_trusted("x.cpp",["1"])
            run.assert_not_called()
    def test_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"main.cpp"
            path.write_text("int main(){}")
            report={"compile":{"status":"OK"},"results":[{"status":"OK","stdout":"","stderr":"","elapsed_ms":1}]}
            with patch("cf_agent.wsl_runner.prefix",return_value=["wsl.exe","--exec"]),patch("cf_agent.wsl_runner.subprocess.run",return_value=SimpleNamespace(returncode=0,stdout=json.dumps(report).encode())) as run:
                self.assertEqual(run_trusted(path,["1"],confirmed=True)[0]["status"],"OK")
                self.assertEqual(run.call_args.args[0][:4],["wsl.exe","--exec","python3","-I"])
                self.assertEqual(json.loads(run.call_args.kwargs["input"])["source"],"int main(){}")
    def test_dashboard_guard(self):
        with tempfile.TemporaryDirectory() as tmp,patch("cf_agent.dashboard.require_practice"),patch("cf_agent.dashboard.check_samples") as run:
            w=Workspace(Path(tmp))
            w.dispatch("load",{"url":"https://codeforces.com/problemset/problem/4/A","practice":True,"manual":True,"statement":"fixture","samples":[{"input":"1","output":"1"}]})
            data={"workspace":w.directory.name,"practice":True,"language":"cpp","code":"int main(){}","backend":"wsl"}
            with self.assertRaises(TestingError): w.dispatch("samples",data)
            with self.assertRaises(ValueError): w.dispatch("repair",dict(data,trusted_code=True))
            run.assert_not_called()
            run.return_value=[{"verdict":"PASS"}]
            self.assertEqual(w.dispatch("samples",dict(data,trusted_code=True))["backend"],"wsl")
            self.assertIn("runner",run.call_args.kwargs)
    def test_real_driver_linux(self):
        # Actual subprocess / compiler check on Linux CI, not Windows WSL integration.
        import sys,shutil
        if not sys.platform.startswith("linux") or not shutil.which("g++"):
            self.skipTest("Linux compiler required")
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"main.cpp"
            p.write_text("#include <iostream>\nint main(){int x;std::cin>>x;std::cout<<x+1;}")
            with patch("cf_agent.wsl_runner.prefix",return_value=[]):
                r=run_trusted(p,["4\n","9\n"],confirmed=True)
            self.assertEqual([x["stdout"] for x in r],["5","10"])
