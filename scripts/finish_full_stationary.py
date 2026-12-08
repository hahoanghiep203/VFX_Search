"""One-shot supervisor: capture validation, VLM, indexed database, exact benchmark, report."""
import json
import subprocess
import sys
import time
import traceback
from full_stationary_report import ROOT,RUN,audit,read,report,write

def main():
    report()
    last_change=time.monotonic()
    last=None
    while True:
        s=read(ROOT/"capture-state.json")
        if s["errors"]: raise RuntimeError(s["errors"])
        if s["done"]: break
        if last!=len(s["completed"]):
            last=len(s["completed"]); last_change=time.monotonic(); report()
        if time.monotonic()-last_change>900: raise TimeoutError("No new capture for 15 minutes")
        time.sleep(8)
    audited=audit()
    report()
    args=[sys.executable,"-u",str(ROOT.parents[1]/"scripts/unreal_search_pipeline.py"),"--output",str(RUN),
          "--query","Thin jagged purple electrical branches flicker around a bright violet center."]
    for a in audited.values():
        args+=["--manifest",str(ROOT/a["manifest"])]
    with (ROOT/"pipeline-run.log").open("a",encoding="utf-8") as log:
        proc=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT)
        while proc.poll() is None:
            report(); time.sleep(15)
        if proc.returncode: raise RuntimeError(f"Pipeline exited {proc.returncode}; see pipeline-run.log")
    db=read(RUN/"benchmark/03_qwen_database.qwen3-embedding_4b.json")["effects"]
    assert {r["prefabPath"] for r in db}==set(audited)
    assert all(r["S"]["embedding"] for r in db)
    progress=read(RUN/"benchmark/04_benchmark_progress.json")
    assert progress["status"]=="complete" and progress["completed_rows"]==progress["total_rows"]
    report()
    write(ROOT/"job-status.json",json.dumps({"status":"complete","assets":len(db),"benchmark_rows":progress["completed_rows"]}))

if __name__=="__main__":
    try:
        write(ROOT/"job-status.json",'{"status":"running"}')
        main()
    except Exception:
        write(ROOT/"job-status.json",json.dumps({"status":"failed","reason":traceback.format_exc()}))
        report()
        raise
