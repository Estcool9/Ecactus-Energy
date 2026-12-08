"""Generate original Ecactus Energy brand assets (no vendor artwork)."""
from pathlib import Path
import math
import struct
import zlib

OUT = Path(__file__).parents[1] / "custom_components/ecactusecos/brand"
OUT.mkdir(parents=True, exist_ok=True)

def png(size, path):
    def pixel(x,y):
        x,y=x/size*256,y/size*256
        # Dark rounded background.
        dx=max(18-x,0,x-238); dy=max(18-y,0,y-238)
        if dx*dx+dy*dy>18*18:return (0,0,0,0)
        color=(19,35,48,255)
        # Sun and radial rays.
        sx,sy=x-77,y-82
        d=math.hypot(sx,sy)
        if d<25 or (33<d<43 and abs(math.sin(math.atan2(sy,sx)*4))<.20):
            color=(255,196,75,255)
        # Battery frame and positive terminal.
        if (101<=x<=205 and 94<=y<=170) or (205<x<=215 and 116<=y<=148):
            color=(62,207,156,255)
        if 110<=x<=196 and 103<=y<=161:color=(19,35,48,255)
        if 118<=x<=138 and 111<=y<=153 or 145<=x<=165 and 111<=y<=153 or 172<=x<=188 and 111<=y<=153:color=(62,207,156,255)
        # Panel lines.
        if 42<=x<=194 and 185<=y<=191 or 69<=x<=169 and 200<=y<=204:
            color=(113,169,186,255)
        return color
    raw=b"".join(b"\0"+bytes(v for x in range(size) for v in pixel(x,y)) for y in range(size))
    def chunk(tag,data):
        return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data)&0xffffffff)
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(raw,9))+chunk(b"IEND",b""))
png(256, OUT/"icon.png")
png(512, OUT/"icon@2x.png")
