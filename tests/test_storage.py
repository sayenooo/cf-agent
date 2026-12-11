import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cf_agent.storage import Store
from cf_agent.dashboard import Workspace

class StorageTests(unittest.TestCase):
    def test_restart_and_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            sid="a"*32
            s=Store(tmp)
            s.register(sid,"https://codeforces.com/problemset/problem/4/A")
            s.save(sid,{"code":"hello","language":"cpp"})
            s.record(sid,"samples","cpp","hello",{"status":"LOCAL_PASS","results":[]})
            t=Store(tmp)
            self.assertEqual(t.active(),sid)
            self.assertEqual(t.get(sid)["draft"]["code"],"hello")
            self.assertEqual(t.list()[0]["runs"],1)
            r=t.runs(sid)[0]
            self.assertEqual(t.execution(sid,r["id"])["source"],"hello")
    def test_session_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=Store(tmp)
            a,b="a"*32,"b"*32
            s.register(a,"url1");s.register(b,"url2")
            s.record(a,"solve","cpp","code",{})
            with self.assertRaises(ValueError):
                s.execution(b,s.runs(a)[0]["id"])
            with self.assertRaises(ValueError):
                s.get("../outside")
    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=Store(tmp)
            s.snapshot({"handle":"dearsaya","rating":None})
            self.assertEqual(Store(tmp).latest_snapshot()["handle"],"dearsaya")
    def test_workspace_restore(self):
        with tempfile.TemporaryDirectory() as tmp,patch("cf_agent.dashboard.require_practice"):
            w=Workspace(Path(tmp))
            r=w.dispatch("load",{"url":"https://codeforces.com/problemset/problem/4/A","practice":True,
                 "manual":True,"statement":"test","samples":[{"input":"8","output":"YES"}]})
            sid=r["workspace"]
            w.dispatch("save-draft",{"workspace":sid,"code":"fun main() {}"})
            w2=Workspace(Path(tmp))
            r2=w2.dispatch("restore",{"id":sid})
            self.assertEqual(r2["draft"]["code"],"fun main() {}")
            self.assertEqual(r2["statement"],"test")
            self.assertEqual(w2.dispatch("sessions",{})["active"],sid)

    def test_review_reset_after_restore(self):
        with tempfile.TemporaryDirectory() as tmp,patch("cf_agent.dashboard.require_practice"):
            w=Workspace(Path(tmp))
            r=w.dispatch("load",{"url":"https://codeforces.com/problemset/problem/4/A","practice":True,
                 "manual":True,"statement":"test","samples":[{"input":"8","output":"YES"}]})
            sid=r["workspace"]
            assets={"oracle":"print('YES')","generator":"print(8)","validator":"print('VALID')"}
            w.dispatch("review",{"workspace":sid,"practice":True,"reviewed":True,**assets})
            w.dispatch("restore",{"id":sid})
            with self.assertRaisesRegex(ValueError,"Review assets again"):
                w.dispatch("repair",{"workspace":sid,"practice":True,"code":"fun main() {}","repairs":0,**assets})
