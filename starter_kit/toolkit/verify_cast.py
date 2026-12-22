import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_client import StudioClient
from stills import crop_916

out_dir = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1] / "stories/every_lie_punishment/stills"
out_dir.mkdir(parents=True, exist_ok=True)

audit_lua = r"""
local out = {}
for id, ch in pairs(_G.ITT_Cast) do
  for _,name in ipairs({"RootJoint","Neck","Left Shoulder","Right Shoulder","Left Hip","Right Hip"}) do
    assert(ch.joints[name],id.." missing "..name.." (check AvatarJointUpgrade and rebuild)")
  end
  local acc = {}
  for _, c in ipairs(ch.model:GetChildren()) do
    if c:IsA("Accessory") then table.insert(acc, c.Name) end
  end
  local sh = ch.model:FindFirstChildOfClass("Shirt")
  local pa = ch.model:FindFirstChildOfClass("Pants")
  assert(sh and sh.ShirtTemplate~="" and pa and pa.PantsTemplate~="",id.." missing clothes")
  out[id] = {
    accCount = #acc,
    acc = table.concat(acc, ", "),
    shirt = sh and sh.ShirtTemplate or "NONE",
    pants = pa and pa.PantsTemplate or "NONE",
  }
end
return out
"""

pose_lua = r"""
local Core = _G.ITT_Core
local cast = _G.ITT_Cast
local row1 = {"leo", "maya", "mayor", "officer"}
for i, id in ipairs(row1) do
  local x = -6.0 + (i - 1) * 4.0
  Core.placeChar(cast[id], x, 0, 6.0, math.pi + ((i % 2 == 0) and 0.14 or -0.14))
  Core.applyPose(cast[id], "idle", 0.4, i * 0.5)
  Core.setFace(cast[id], cast[id].defaultFace)
end
local row2 = {"town1", "town2", "town3", "town4", "town5", "town6"}
for i, id in ipairs(row2) do
  local x = -10.0 + (i - 1) * 4.0
  Core.placeChar(cast[id], x, 0, -2.5, math.pi)
  Core.applyPose(cast[id], "idle", 0.4, i * 0.6)
  Core.setFace(cast[id], cast[id].defaultFace)
end
return "lined up"
"""

shots = [
    ("leo_cu",     [-6.0, 4.3, 12.2], [-6.0, 3.6, 6.0], 42),
    ("maya_cu",    [-2.0, 4.3, 12.2], [-2.0, 3.6, 6.0], 42),
    ("town1_cu",   [-10.0, 4.3, 3.7], [-10.0, 3.6, -2.5], 42),
    ("town2_cu",   [-6.0,  4.3, 3.7], [-6.0,  3.6, -2.5], 42),
    ("town3_cu",   [-2.0,  4.3, 3.7], [-2.0,  3.6, -2.5], 42),
    ("town4_cu",   [2.0,   4.3, 3.7], [2.0,   3.6, -2.5], 42),
    ("town5_cu", [6,4.3,3.7],[6,3.6,-2.5],42),
    ("town6_cu", [10,4.3,3.7],[10,3.6,-2.5],42),
    ("mayor_cu", [2,4.3,13.8],[2,3.97,6],46),
    ("officer_cu", [6,4.3,12.2],[6,3.6,6],42),
]

imgs = []
with StudioClient(sys.argv[2] if len(sys.argv)>2 else "Place2") as sc:
    print("=== ASSET AUDIT ===")
    print(sc.luau(audit_lua))
    try:
        sc.luau("settings().Rendering.EditQualityLevel = Enum.QualityLevel.Level21")
        sc.luau(pose_lua)
        sc.luau("_G.ITT_Core.setCamera(Vector3.new(-6,4.3,12.2), Vector3.new(-6,3.6,6.0), 42); task.wait(0.2)")
        sc.capture(out_dir / "_cwarm.jpg", cam_pos=[-6.0, 4.3, 12.2], look_at=[-6.0, 3.6, 6.0])
        for lbl, cp, lk, fov in shots:
            sc.luau(f"_G.ITT_Core.setCamera(Vector3.new({cp[0]},{cp[1]},{cp[2]}), Vector3.new({lk[0]},{lk[1]},{lk[2]}), {fov}); task.wait(0.12)")
            p = out_dir / f"cast_{lbl}.jpg"
            sc.capture(p, cam_pos=cp, look_at=lk)
            imgs.append((lbl, crop_916(Image.open(p).convert("RGB"))))
            print("Captured", lbl)
    finally:
        sc.restore_camera()

tw, th, pad, lh = 270, 480, 8, 26
cols = 5
rows = (len(imgs)+cols-1)//cols
sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + lh + pad) + pad), (20, 22, 26))
dr = ImageDraw.Draw(sheet)
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 16)
for i, (lbl, im) in enumerate(imgs):
    r, c = divmod(i, cols)
    x = pad + c * (tw + pad)
    y = pad + r * (th + lh + pad)
    sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x, y))
    dr.text((x + 6, y + th + 4), lbl, fill=(240, 242, 248), font=font)
out_p = out_dir / "_cast_sheet.png"
sheet.save(out_p)
print("Saved", out_p)
