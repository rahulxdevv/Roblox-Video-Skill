import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_client import StudioClient
from stills import crop_916

out_dir = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1] / "stories/every_lie_punishment/stills"
out_dir.mkdir(parents=True, exist_ok=True)

setup_lua = r"""
local Core = _G.ITT_Core
local cast = _G.ITT_Cast
-- Place Leo + Maya front and center in Town Square facing +Z toward camera
Core.placeChar(cast.leo, -1.6, 0, 5, math.pi)
Core.applyPose(cast.leo, "talk_gest", 1.2, 0)
Core.setFace(cast.leo, "smile")

Core.placeChar(cast.maya, 1.9, 0, 5.2, math.pi + 0.18)
Core.applyPose(cast.maya, "hold_umbrella", 1.2, 0.5)
Core.setFace(cast.maya, "happy")

Core.placeChar(cast.mayor, -14.55, -.33, 26, math.pi + 0.35)
Core.applyPose(cast.mayor, "shock_up", 1.2, 0.2)
Core.setFace(cast.mayor, "shocked")

Core.placeChar(cast.officer, 10.8, 0, 1.5, math.pi + 0.35)
Core.applyPose(cast.officer, "idle", 1.2, 0.8)
Core.setFace(cast.officer, "determined")

-- Background townspeople in plaza
Core.placeChar(cast.town1, -8.5, 0, -2.5, math.pi - 0.4)
Core.applyPose(cast.town1, "idle", 1.0, 0.2)
Core.setFace(cast.town1, "neutral")
Core.placeChar(cast.town2, -4.0, 0, -4.5, math.pi + 0.6)
Core.applyPose(cast.town2, "talk_gest", 1.0, 0.5)
Core.setFace(cast.town2, "smile")
Core.placeChar(cast.town3, 12.2, 0, -6.5, math.pi + 0.2)
Core.applyPose(cast.town3, "idle", 1.0, 1.0)
Core.setFace(cast.town3, "bored")
Core.placeChar(cast.town4, 16.9, 0, -8.2, math.pi - 0.8)
Core.applyPose(cast.town4, "idle", 1.0, 1.5)
Core.setFace(cast.town4, "smile")
Core.placeChar(cast.town5, -18.5, 0, 12.5, math.pi - 0.3)
Core.applyPose(cast.town5, "idle", 1.0, 0.7)
Core.setFace(cast.town5, "surprised")
Core.placeChar(cast.town6, 9.5, 0, -22, math.pi + 0.5)
Core.applyPose(cast.town6, "walk", 1.0, 0.3)
Core.setFace(cast.town6, "neutral")

-- Position Yellow Umbrella neatly off Maya's right shoulder (face 100% clear!)
local fx = _G.ITT_FX
local grip=cast.maya.rightArm.CFrame:PointToWorldSpace(Vector3.new(0,-.76,0))
fx.umb:PivotTo(CFrame.new(grip)*cast.maya.hrp.CFrame.Rotation*CFrame.Angles(0,0,-.075))

fx.drop:PivotTo(CFrame.new(-8.5,6.2,-2.5))
return "posed"
"""

shots = [
    ("wide_square",   [0, 7.2, 30],     [0, 5.5, -14], 56),
    ("hero_pair",     [0.2, 2.7, 18.0],  [0.2, 3.8, 5.0], 48),
    ("closeup_leo",   [-1.6, 4.8, 10.6], [-1.6, 4.3, 5.0], 40),
    ("mayor_car",     [-7.0, 6.5, 48.2],  [-18.12, 4.74, 27], 54),
    ("boulevard", [24,5,-3], [24,4,25], 55),
    ("notice_board",  [22.0, 5.8, 9.5],  [22.0, 5.0, -5.8], 48),
    ("cafe_interior", [180, 6.2, 19.5],  [180, 4.8, -6.0], 56),
]

imgs = []
with StudioClient(sys.argv[2] if len(sys.argv)>2 else "Place2") as sc:
    sc.luau("settings().Rendering.EditQualityLevel = Enum.QualityLevel.Level21")
    sc.luau(setup_lua)
    try:
        sc.luau("_G.ITT_Core.setCamera(Vector3.new(0,4.9,13.5), Vector3.new(0.2,4.2,5.0), 46)")
        sc.capture(out_dir / "_warm.jpg")
        for lbl, cp, lk, fov in shots:
            sc.luau(f"_G.ITT_Core.setCamera(Vector3.new({cp[0]},{cp[1]},{cp[2]}), Vector3.new({lk[0]},{lk[1]},{lk[2]}), {fov})")
            p = out_dir / f"check_{lbl}.jpg"
            sc.capture(p, cam_pos=cp, look_at=lk)
            imgs.append((lbl, crop_916(Image.open(p).convert("RGB"))))
            print("Captured", lbl)
    finally:
        sc.restore_camera()

tw, th, pad, lh = 340, 604, 8, 26
cols = 3
rows = (len(imgs) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + lh + pad) + pad), (20, 22, 26))
dr = ImageDraw.Draw(sheet)
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 16)
for i, (lbl, im) in enumerate(imgs):
    r, c = divmod(i, cols)
    x = pad + c * (tw + pad)
    y = pad + r * (th + lh + pad)
    sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x, y))
    dr.text((x + 6, y + th + 4), lbl, fill=(240, 242, 248), font=font)
out_p = out_dir / "_world_check.png"
sheet.save(out_p)
print("Saved", out_p)
