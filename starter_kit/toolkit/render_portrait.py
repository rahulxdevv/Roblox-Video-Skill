"""Render two overlapping Studio views from one fixed optical center per portrait.
The pose is evaluated once. Pure camera rotations give perspective transforms that
do not depend on scene depth. Keep particles and moving light out of the overlap.
"""
import argparse
import math
import time
from pathlib import Path
from PIL import Image, ImageStat
from studio_client import StudioClient

def has_scene(im, portrait=True):
    # Studio may draw UI in the corners of an otherwise blank minimized viewport.
    # Inspect the central image used by the portrait crop, in both halves.
    w,h=im.size
    step=h//2 if portrait else h
    return all(max(ImageStat.Stat(im.crop((w//4,y,3*w//4,y+step)).resize((32,32))).stddev)>5
               for y in range(0,h-step+1,step))

def usable_frame(path):
    if not path.is_file():
        return False
    try:
        with Image.open(path) as img:
            return img.size == (540,960) and has_scene(img)
    except OSError:
        return False

def capture_portrait(sc, t, folder, viewport=None):
    res = sc.luau(f"""
        _G.ITT_Frame({t:.6f})
        local c=workspace.CurrentCamera
        local a=math.rad(c.FieldOfView)/4
        local cf=c.CFrame
        local top=cf*CFrame.Angles(a,0,0)
        local bottom=cf*CFrame.Angles(-a,0,0)
        c.FieldOfView=math.deg(2*a)*1.055
        c.CFrame=top
        local p,u,v=cf.Position,top.LookVector,bottom.LookVector
        task.wait({.105 if viewport else .045})
        return table.concat({{a,p.X,p.Y,p.Z,u.X,u.Y,u.Z,v.X,v.Y,v.Z}},",")
    """)
    vals = [float(v) for v in res.strip('"').split(',')]
    a, pos = vals[0], vals[1:4]
    w,h = 540,960
    f = h/(2*math.tan(2*a))
    views = []
    for i, angle in enumerate((a,-a)):
        look = [p+20*d for p,d in zip(pos,vals[4+i*3:7+i*3])]
        src = folder / f"_view{i}.jpg"
        if viewport and i==1:
            sc.luau(f"local c=workspace.CurrentCamera c.CameraType=Enum.CameraType.Scriptable c.CFrame=c.CFrame*CFrame.Angles({-2*a},0,0) task.wait(.105)")
        for attempt in range(12):
            if viewport:
                im=viewport.read()
            else:
                sc.capture(src, pos, look)
                im = Image.open(src).convert("RGB")
            if im.height>=300 and has_scene(im,portrait=False): break
            if attempt==0:
                print(f"Blank Studio view at {t:.3f}s. Restore the window to resume.",flush=True)
            time.sleep(2)
        else:
            raise RuntimeError(f"Studio viewport blank at {t:.3f}s")
        cx,cy = im.width/2, im.height/2
        g = cy/math.tan(a*1.055)
        co,si = math.cos(angle),math.sin(angle)
        den = f*co + h/2*si
        # Rotate each desired pixel ray into the source camera basis.
        matrix = (g, -cx*si, cx*den-w/2*g,
                  0, g*co-cy*si, cy*den+g*(f*si-h/2*co), 0, -si)
        views.append(im.transform((w,h),Image.Transform.PERSPECTIVE,
                     [x/den for x in matrix],Image.Resampling.BICUBIC))
    mask = Image.new("L",(1,h))
    mask.putdata([max(0,min(255,128+(h//2-y)*12)) for y in range(h)])
    return Image.composite(*views,mask.resize((w,h)))

def render(folder,place,indices,fps,native=False):
    folder.mkdir(exist_ok=True,parents=True)
    start=time.monotonic()
    with StudioClient(place) as sc:
        viewport=None
        if native:
            from viewport import Viewport
            viewport=Viewport(place,sc)
        sc.luau("settings().Rendering.EditQualityLevel=Enum.QualityLevel.Level21")
        try:
            for k,i in enumerate(indices):
                dest=folder/f"{i:05}.jpg"
                if usable_frame(dest): continue
                frame=capture_portrait(sc,i/fps,folder,viewport)
                if not has_scene(frame):
                    raise RuntimeError(f"Empty portrait at frame {i}")
                tmp=dest.with_suffix(".partial.jpg")
                frame.save(tmp,quality=97,subsampling=0)
                tmp.replace(dest)
                if k%20==0 or k==len(indices)-1:
                    print(f"{k+1}/{len(indices)} frames | {time.monotonic()-start:.1f}s",flush=True)
        finally:
            sc.luau(f"_G.ITT_Frame({indices[-1]/fps:.6f})")
            sc.restore_camera()

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("story_dir",type=Path)
    ap.add_argument("--place",default="Place2")
    ap.add_argument("--fps",type=int,default=30)
    ap.add_argument("--indices",help="Comma-separated frame numbers for a spot check")
    ap.add_argument("--end",type=float,default=21.55)
    ap.add_argument("--native",action="store_true")
    ap.add_argument("--start-frame",type=int,default=0)
    args=ap.parse_args()
    indices=list(map(int,args.indices.split(","))) if args.indices else list(range(round(args.fps*args.end)))
    render(args.story_dir/"frames",args.place,[i for i in indices if i>=args.start_frame],args.fps,args.native)
