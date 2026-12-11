"""Validate deterministic experiment artifacts; not a model benchmark."""
import json
import sys
from pathlib import Path

def main():
    root=Path(sys.argv[1])
    m=json.loads((root/"metrics.json").read_text())
    expected={"tasks":3,"initial_candidates":6,"initial_holdout_pass":3,"final_holdout_pass":6,
              "pass_at_1":0.5,"pass_at_k":1.0,"k":2,"compilation_rate":1.0,
              "repair_eligible":3,"repair_successes":3,"repair_success_rate":1.0,
              "end_to_end_success":1.0,"regressions":0}
    for k,v in expected.items():
        assert m[k]==v,(k,m[k],v)
    assert m["token_usage"]["total_tokens"] is None
    assert m["token_usage"]["calls_with_usage"]==0
    assert m["token_usage"]["calls_total"]==9
    print("Benchmark artifact assertions PASS")

if __name__=="__main__":
    main()
