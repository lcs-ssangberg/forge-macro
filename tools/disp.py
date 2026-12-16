"""Show or change the Windows display mode (temporary: a reboot restores it).
    python tools/disp.py show          current mode and a few modes it offers
    python tools/disp.py set W H Hz    e.g. set 1920 1080 120 ; restore the usual one with: set 2880 1800 120
Used to test the macros at other screen sizes (the real size, not a resized window). Tell the user before switching."""
import ctypes, sys, json
from ctypes import wintypes as w
class DM(ctypes.Structure):
    _fields_=[('dmDeviceName',ctypes.c_wchar*32),('dmSpecVersion',w.WORD),('dmDriverVersion',w.WORD),('dmSize',w.WORD),('dmDriverExtra',w.WORD),('dmFields',w.DWORD),
    ('dmPositionX',ctypes.c_long),('dmPositionY',ctypes.c_long),('dmDisplayOrientation',w.DWORD),('dmDisplayFixedOutput',w.DWORD),('dmColor',ctypes.c_short),('dmDuplex',ctypes.c_short),('dmYResolution',ctypes.c_short),('dmTTOption',ctypes.c_short),('dmCollate',ctypes.c_short),('dmFormName',ctypes.c_wchar*32),('dmLogPixels',w.WORD),('dmBitsPerPel',w.DWORD),('dmPelsWidth',w.DWORD),('dmPelsHeight',w.DWORD),('dmDisplayFlags',w.DWORD),('dmDisplayFrequency',w.DWORD),('dmICMMethod',w.DWORD),('dmICMIntent',w.DWORD),('dmMediaType',w.DWORD),('dmDitherType',w.DWORD),('dmReserved1',w.DWORD),('dmReserved2',w.DWORD),('dmPanningWidth',w.DWORD),('dmPanningHeight',w.DWORD)]
u=ctypes.windll.user32
def cur():
    d=DM(); d.dmSize=ctypes.sizeof(DM); u.EnumDisplaySettingsW(None,-1,ctypes.byref(d)); return d
if sys.argv[1]=='show':
    d=cur(); print('current',d.dmPelsWidth,d.dmPelsHeight,d.dmDisplayFrequency,d.dmBitsPerPel)
    i=0; seen=set()
    while True:
        m=DM(); m.dmSize=ctypes.sizeof(DM)
        if not u.EnumDisplaySettingsW(None,i,ctypes.byref(m)): break
        k=(m.dmPelsWidth,m.dmPelsHeight,m.dmDisplayFrequency)
        if m.dmPelsWidth in (1920,2880,2560) and k not in seen: seen.add(k); print(k)
        i+=1
else:
    W,H,F=int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4])
    d=cur(); d.dmPelsWidth=W; d.dmPelsHeight=H; d.dmDisplayFrequency=F; d.dmFields=0x80000|0x100000|0x400000
    r=u.ChangeDisplaySettingsExW(None,ctypes.byref(d),None,0,None); print('result',r,'(0 = ok)'); d=cur(); print('now',d.dmPelsWidth,d.dmPelsHeight,d.dmDisplayFrequency)
