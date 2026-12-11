import json
import tempfile
import unittest
from pathlib import Path
from cf_agent.ablation import analyze,list_reports
from cf_agent.benchmark import validate,ROOT

def row(task,i,b,a):
    return {"task":task,"sample":i,"initial":{"holdout":{"passed":b}},
            "final":{"holdout":{"passed":a}},"calls":[{"kind":"repair","ms":10,"usage":None}]}
class AblationTests(unittest.TestCase):
    def test_extended_manifest(self):
        m=json.loads((ROOT/"benchmarks"/"practice_v2.json").read_text())
        self.assertEqual(len(validate(m)),31)
        self.assertGreaterEqual(len({t["topic"] for t in m["tasks"]}),10)
    def test_paired(self):
        r=analyze([row("a",0,False,True),row("a",1,True,False),row("b",0,True,True)],
                  [{"id":"a","topic":"dp","difficulty":"intermediate"},{"id":"b","topic":"math","difficulty":"foundation"}])
        self.assertEqual(r["overall"]["gains"],1)
        self.assertEqual(r["overall"]["regressions"],1)
        self.assertEqual(r["overall"]["delta_pp"],0)
        self.assertEqual(r["by_topic"]["dp"]["candidates"],2)
        self.assertIsNone(r["overall"]["extra_tokens"])
    def test_duplicate(self):
        with self.assertRaises(ValueError):
            analyze([row("a",0,False,True)]*2,[{"id":"a"}])
    def test_report_discovery(self):
        with tempfile.TemporaryDirectory() as temp:
            d=Path(temp)/"fixture"
            d.mkdir()
            for name,value in [("config.json",{"mode":"fixture"}),("metrics.json",{}),("ablation.json",{"overall":{}})]:
                (d/name).write_text(json.dumps(value))
            self.assertEqual(len(list_reports(temp)),1)
            (d/"incomplete.json").write_text("{}")
            self.assertEqual(list_reports(temp),[])
