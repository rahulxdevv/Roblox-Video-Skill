"""Optional Windows capture of the named Studio viewport only. Never read the desktop."""
import ctypes
import time
import win32gui as gui
import win32ui as ui
from PIL import Image, ImageStat

class Viewport:
    def __init__(self, place, sc):
        if not place:
            raise ValueError("A named Studio document is required")
        apps=[]
        gui.EnumWindows(lambda h,_:apps.append(h) if gui.GetWindowText(h).endswith(place+" - Roblox Studio") else None,None)
        if len(apps)!=1:
            raise RuntimeError("Expected one named Studio document")
        self.app=apps[0]
        v=sc.luau("""
            local cam=workspace.CurrentCamera
            for _,ch in pairs(_G.ITT_Cast) do
                local hum=ch.model:FindFirstChildOfClass("Humanoid")
                if hum then hum.DisplayDistanceType=Enum.HumanoidDisplayDistanceType.None end
            end
            return tostring(cam.ViewportSize)
        """)
        self.size=tuple(map(int,v.split(",")))
        if self.size[1]<450 or self.size[0]/self.size[1]<1.25:
            raise RuntimeError("Studio viewport is too small for V6")
        matches=[]
        def collect(h,_):
            if gui.IsWindowVisible(h) and gui.GetClientRect(h)[2:]==self.size and gui.GetWindowText(h)=='RobloxStudio':
                matches.append(h)
        gui.EnumChildWindows(self.app,collect,None)
        if not matches: raise RuntimeError("No matching Studio viewport. Use MCP capture.")
        self.hwnd=matches[-1]
        self.title=gui.GetWindowText(self.app)

    def read(self):
        if gui.GetWindowText(self.app)!=self.title or gui.GetClientRect(self.hwnd)[2:]!=self.size:
            raise RuntimeError("Studio document or viewport changed")
        if gui.IsIconic(self.app) or not gui.IsWindowVisible(self.hwnd):
            raise RuntimeError("Restore the Studio viewport to resume")
        dc=gui.GetWindowDC(self.hwnd)
        src=ui.CreateDCFromHandle(dc)
        dst=src.CreateCompatibleDC()
        bmp=ui.CreateBitmap()
        try:
            bmp.CreateCompatibleBitmap(src,*self.size)
            dst.SelectObject(bmp)
            if not ctypes.windll.user32.PrintWindow(self.hwnd,dst.GetSafeHdc(),3):
                raise RuntimeError("Viewport capture failed")
            im=Image.frombuffer("RGB",self.size,bmp.GetBitmapBits(True),"raw","BGRX",0,1)
            return im
        finally:
            dst.DeleteDC()
            src.DeleteDC()
            gui.ReleaseDC(self.hwnd,dc)
            gui.DeleteObject(bmp.GetHandle())
