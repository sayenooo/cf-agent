import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from unittest.mock import patch
from cf_agent.dashboard import Workspace, make_server


class DashboardTests(unittest.TestCase):
    def test_manual_load_and_review(self):
        with tempfile.TemporaryDirectory() as temp, patch("cf_agent.dashboard.require_practice") as guard:
            w=Workspace(Path(temp))
            result=w.dispatch("load",{"url":"https://codeforces.com/problemset/problem/4/A","practice":True,
                                      "manual":True,"statement":"test","samples":[{"input":"8\n","output":"YES\n"}]})
            self.assertEqual(result["statement"],"test")
            guard.assert_called_with(4,True)
            self.assertTrue(w.dispatch("review",{"workspace":w.directory.name,"practice":True,"reviewed":True,
                "oracle":"print(1)","generator":"print(2)","validator":"print('VALID')"})["reviewed"])
            self.assertTrue((w.directory/"review.json").exists())

    def test_sample_bridge(self):
        with tempfile.TemporaryDirectory() as temp, patch("cf_agent.dashboard.require_practice"), patch("cf_agent.dashboard.check_samples",return_value=[{"verdict":"PASS","elapsed_ms":1}]) as check:
            w=Workspace(Path(temp))
            w.dispatch("load",{"url":"https://codeforces.com/problemset/problem/4/A","practice":True,"manual":True,
                               "statement":"test","samples":[{"input":"8\n","output":"YES\n"}]})
            r=w.dispatch("samples",{"workspace":w.directory.name,"practice":True,"language":"kotlin","code":"fun main() {}"})
            self.assertEqual(r["status"],"LOCAL_PASS")
            self.assertEqual(check.call_args.args[0].name,"Main.kt")

    def test_no_review_without_confirmation(self):
        with tempfile.TemporaryDirectory() as temp, patch("cf_agent.dashboard.require_practice"):
            w=Workspace(Path(temp))
            w.dispatch("load",{"url":"https://codeforces.com/problemset/problem/4/A","manual":True,
                               "statement":"test","samples":[{"input":"8","output":"YES"}]})
            with self.assertRaises(ValueError):
                w.dispatch("review",{"workspace":w.directory.name})

    def test_http_local_security_and_static(self):
        with tempfile.TemporaryDirectory() as temp, make_server(0,Path(temp)) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                base="http://"+server.authority
                with urlopen(base+"/",timeout=3) as r:
                    self.assertIn(b"Solution studio",r.read())
                    self.assertIn("frame-ancestors",r.headers["Content-Security-Policy"])
                with urlopen(base+"/api/config",timeout=3) as r:
                    config=json.load(r)
                for headers in ({"Content-Type":"application/json"},
                                {"Content-Type":"application/json","Origin":"https://evil.example","X-CF-Token":config["token"]},
                                {"Content-Type":"application/json","Origin":base,"X-CF-Token":"\u00e9"}):
                    with self.assertRaises(HTTPError) as e:
                        urlopen(Request(base+"/api/load",data=b"{}",headers=headers),timeout=3)
                    self.assertEqual(e.exception.code,403)
                with patch("cf_agent.dashboard.require_practice"):
                    data={"url":"https://codeforces.com/problemset/problem/4/A","manual":True,"practice":True,
                          "statement":"test","samples":[{"input":"8","output":"YES"}]}
                    headers={"Content-Type":"application/json","Origin":base,"X-CF-Token":config["token"]}
                    with urlopen(Request(base+"/api/load",data=json.dumps(data).encode(),headers=headers),timeout=3) as r:
                        self.assertEqual(json.load(r)["statement"],"test")
            finally:
                server.shutdown()
                thread.join(timeout=3)

    def test_stale_workspace(self):
        with tempfile.TemporaryDirectory() as temp, patch("cf_agent.dashboard.require_practice"):
            w=Workspace(Path(temp))
            data={"url":"https://codeforces.com/problemset/problem/4/A","manual":True,"practice":True,
                  "statement":"test","samples":[{"input":"8","output":"YES"}]}
            old=w.dispatch("load",data)["workspace"]
            w.dispatch("load",data)
            with self.assertRaisesRegex(ValueError,"Workspace changed"):
                w.dispatch("samples",{"workspace":old,"practice":True,"code":"test"})

    def test_stress_without_model(self):
        with tempfile.TemporaryDirectory() as temp, patch("cf_agent.dashboard.require_practice"), \
             patch("cf_agent.dashboard.build_suite",return_value=[{"label":"sample-1","input":"8","output":"YES"}]), \
             patch("cf_agent.dashboard.repair_loop") as loop:
            w=Workspace(Path(temp))
            w.model=""
            w.dispatch("load",{"url":"https://codeforces.com/problemset/problem/4/A","manual":True,"practice":True,
                               "statement":"test","samples":[{"input":"8","output":"YES"}]})
            assets={"oracle":"print('YES')","generator":"print(8)","validator":"print('VALID')"}
            request={"workspace":w.directory.name,"practice":True,"reviewed":True,**assets}
            w.dispatch("review",request)
            def fake(run,*args):
                folder=run/"attempt-0"
                folder.mkdir()
                (folder/"Main.kt").write_text("fun main() {}")
                result={"attempt":0,"passed":1,"total":1,"status":"LOCAL_PASS"}
                (run/"history.json").write_text(json.dumps([result]))
                return result
            loop.side_effect=fake
            result=w.dispatch("repair",{**request,"code":"fun main() {}","repairs":0})
            self.assertEqual(result["status"],"LOCAL_PASS")
            with self.assertRaisesRegex(ValueError,"zero repairs"):
                w.dispatch("repair",{**request,"code":"fun main() {}","repairs":1})
