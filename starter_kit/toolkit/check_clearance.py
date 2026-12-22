"""Run shot-specific Studio geometry and visibility checks before a costly capture."""
import argparse
import json
from pathlib import Path
from studio_client import StudioClient

def check(sc, config, count, fps, start_frame=0):
    if not 0<=start_frame<count:
        raise ValueError("Empty frame interval")
    code = Path(__file__).with_name("luau").joinpath("clearance.lua").read_text(encoding="utf-8")
    sc.luau(code)
    template=config.read_text(encoding="utf-8")
    combined={"frames":0, "fps":fps, "issues":{}, "checks":{}}
    for first in range(start_frame,count,120):
        last=min(count-1,first+119)
        command=template.replace("FIRST_FRAME",str(first)).replace("LAST_FRAME",str(last)).replace("FRAME_RATE",str(fps))
        group=json.loads(sc.luau(command,timeout=180))
        assert group["frames"]==last-first+1
        combined["frames"]+=group["frames"]
        for k,n in group["checks"].items():
            combined["checks"][k]=combined["checks"].get(k,0)+n
        for k,v in (group["issues"] or {}).items():
            entry=combined["issues"].setdefault(k,dict(first=v["first"],count=0))
            entry["count"]+=v["count"]
            entry["last"]=v["last"]
    return combined

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("config",type=Path)
    ap.add_argument("output",type=Path)
    ap.add_argument("--place",default="Place2")
    ap.add_argument("--fps",type=int,default=30)
    ap.add_argument("--end",type=float,default=21.55)
    ap.add_argument("--start-frame",type=int,default=0)
    args=ap.parse_args()
    with StudioClient(args.place) as sc:
        try:
            report=check(sc,args.config,round(args.end*args.fps),args.fps,args.start_frame)
        finally:
            sc.luau("_G.ITT_Frame(0)")
            sc.restore_camera()
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
    raise SystemExit(1 if report["issues"] else 0)
