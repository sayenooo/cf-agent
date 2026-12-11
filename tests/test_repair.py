import tempfile
import unittest
from pathlib import Path
from cf_agent.repair import proposals, shrink, repair_loop, approve, verify_review, ASSETS, build_suite, write_json
from cf_agent.testing import TestingError, CompilationError

def case(out="",status="OK"):
    return {"stdout":out,"stderr":"","status":status,"elapsed_ms":1,"returncode":0}

def runner(source,inputs,timeout):
    source=Path(source)
    result=[]
    for x in inputs:
        if source.name=="generator.py":
            result.append(case("1234 5678\n"))
            continue
        try:
            nums=list(map(int,x.split()))
            valid=len(nums)==2
        except ValueError:
            valid=False
        if source.name=="validator.py":
            result.append(case("VALID" if valid else "INVALID"))
        elif not valid:
            result.append(case(status="RE"))
        elif source.name=="oracle.py":
            result.append(case(str(sum(nums))))
        else:
            code=source.read_text() if source.exists() else "subtract"
            if code=="compile error":
                raise CompilationError("syntax")
            result.append(case(str(sum(nums) if code=="add" else nums[0]-nums[1])))
    return result

class RepairTests(unittest.TestCase):
    def test_shrink(self):
        x,y,r=shrink(Path("."),Path("bug.cpp"),"1234 5678\n","6912","WA",3,runner)
        self.assertLess(len(x),len("1234 5678\n"))
        self.assertEqual(len(x.split()),2)
        self.assertEqual(r["verdict"],"WA")
        self.assertEqual(y,str(sum(map(int,x.split()))))

    def test_strict_proposals(self):
        self.assertTrue(all(len(x)<10 for x in proposals("1234 5678\n")))

    def test_repair_regression(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)
            result=repair_loop(d,[{"label":"sample-1","input":"1234 5678\n","output":"6912"}],
                "kotlin","subtract",lambda *_:{"code":"add","diagnosis":"wrong operator"},2,3,runner)
            self.assertEqual(result["status"],"LOCAL_PASS")
            self.assertEqual(result["attempt"],1)
            self.assertEqual(result["total"],2)
            self.assertTrue((d/"attempt-0"/"reduced-0"/"report.json").exists())

    def test_compile_repair(self):
        with tempfile.TemporaryDirectory() as t:
            def fix(c,f):
                self.assertEqual(f[0]["verdict"],"CE")
                return {"code":"add","diagnosis":"syntax"}
            result=repair_loop(Path(t),[{"label":"sample-1","input":"1 2","output":"3"}],
                "cpp","compile error",fix,1,3,runner)
            self.assertEqual(result["status"],"LOCAL_PASS")

    def test_zero_budget(self):
        with tempfile.TemporaryDirectory() as t:
            def fail(*_):
                self.fail("repair should not be called")
            result=repair_loop(Path(t),[{"label":"sample-1","input":"1 2","output":"3"}],
                "cpp","subtract",fail,0,3,runner)
            self.assertEqual(result["status"],"FAILED")

    def test_asset_hashes(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)
            for name in ASSETS:
                (d/name).write_text("fixture")
            approve(d)
            verify_review(d)
            (d/"oracle.py").write_text("changed")
            with self.assertRaises(TestingError):
                verify_review(d)

    def test_suite(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)
            write_json(d/"samples.json",[{"input":"1 2","output":"3"}])
            suite=build_suite(d,2,42,3,runner)
            self.assertEqual(len(suite),3)
            self.assertEqual(suite[1]["label"],"seed-42")

    def test_wrong_oracle(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)
            write_json(d/"samples.json",[{"input":"1 2","output":"100"}])
            with self.assertRaisesRegex(TestingError,"Oracle disagrees"):
                build_suite(d,2,42,3,runner)
