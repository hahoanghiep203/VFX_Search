"""Run via UE Editor MCP. Fresh native stationary captures, one manifest per package."""
import json
import math
from pathlib import Path
import unreal as u

def begin():
    repo = Path("D:/F1/VFX_Search")
    root = repo / "output/full-stationary-dec02"
    root.mkdir(parents=True, exist_ok=True)
    sub = u.get_editor_subsystem(u.VFXCaptureEditorSubsystem)
    editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
    assert "UE CLI" in u.Paths.convert_relative_path_to_full(u.Paths.project_dir())
    assert editor.get_game_world() is None and "L_VFXCapture" in editor.get_editor_world().get_path_name()
    assert not sub.get_capture_progress().running
    assert sub.export_metadata(str(root / "inventory"), "/Game")
    load = lambda p: json.loads(p.read_text(encoding="utf-8-sig"))
    inventory = load(root / "inventory/manifest.json")["records"]
    old = load(repo / "output/view-review/renders/adaptive-library/20261124-112820-A2C008B6/manifest.json")
    previous = {r["asset_path"]:r for r in old["records"]}
    queue = [r for r in inventory if r["placeable"]]
    handles = []
    state = {"inventory":len(inventory),"expected":len(queue),"completed":[], "errors":[], "done":False}
    def persist():
        tmp = root / "capture-state.tmp"
        tmp.write_text(json.dumps(state,indent=2),encoding="utf-8")
        tmp.replace(root / "capture-state.json")
    for p in sorted(root.glob("captures/*/manifest.json")):
        m = load(p)
        r, = m["records"]
        if len(r.get("frames",[]))==40 and not r.get("capture_error") and m["camera_mode"]=="stationary":
            state["completed"].append(r["asset_path"])
    queue = [r for r in queue if r["asset_path"] not in state["completed"]]
    persist()
    active = []
    def tick(dt):
        if sub.get_capture_progress().running: return
        try:
            if active:
                asset, folder = active.pop()
                rec, = load(Path(folder)/"manifest.json")["records"]
                assert rec["asset_path"]==asset and len(rec.get("frames",[]))==40 and not rec.get("capture_error"), asset
                state["completed"].append(asset)
                persist()
            if not queue:
                state["done"]=True
                persist()
                u.unregister_slate_post_tick_callback(handles[0])
                return
            r=queue.pop(0)
            radius, aim, shots=50,[0,0,0],[]
            for i,f in enumerate(previous.get(r["asset_path"],{}).get("frames",[])):
                extent=math.sqrt(sum(x*x for x in f["bounds_extent"]))
                if extent>1 and (i==0 or extent>radius):
                    radius,aim=max(50,extent),f["bounds_center"]
                cam=f["camera_framing"][0]
                span=cam["probe_coverage"]
                if 0<span<1: shots.append((radius*span,i,aim,radius,cam))
            if shots:
                _,_,aim,radius,cam=max(shots,key=lambda c:(c[0],c[1]))
                shift=u.Vector2D(cam["center_x"],cam["center_y"])
                zoom=max(.85,cam["projection_zoom"]*.80)
            else:
                shift,zoom=u.Vector2D(0,0),1.0
            dest=str(root/"captures")
            if not previous.get(r["asset_path"],{}).get("frames"):
                ok=sub.start_capture(dest,r["package_name"],384,0,1,40,8,False)
            else:
                ok=sub.start_stationary_capture(dest,r["package_name"],u.Vector(*aim),radius*3.4,shift,zoom,384,40,8.)
            assert ok, sub.get_capture_progress().last_error
            active.append((r["asset_path"],sub.get_capture_progress().output_directory))
        except Exception as exc:
            state["errors"].append(repr(exc))
            persist()
            u.unregister_slate_post_tick_callback(handles[0])
    handles.append(u.register_slate_post_tick_callback(tick))
    print(json.dumps({"expected":state["expected"], "inventory":state["inventory"],"queued":len(queue)}))

begin()
