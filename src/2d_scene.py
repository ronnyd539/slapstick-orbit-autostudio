"""Slapstick Orbit premium illustrated 2.5D renderer.

Uses the included transparent mascot pose library and a high-detail illustrated
park background. Pillow draws animated props, parallax, impact graphics and captions;
FFmpeg encodes frames directly. No Blender or paid API is needed at render time.
"""
from __future__ import annotations
import json, math, random, subprocess, sys
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from config import WIDTH, HEIGHT, FPS, DURATION

W, H = WIDTH, HEIGHT
TOTAL = FPS * DURATION
ROOT = Path(__file__).resolve().parents[1]
POSE_DIR = ROOT / "assets" / "mascot"
BG_PATH = ROOT / "assets" / "backgrounds" / "park_cinematic.png"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
POSES: dict[str, Image.Image] = {}
_SCALED_POSES: dict[tuple[str, int], Image.Image] = {}
_BG: Image.Image | None = None
_BG_PLATES: dict[str, Image.Image] = {}
_SHADOWS: dict[int, Image.Image] = {}


@lru_cache(maxsize=64)
def font(size: int, bold: bool = True):
    p = FONT_BOLD if bold else FONT_REG
    try:
        return ImageFont.truetype(p, size)
    except OSError:
        return ImageFont.load_default()


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(a, b, t):
    if b <= a:
        return float(t >= b)
    q = clamp((t-a)/(b-a))
    return q*q*(3-2*q)


def lerp(a, b, q):
    return a + (b-a)*q


def load_assets():
    global _BG, _BG_PLATES, _SHADOWS
    if not POSES:
        names = ["idle", "wave", "selfie", "proud", "shocked", "worried", "run_a", "run_b", "reach", "slip", "fall", "dazed", "dizzy", "recover", "celebrate"]
        for name in names:
            path = POSE_DIR / f"{name}.png"
            if not path.exists():
                raise FileNotFoundError(f"Mascot artwork is missing: {path}")
            raw = Image.open(path).convert("RGBA")
            # Crop the large transparent margins, then repack to a common 420x420
            # canvas with the feet anchored at the bottom. This makes Orbit much
            # larger on screen without changing his proportions or pose alignment.
            bbox = raw.getchannel("A").getbbox()
            if bbox:
                left, top, right, bottom = bbox
                pad = 10
                crop = raw.crop((max(0,left-pad), max(0,top-pad),
                                 min(raw.width,right+pad), min(raw.height,bottom+pad)))
                factor = min(396/crop.width, 396/crop.height)
                crop = crop.resize((max(1,int(crop.width*factor)),
                                    max(1,int(crop.height*factor))), Image.Resampling.LANCZOS)
                canvas = Image.new("RGBA", (420,420), (0,0,0,0))
                canvas.alpha_composite(crop, ((420-crop.width)//2, 408-crop.height))
                POSES[name] = canvas
            else:
                raise ValueError(f"Mascot pose has no visible pixels: {path}")
    if _BG is None:
        if not BG_PATH.exists():
            raise FileNotFoundError(f"Premium park background is missing: {BG_PATH}")
        _BG = Image.open(BG_PATH).convert("RGB")
    if not _BG_PLATES:
        # Build all grades once; individual frames then only crop and composite.
        scale = 1.085
        bw, bh = int(W*scale), int(H*scale)
        base = _BG.resize((bw, bh), Image.Resampling.LANCZOS)
        grades = {
            "bright noon": ((255, 244, 214), 0.025),
            "warm golden hour": ((255, 164, 72), 0.065),
            "soft morning": ((255, 224, 195), 0.045),
            "cool spring shade": ((120, 190, 255), 0.035),
            "sunset glow": ((255, 118, 72), 0.075),
        }
        radial = Image.radial_gradient("L").resize(base.size, Image.Resampling.BICUBIC)
        vignette = radial.point(lambda value: int(value * 0.085))
        shade = Image.new("RGB", base.size, (7, 21, 35))
        for name, (tint, amount) in grades.items():
            overlay = Image.new("RGB", base.size, tint)
            plate = Image.blend(base, overlay, amount)
            _BG_PLATES[name] = Image.composite(shade, plate, vignette)
        # Cache small blurred contact shadows; never blur a full 720x1280 layer per frame.
        for width in (105, 150):
            shadow = Image.new("RGBA", (width*2+28, 64), (0,0,0,0))
            sd = ImageDraw.Draw(shadow)
            sd.ellipse((8, 10, width*2+20, 48), fill=(20,36,27,95))
            _SHADOWS[width] = shadow.filter(ImageFilter.GaussianBlur(10))


def background_frame(t: float, seed: int, lighting: str = "bright noon") -> Image.Image:
    """Animated camera drift over pre-graded cinematic park plates."""
    plate = _BG_PLATES.get(lighting, _BG_PLATES.get("bright noon"))
    if plate is None:
        raise RuntimeError("Background plates are not loaded")
    nw, nh = plate.size
    max_x, max_y = max(0, nw-W), max(0, nh-H)
    drift_x = 0.50 + 0.30*math.sin(t*0.31 + seed%11)
    drift_y = 0.45 + 0.30*math.sin(t*0.23 + 1.4)
    impact = math.exp(-max(0.0,t-11.4)*4.0)*math.sin(max(0.0,t-11.4)*28.0) if 11.4 <= t <= 12.4 else 0.0
    cx = max_x*drift_x + impact*10
    cy = max_y*drift_y + impact*7
    return plate.crop((int(cx), int(cy), int(cx)+W, int(cy)+H)).convert("RGBA")


def draw_text_stroke(d, xy, text, fnt, fill, stroke=(24,34,48,230), sw=2, anchor="mm"):
    d.text(xy, text, font=fnt, fill=fill, anchor=anchor, stroke_width=sw, stroke_fill=stroke)


def draw_drone(d, x, y, t, alpha=255):
    # Slightly oversized delivery quadcopter with a detailed shell, rotors and lens.
    q=1.22
    rotor = 8*math.sin(t*42)
    arm=(29,43,56,alpha); body=(241,247,251,alpha); outline=(49,75,96,alpha)
    d.line((x-int(26*q),y-int(5*q),x-int(88*q),y-int(28*q)), fill=arm, width=int(12*q))
    d.line((x+int(26*q),y-int(5*q),x+int(88*q),y-int(28*q)), fill=arm, width=int(12*q))
    for rx in (x-int(94*q),x+int(94*q)):
        d.ellipse((rx-int(40*q),y-int(49*q)+rotor,rx+int(40*q),y-int(31*q)+rotor), fill=(220,242,255,alpha//2), outline=(245,255,255,alpha), width=3)
        d.ellipse((rx-int(7*q),y-int(57*q),rx+int(7*q),y-int(27*q)), fill=(64,190,232,alpha))
    d.rounded_rectangle((x-int(67*q),y-int(31*q),x+int(67*q),y+int(33*q)), radius=int(28*q), fill=body, outline=outline, width=5)
    d.ellipse((x-int(19*q),y-int(12*q),x+int(19*q),y+int(26*q)), fill=(20,39,58,alpha), outline=(89,203,245,alpha), width=4)
    d.ellipse((x-int(7*q),y-int(1*q),x+int(7*q),y+int(13*q)), fill=(39,183,239,alpha))
    d.ellipse((x-int(50*q),y-int(21*q),x-int(37*q),y-int(8*q)), fill=(255,92,77,alpha))
    d.ellipse((x+int(37*q),y-int(21*q),x+int(50*q),y-int(8*q)), fill=(80,224,255,alpha))
    d.line((x-int(35*q),y+int(31*q),x-int(35*q),y+int(54*q),x+int(35*q),y+int(54*q),x+int(35*q),y+int(31*q)), fill=(55,73,91,alpha), width=4)


def draw_pizza_box(d, x, y, scale=1.0, alpha=255, tilt=0):
    # Stylized three-quarter delivery carton with lid rim, logo and toppings.
    rw=int(66*scale); rh=int(44*scale)
    shadow=(20,33,42,alpha//3)
    d.ellipse((x-rw,y+rh-2,x+rw,y+rh+14), fill=shadow)
    d.rounded_rectangle((x-rw,y-rh,x+rw,y+rh), radius=max(3,int(8*scale)), fill=(187,103,43,alpha), outline=(255,224,165,alpha), width=max(2,int(3*scale)))
    d.rounded_rectangle((x-rw+5,y-rh+5,x+rw-5,y+rh-5), radius=max(2,int(5*scale)), fill=(255,210,139,alpha), outline=(255,244,218,alpha), width=2)
    d.polygon([(x-rw+9,y-rh+8),(x+rw-9,y-rh+8),(x+rw-19,y-rh-12),(x-rw+19,y-rh-12)], fill=(255,225,171,alpha), outline=(187,103,43,alpha))
    d.text((x,y-3), "PIZZA", font=font(max(12,int(19*scale))), fill=(174,48,26,alpha), anchor="mm", stroke_width=1, stroke_fill=(255,235,195,alpha))
    for dx,dy in [(-23,-20),(19,-20),(0,17)]:
        rr=max(3,int(6*scale));d.ellipse((x+dx*scale-rr,y+dy*scale-rr,x+dx*scale+rr,y+dy*scale+rr),fill=(201,49,39,alpha))


def draw_phone(d, x, y, t):
    d.ellipse((x-50,y+94,x+50,y+116), fill=(15,31,34,60))
    d.rounded_rectangle((x-29,y-76,x+29,y+78), radius=10, fill=(30,39,53,255), outline=(246,249,255,255), width=4)
    d.rounded_rectangle((x-23,y-65,x+23,y+62), radius=6, fill=(73,160,218,255))
    d.ellipse((x-8,y+65,x+8,y+70), fill=(245,248,255,255))
    if t>12.5:
        d.text((x,y-5), "3", font=font(26), fill=(255,255,255,255), anchor="mm", stroke_width=1, stroke_fill=(20,45,68,255))


def draw_props(d, ep, t, mx, seed):
    gag=ep.get("gag","pizza")
    if gag=="pizza":
        dx=int(820-470*smooth(2.0,4.2,t));dy=int(360+math.sin(t*5.5)*12)
        if t<14.6:
            draw_drone(d,dx,dy,t,int(255*(1-smooth(14.2,15.1,t))))
        if 2.4<t<15.4:
            u=smooth(8.0,12.8,t)
            if t<8.0:
                px,py=dx,dy+112
            else:
                px=lerp(dx,mx+8,u)
                py=dy+112+125*u-250*math.sin(math.pi*u)
            if t>13.0:
                px=mx+8;py=510+16*math.sin(t*8)
            draw_pizza_box(d,int(px),int(py),1.04)
    elif gag in ("selfie","banana"):
        draw_phone(d,560,815,t)
        # foreground banana peel with curved tips
        bx,by=540,1090
        d.ellipse((bx-60,by+20,bx+60,by+38),fill=(27,39,25,60))
        d.arc((bx-52,by-22,bx+52,by+50),185,355,fill=(255,197,24,255),width=18)
        d.line((bx-45,by+2,bx-88,by-47),fill=(255,208,32,255),width=12)
        d.line((bx+42,by+3,bx+83,by-45),fill=(255,208,32,255),width=12)
        if t>13.5:
            d.text((bx,by-66),"CLICK!",font=font(27),fill=(255,236,83,255),anchor="mm",stroke_width=3,stroke_fill=(68,45,23,255))
    elif gag=="snack":
        q=smooth(5.2,11.8,t);sx=570-250*q;sy=800-300*math.sin(math.pi*q)
        d.rounded_rectangle((sx-49,sy-57,sx+49,sy+57),17,fill=(248,169,30,255),outline=(255,244,202,255),width=5)
        d.text((sx,sy),"SNACK",font=font(15),fill=(105,48,14,255),anchor="mm")
    elif gag=="umbrella":
        q=math.sin(t*3)*.22
        d.pieslice((480,560,680,760),180,360,fill=(231,53,88,255),outline=(255,244,244,255),width=5)
        d.line((580,660,580+int(40*math.sin(t*3)),895),fill=(47,56,68,255),width=9)
    elif gag=="remote":
        d.rounded_rectangle((535,825,625,1010),20,fill=(36,42,56,255),outline=(248,249,255,255),width=5)
        d.ellipse((562,845,598,881),fill=(244,51,54,255));d.text((580,935),"DO\nNOT",font=font(17),fill=(255,255,255,255),anchor="mm",align="center")
    elif gag=="chair":
        sx=565-145*smooth(6,12,t)
        d.rounded_rectangle((sx-92,885,sx+92,935),16,fill=(116,65,37,255),outline=(242,197,130,255),width=4)
        d.rounded_rectangle((sx-78,755,sx+78,885),16,fill=(159,87,43,255),outline=(242,197,130,255),width=4)
    elif gag=="balloon":
        by=460+math.sin(t*2.1)*35
        d.ellipse((535,by-70,655,by+78),fill=(245,55,112,255),outline=(255,239,246,255),width=5)
        d.line((595,by+77,570,830),fill=(255,255,255,225),width=3)
    elif gag=="skate":
        sx=555-210*smooth(6,12,t)
        d.rounded_rectangle((sx-95,1060,sx+95,1095),15,fill=(235,65,48,255),outline=(255,244,226,255),width=4)
        for wx in [sx-58,sx+58]:d.ellipse((wx-13,1083,wx+13,1109),fill=(26,37,51,255))
    elif gag=="dogtoy":
        d.ellipse((548,900,650,1002),fill=(247,188,43,255),outline=(255,244,210,255),width=4)
        d.ellipse((555,866,596,919),fill=(255,214,112,255));d.ellipse((605,866,646,919),fill=(255,214,112,255))
    elif gag=="hat":
        d.ellipse((520,900,670,955),fill=(33,92,170,255));d.arc((554,810,660,945),180,360,fill=(54,123,202,255),width=38)
    elif gag=="cone":
        d.polygon([(590,810),(655,1080),(525,1080)],fill=(247,104,25,255),outline=(255,248,228,255))
        d.rectangle((541,982,640,1006),fill=(255,255,255,255))


def pose_name(t, gag):
    if t<2.3:return "proud"
    if gag=="selfie" and t<4.8:return "selfie"
    if t<4.5:return "idle"
    if 4.5<=t<7.0:return "run_a" if int(t*8)%2==0 else "run_b"
    if 7.0<=t<8.8:return "reach"
    if 8.8<=t<10.9:return "shocked"
    if 10.9<=t<12.5:return "slip"
    if 12.5<=t<14.2:return "fall"
    if 14.2<=t<15.8:return "dazed"
    if 15.8<=t<16.8:return "recover"
    return "celebrate"


def blended_pose(t: float, gag: str) -> Image.Image:
    """Crossfade larger pose changes to reduce hard sprite pops.

    The fast run_a/run_b cycle is deliberately kept crisp rather than ghosted.
    """
    current_name = pose_name(t, gag)
    previous_t = max(0.0, t - 0.14)
    previous_name = pose_name(previous_t, gag)
    if previous_name == current_name:
        return POSES[current_name]
    if current_name in ("run_a", "run_b") and previous_name in ("run_a", "run_b"):
        return POSES[current_name]
    progress = clamp((t - previous_t) / 0.14)
    a = POSES[previous_name]
    b = POSES[current_name]
    if a.size != b.size:
        b = b.resize(a.size, Image.Resampling.LANCZOS)
    return Image.blend(a, b, smooth(0.0, 1.0, progress))


def caption_for(ep,t):
    for a,b,txt in ep.get("captions",[]):
        if a<=t<b:return txt
    return ""


def add_vignette(im, strength=42):
    # Vignette is baked into the background plate during asset loading.
    return im.convert("RGB")


def render_frame(t, ep, seed):
    im=background_frame(t,seed,ep.get("lighting","bright noon"))
    d=ImageDraw.Draw(im,"RGBA")
    # Airborne pollen and subtle light specks create depth, not visual clutter.
    for i in range(30):
        x=(i*83+int(t*(9+i%4))+seed%71)%W
        y=(i*117+seed%139+int(math.sin(t*.7+i)*8))%760
        r=2+(i%3)
        d.ellipse((x-r,y-r,x+r,y+r),fill=(255,247,207,70))
    # Sparse soft glints in the sunlit park; their motion is deterministic per episode.
    for i in range(5):
        x=(seed*3+i*151+int(t*(16+i*2)))%W
        y=260+(i*197+int(math.sin(t*1.3+i)*13))%730
        d.ellipse((x-5,y-5,x+5,y+5),fill=(255,255,238,80))
    gag=ep.get("gag","pizza")
    # Prop stage behind the mascot; mascot is the clear focal point.
    draw_props(d,ep,t,350,seed)
    # Hero performance: larger mascot, strong silhouette, intentional action staging.
    mx=360+math.sin(t*1.7)*10
    if 4.4<t<7.2:mx=360+math.sin(t*5.4)*47
    if 10.8<t<14.2:mx=360+72*smooth(10.8,13.5,t)
    baseline=1190
    bounce=0
    if 4.4<t<7.2:bounce=abs(math.sin(t*11.2))*65
    if 10.8<t<12.6:bounce=-92*smooth(10.8,12.2,t)
    if 12.5<t<14.3:bounce=42*math.sin((t-12.5)*5)
    # Cached soft contact shadow; much faster than filtering a full-frame layer.
    shadow_w=150 if t<12 else 105
    shadow=_SHADOWS[shadow_w]
    im.alpha_composite(shadow,(int(mx-shadow_w-8),int(baseline-15)))
    action=pose_name(t,gag)
    pose=blended_pose(t,gag)
    # Gentle squash/stretch sells footfalls and impact without distorting the mascot identity.
    gait=math.sin(t*math.tau*2.2)
    squash=0.0
    if 4.4<t<7.2:
        squash=0.035*abs(gait)
    if 11.2<t<14.3:
        squash=0.055*math.sin((t-11.2)*math.pi/1.55)
    base_scale=2.00 if action not in ("fall","slip") else 2.06
    sx=base_scale*(1.0+0.35*squash)
    sy=base_scale*(1.0-0.65*squash)
    sw,sh=int(420*sx),int(420*sy)
    cache_key=(action,sw*1000+sh)
    if pose is POSES.get(action):
        sprite=_SCALED_POSES.get(cache_key)
        if sprite is None:
            sprite=pose.resize((sw,sh),Image.Resampling.LANCZOS)
            _SCALED_POSES[cache_key]=sprite
    else:
        sprite=pose.resize((sw,sh),Image.Resampling.LANCZOS)
    rot=math.sin(t*7)*3.0 if action.startswith("run") else (16 if action=="slip" else -17 if action=="fall" else 0)
    if abs(rot) > 0.55:
        sprite=sprite.rotate(rot,resample=Image.Resampling.BICUBIC,expand=False)
    # A light two-frame trail sells the fastest movement beats.
    if action.startswith("run") or action in ("slip","fall"):
        ghost=sprite.copy()
        ghost.putalpha(ghost.getchannel("A").point(lambda a: int(a*0.12)))
        im.alpha_composite(ghost,(int(mx-sw/2-18),int(baseline-bounce-sh+20)))
    pos=(int(mx-sw/2),int(baseline-bounce-sh+20))
    im.alpha_composite(sprite,pos)
    d=ImageDraw.Draw(im,"RGBA")
    # Gag props are drawn once in draw_props to avoid duplicate overlapping objects.
    if gag in ("selfie","banana") and t>13:
        d.text((350,510),"CLICK!",font=font(34),fill=(255,232,73,255),anchor="mm",stroke_width=4,stroke_fill=(82,47,22,255))
    # Comic burst with varied rays, star highlights and controlled timing.
    if 10.8<t<15.7:
        q=smooth(10.8,11.4,t)*(1-smooth(15.2,15.7,t))
        for a in range(0,360,30):
            ang=math.radians(a);cx=mx+math.cos(ang)*188;cy=730+math.sin(ang)*150
            r=7+int(5*math.sin(t*12+a))
            d.polygon([(cx,cy-r*2),(cx+r,cy),(cx,cy+r*2),(cx-r,cy)],fill=(255,221,62,int(220*q)))
    # Caption plate, safe margins and clear typography.
    cap=caption_for(ep,t)
    if cap:
        d.rounded_rectangle((34,54,686,150),radius=24,fill=(10,28,48,218),outline=(255,255,255,225),width=3)
        draw_text_stroke(d,(360,102),cap,font(25),(255,255,255,255),sw=2)
    # Small brand tag only; avoids giant distracting watermark.
    d.rounded_rectangle((222,1215,498,1260),radius=18,fill=(10,35,57,155),outline=(255,255,255,80),width=1)
    d.text((360,1237),"SLAPSTICK ORBIT",font=font(16),fill=(255,255,255,235),anchor="mm")
    return im.convert("RGB")


def render_video(episode_path,out_path):
    load_assets()
    ep=json.loads(Path(episode_path).read_text(encoding="utf-8"))
    seed=int(ep.get("seed",1));random.seed(seed)
    out_path=Path(out_path);out_path.parent.mkdir(parents=True,exist_ok=True)
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",str(out_path)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(TOTAL):
            frame=render_frame(i/FPS,ep,seed)
            proc.stdin.write(frame.tobytes())
            if i%24==0:print(f"Premium illustrated render: {i}/{TOTAL} frames",flush=True)
        proc.stdin.close();rc=proc.wait()
    except Exception:
        try:proc.stdin.close()
        except Exception:pass
        proc.kill();proc.wait();raise
    if rc!=0 or not out_path.exists() or out_path.stat().st_size<150000:
        raise RuntimeError("Illustrated render failed or produced an empty/undersized MP4")
    print("Rendered scene video:",out_path,out_path.stat().st_size,"bytes",flush=True)

if __name__=="__main__":
    if len(sys.argv)!=3:raise SystemExit("Usage: python src/2d_scene.py episode.json output.mp4")
    render_video(sys.argv[1],sys.argv[2])
