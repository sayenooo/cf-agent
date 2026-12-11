"""Offline Docker repair integration; deterministic replacement, not a live model test."""
import tempfile
import shutil
from pathlib import Path
from cf_agent.repair import repair_loop, build_suite

def main():
    source=Path("examples/sum")
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp)
        for name in ("oracle.py","generator.py","validator.py","samples.json"):
            shutil.copyfile(source/name,d/name)
        suite=build_suite(d,3,42,3)
        buggy="#include <iostream>\nint main(){long long a,b;std::cin>>a>>b;std::cout<<a-b<<'\\n';}\n"
        fixed=(source/"main.cpp").read_text()
        def repair(code,failures):
            assert code==buggy
            assert any(f["verdict"]=="WA" for f in failures)
            return {"code":fixed,"diagnosis":"Offline fixture: wrong arithmetic operator"}
        result=repair_loop(d,suite,"cpp",buggy,repair,1,3)
        assert result["status"]=="LOCAL_PASS" and result["attempt"]==1,result
        assert (d/"attempt-0"/"sample-1"/"report.json").is_file()
        assert (d/"attempt-1"/"summary.json").is_file()
        print("Offline Docker repair: PASS",result)

if __name__=="__main__":
    main()
