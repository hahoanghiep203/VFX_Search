"""Independent five-query check: reuse frozen pilot query vectors against the full new index."""
import json
import sys
import time
from pathlib import Path
from statistics import mean
from full_stationary_report import ROOT,RUN,read,write

repo=ROOT.parents[1]
backend=repo.parent/"VFX_Search_Archive/Search BE"
sys.path.insert(0,str(backend))
from engine import VFXSearchEngine
from benchmark.run_benchmark import menu_to_k

pilot=repo/"output/stationary-pipeline-dec02"
if "--wait" in sys.argv:
    deadline=time.monotonic()+86400
    while time.monotonic()<deadline:
        status=read(ROOT/"job-status.json")
        if status["status"]=="failed": raise RuntimeError(status)
        if status["status"]=="complete": break
        time.sleep(15)
    else: raise TimeoutError("Full benchmark did not finish in 24 hours.")
assert read(pilot/"pipeline.json")["embedding_digest"]==read(RUN/"pipeline.json")["embedding_digest"]
vectors={r["text"]:r["embedding"] for r in (json.loads(s) for s in (pilot/"benchmark/04_query_embeddings.checkpoint.jsonl").read_text(encoding="utf-8").splitlines())}
p=RUN/"benchmark/03_qwen_database.qwen3-embedding_4b.json"
db=read(p)["effects"]
ids={r["prefabPath"]:r["id"] for r in db}
assert len(ids)==sum(r["placeable"] for r in read(ROOT/"inventory/manifest.json")["records"])
engine=VFXSearchEngine(str(p))
rows=[]
for case in read(repo/"scripts/stationary_five_exact_cases.json"):
    query=case["query_text"]
    target=ids[case["strict_targets"][0]]
    for s,k in [(1,0),(.7,.3),(.5,.5),(.3,.7),(0,1)]:
        hits=engine.search(query_s=vectors[query] if s else None,query_k=menu_to_k(case["k_menu"]) if k else None,w_s=s,w_k=k,top_k=len(db))
        rank=next(i for i,h in enumerate(hits,1) if h["id"]==target)
        rows.append(dict(query=query,target=target,rank=rank,weights=[s,k],top5=[h["id"] for h in hits[:5]]))
write(ROOT/"independent-queries.json",json.dumps(rows,indent=2))
lines=["# Independent exact-asset check","",f"Five queries fixed before captioning, each scored against all {len(db)} renderable effects. Same query text, menu labels and cached Qwen query vectors as the pilot. Separate from the generated full-library self-retrieval benchmark.","","| Semantic/K weights | Hit@1 | Hit@3 | MRR@5 |","|---|---:|---:|---:|"]
for weights in dict.fromkeys(tuple(r["weights"]) for r in rows):
    ranks=[r["rank"] for r in rows if tuple(r["weights"])==weights]
    lines.append(f"| {weights[0]:.1f}/{weights[1]:.1f} | {sum(r==1 for r in ranks)}/5 | {sum(r<=3 for r in ranks)}/5 | {mean(1/r if r<=5 else 0 for r in ranks):.3f} |")
lines+=["","Semantic-only ranks:",""]+[f"- Rank {r['rank']}: {r['query']}" for r in rows if r["weights"]==[1,0]]
write(ROOT/"independent-queries.md","\n".join(lines)+"\n")
main_report=ROOT/"REPORT.md"
body=main_report.read_text(encoding="utf-8").split("\n## 6. Independent full-corpus check")[0]
body=body.replace("generation cap 192 tokens","generation cap 192 tokens (512 on a truncated response)")
write(main_report,body+"\n## 6. Independent full-corpus check\n\n"+"\n".join(lines[2:])+"\n\n[Full rankings](independent-queries.json).\n")
