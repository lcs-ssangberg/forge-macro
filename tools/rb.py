"""rb.py shot OUT.png | key NAME | click X Y | move X Y | front   (X,Y are pixels of the Roblox window picture)"""
import ctypes, sys, time
from ctypes import wintypes
sys.path.insert(0,'C:/dev/forge-macro')
u=ctypes.windll.user32
try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception: pass
def find():
    res=[]
    @ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    def cb(h,l):
        b=ctypes.create_unicode_buffer(256); u.GetWindowTextW(h,b,256)
        if b.value=='Roblox' and u.IsWindowVisible(h): res.append(h)
        return True
    u.EnumWindows(cb,0); return res[0] if res else None
def front():
    h=find()
    if not h: sys.exit('no Roblox window')
    if u.IsIconic(h): u.ShowWindow(h,9)
    u.keybd_event(0x12,0,0,0); u.SetForegroundWindow(h); u.keybd_event(0x12,0,2,0)
    time.sleep(0.8)
def area():
    import capture_shot; return capture_shot.roblox_area()
VK={'f11':0x7A,'t':0x54,'p':0x50,'f3':0x72,'f4':0x73,'m':0x4D,'esc':0x1B,'enter':0x0D,'tab':0x09,'l':0x4C,'r':0x52}
def key(n):
    vk=VK[n]; sc=u.MapVirtualKeyW(vk,0)
    u.keybd_event(vk,sc,0,0); time.sleep(0.08); u.keybd_event(vk,sc,2,0)
def click(x,y,btn=0):
    a=area(); k=a[2]/1440.0; x=int(x*k); y=int(y*k); u.SetCursorPos(a[0]+x-40,a[1]+y-20); time.sleep(0.15)
    for i in range(1,5):
        u.mouse_event(0x1,10,5,0,0); time.sleep(0.05)
    u.SetCursorPos(a[0]+x,a[1]+y); u.mouse_event(0x1,1,1,0,0); time.sleep(0.3)
    d,up=(0x2,0x4) if btn==0 else (0x8,0x10)
    u.mouse_event(d,0,0,0,0); time.sleep(0.08); u.mouse_event(up,0,0,0,0)
cmd=sys.argv[1]
if cmd=='front': front(); print(area())
elif cmd=='shot':
    import cv2,mss,numpy as np
    a=area()
    with mss.mss() as s: im=cv2.cvtColor(np.array(s.grab({'left':a[0],'top':a[1],'width':a[2],'height':a[3]})),cv2.COLOR_BGRA2BGR)
    k=1440.0/im.shape[1]; cv2.imwrite(sys.argv[2],cv2.resize(im,(1440,int(im.shape[0]*k))) if len(sys.argv)<4 else im); print(a, im.shape)
elif cmd=='scroll':
    a=area(); k=a[2]/1440.0; px,py=(int(sys.argv[3]),int(sys.argv[4])) if len(sys.argv)>4 else (720,400); u.SetCursorPos(a[0]+int(px*k),a[1]+int(py*k)); time.sleep(0.2); u.mouse_event(0x1,3,3,0,0); time.sleep(0.2)
    n=int(sys.argv[2]); d=-120 if n>0 else 120
    for i in range(abs(n)):
        u.mouse_event(0x800,0,0,ctypes.c_uint(d & 0xFFFFFFFF).value,0); time.sleep(0.12)
elif cmd=='key': key(sys.argv[2])
elif cmd=='click': click(int(sys.argv[2]),int(sys.argv[3]))
elif cmd=='move':
    a=area(); u.SetCursorPos(a[0]+int(sys.argv[2]),a[1]+int(sys.argv[3]))
