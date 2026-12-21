"""Slapstick Orbit 2D scene engine — action-led animation edition.
Keeps the same white Orbit stickman and red sneakers while adding clear acting,
prop trajectories, location-specific backgrounds, camera motion and captions.
"""
import math, os, subprocess, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from asset_manager import choose as choose_asset

W, H, FPS, DURATION = 720, 1280, 24, 20
TOTAL = FPS * DURATION
_BG_CACHE = {}
_SCENE_BG_CACHE = {}
_WORLD_VARIATION_CACHE = {}
_OPTIONAL_IMAGE_CACHE = {}

def clear_render_caches():
    """Release per-episode full-frame caches between QA renders."""
    _BG_CACHE.clear()
    _SCENE_BG_CACHE.clear()
    _WORLD_VARIATION_CACHE.clear()

PALETTES = [
    ((18, 65, 105), (15, 135, 182), (60, 210, 245)),
    ((63, 42, 89), (180, 81, 130), (255, 186, 105)),
    ((30, 78, 67), (105, 157, 100), (221, 212, 126)),
    ((70, 47, 34), (177, 107, 47), (247, 203, 114)),
    ((35, 48, 91), (88, 120, 195), (180, 207, 255)),
    ((65, 37, 63), (172, 72, 123), (246, 160, 190)),
    ((24, 76, 89), (36, 155, 167), (126, 229, 212)),
    ((67, 68, 78), (142, 157, 174), (228, 235, 241)),
]

def ease(a, b, x):
    q = max(0.0, min(1.0, (x-a)/(b-a)))
    return q*q*(3-2*q)

def lerp(a,b,t): return a+(b-a)*max(0,min(1,t))

def font(size, bold=False):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def rr(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius, fill=fill, outline=outline, width=width)

def line(draw, points, fill, width):
    draw.line(points, fill=fill, width=width, joint="curve")

def gradient(top, bottom):
    strip = Image.new("RGB", (1,H))
    strip.putdata([tuple(round(top[c]*(1-y/(H-1))+bottom[c]*(y/(H-1))) for c in range(3)) for y in range(H)])
    return strip.resize((W,H)).convert("RGBA")

def _build_static_background(location, palette, t, ep=None):
    top, floor, accent = PALETTES[palette % len(PALETTES)]
    im = gradient(top, floor)
    if ep:
        seed=ep.get("scene_seed",ep.get("background_variant",0))
        asset_path=choose_asset("background",location,seed)
        if asset_path:
            key=str(asset_path)
            try:
                if key not in _BG_CACHE:
                    with Image.open(asset_path) as source:
                        source=source.convert("RGBA")
                        sw,sh=source.size
                        scale=max(W/sw,H/sh)
                        source=source.resize((int(sw*scale),int(sh*scale)),Image.Resampling.LANCZOS)
                        left=(source.width-W)//2; top_crop=(source.height-H)//2
                        _BG_CACHE[key]=source.crop((left,top_crop,left+W,top_crop+H))
                im=Image.alpha_composite(im,_BG_CACHE[key].copy())
            except Exception as exc:
                print(f"Optional background asset skipped: {exc}",flush=True)
    d = ImageDraw.Draw(im, "RGBA")
    # Atmospheric sky glow
    glow = Image.new("RGBA",(W,H),(0,0,0,0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((100+int(12*math.sin(t*.35)),30,640+int(12*math.sin(t*.35)),520),fill=(*accent,35))
    glow = glow.filter(ImageFilter.GaussianBlur(65))
    im = Image.alpha_composite(im,glow)
    d = ImageDraw.Draw(im,"RGBA")

    if location == "beach":
        # sky, animated sea bands and warm sand
        d.ellipse((515,130,650,265),fill=(255,218,111,255))
        d.rectangle((0,580,W,870),fill=(25,139,190,255))
        for band in range(5):
            y=620+band*48
            pts=[]
            for x in range(0,W+10,10):
                pts.append((x,y+int(9*math.sin(x*.024+t*1.7+band))))
            line(d,pts,(145,231,242,170),5)
        d.rectangle((0,875,W,H),fill=(232,194,124,255))
        for i in range(35):
            x=(i*83+int(t*16))%W; y=900+(i*53)%330
            d.ellipse((x,y,x+4,y+4),fill=(255,240,200,150))
        # palm trees
        for x in [55,665]:
            line(d,[(x,890),(x+10,610),(x+32,420)],(117,76,42,255),22)
            for a in range(5):
                ang=math.radians(205+a*28)
                ex=x+32+int(math.cos(ang)*135); ey=420+int(math.sin(ang)*90)
                line(d,[(x+32,420),(ex,ey)],(34,117,69,255),15)
        # Beach umbrella is a real story obstacle
        ux,uy=570,760
        line(d,[(ux,uy),(ux,930)],(102,59,36,255),9)
        d.pieslice((ux-118,uy-92,ux+118,uy+92),180,360,fill=(238,74,73,255),outline=(255,245,225,255),width=4)
        for ex in [ux-58,ux,ux+58]:
            line(d,[(ux,uy),(ex,uy-87)],(255,244,224,220),3)
    elif location == "park":
        d.rectangle((0,870,W,H),fill=(57,133,70,255))
        for x in [90,625]:
            line(d,[(x,890),(x,540)],(103,67,40,255),22)
            for ox,oy,r in [(-45,-30,95),(25,-100,110),(65,-15,90),(-70,-120,82)]:
                d.ellipse((x+ox-r/2,540+oy-r/2,x+ox+r/2,540+oy+r/2),fill=(40,139,76,255))
        rr(d,(215,830,505,865),12,(124,73,37,255))
        for x in [245,475]: line(d,[(x,850),(x,940)],(65,49,37,255),12)
    elif location in ("city_street","rooftop"):
        d.rectangle((0,860,W,H),fill=(51,57,70,255))
        for x,bh in [(10,480),(130,420),(500,530),(620,455)]:
            d.rectangle((x,860-bh,x+95,860),fill=(31,48,78,255),outline=(*accent,150),width=3)
            for yy in range(430,840,65):
                for xx in [x+20,x+57]:
                    d.rectangle((xx,yy,xx+18,yy+24),fill=(*accent,150))
        for x in range(0,W,120): d.line((x,900,x+80,900),fill=(245,240,210,150),width=5)
    elif location=="skatepark":
        d.rectangle((0,850,W,H),fill=(72,78,88,255))
        # two clean skate ramps and rail; avoid logos/trademarks
        d.polygon([(0,865),(0,760),(175,865)],fill=(112,121,135,255),outline=(*accent,220))
        d.polygon([(480,865),(650,700),(720,720),(720,865)],fill=(117,126,140,255),outline=(*accent,220))
        line(d,[(215,790),(430,790)],(210,220,230,255),7)
        for x in [240,405]: line(d,[(x,790),(x,860)],(48,58,72,255),7)
        d.text((360,300),"SKATE ZONE",font=font(30,True),fill=(*accent,220),anchor="mm")
    elif location=="museum":
        d.rectangle((0,850,W,H),fill=(48,48,66,255))
        for x in [60,250,440,630]:
            d.rectangle((x,210,x+35,850),fill=(95,86,104,255))
            d.ellipse((x-50,170,x+85,240),fill=(255,225,150,55))
        rr(d,(230,550,490,800),18,(24,31,49,255),(*accent,220),4)
        rr(d,(285,480,435,555),12,(9,17,31,255),(*accent,160),3)
        d.text((360,380),"QUIET GALLERY",font=font(24,True),fill=(255,255,255,220),anchor="mm")
    elif location=="snowpark":
        d.rectangle((0,0,W,875),fill=(188,218,238,255))
        d.polygon([(0,820),(180,620),(330,825),(520,590),(720,835)],fill=(238,247,255,255))
        d.rectangle((0,850,W,H),fill=(245,249,253,255))
        for x in [75,645]:
            line(d,[(x,880),(x,570)],(85,80,73,255),18)
            for k in range(4):
                yy=590+k*52
                d.polygon([(x-80+k*8,yy+60),(x,yy-35),(x+80-k*8,yy+60)],fill=(43,105,89,255))
        for k in range(12):
            x=(k*71+int(18*t))%720;y=150+(k*83)%480
            d.ellipse((x,y,x+4,y+4),fill=(255,255,255,235))
    elif location=="cafe":
        d.rectangle((0,0,W,850),fill=(101,66,57,255))
        for x in [70,270,470]:
            rr(d,(x,210,x+150,480),12,(42,65,82,255),(*accent,180),4)
            d.rectangle((x+14,235,x+136,455),fill=(18,38,55,255))
        d.rectangle((0,760,W,890),fill=(126,76,54,255))
        for x in [90,540]:
            rr(d,(x,500,x+95,820),10,(70,47,40,255),(220,177,123,255),3)
        d.text((360,150),"ORBIT CAFE",font=font(30,True),fill=(255,235,210,255),anchor="mm")
    elif location=="mall":
        d.rectangle((0,0,W,875),fill=(79,104,130,255))
        d.rectangle((0,760,W,900),fill=(102,112,125,255))
        # Tall glass entrance with sliding panels and sensor bar.
        rr(d,(180,260,540,845),12,(13,31,55,235),(190,225,245,255),5)
        d.rectangle((196,278,350,826),fill=(72,146,177,115),outline=(197,237,250,220),width=3)
        d.rectangle((370,278,524,826),fill=(72,146,177,115),outline=(197,237,250,220),width=3)
        d.rectangle((278,215,442,244),fill=(*accent,230))
        d.text((360,170),"MALL ENTRY",font=font(28,True),fill=(255,255,255,225),anchor="mm")
        d.rectangle((0,875,W,H),fill=(66,72,84,255))
    elif location=="laundry_room":
        d.rectangle((0,0,W,850),fill=(67,100,124,255))
        d.rectangle((0,850,W,H),fill=(167,178,188,255))
        for x in (45,265,485):
            rr(d,(x,390,x+175,865),18,(215,224,230,255),(81,111,132,255),5)
            d.ellipse((x+25,485,x+150,735),fill=(17,35,56,255),outline=(163,203,220,255),width=7)
            d.ellipse((x+42,502,x+133,718),fill=(82,128,155,220),outline=(223,237,245,255),width=3)
            d.line((x+35,430,x+140,430),fill=(93,118,132,255),width=7)
        d.text((360,210),"SPIN CYCLE",font=font(30,True),fill=(255,255,255,235),anchor="mm")
    elif location=="garden":
        d.rectangle((0,0,W,870),fill=(117,182,204,255))
        d.ellipse((525,105,655,235),fill=(255,224,132,255))
        d.rectangle((0,850,W,H),fill=(68,139,69,255))
        for x in (80,625):
            line(d,[(x,900),(x-4,560)],(108,70,42,255),18)
            for dx,dy in [(-60,-20),(0,-70),(60,-5)]:
                d.ellipse((x+dx-55,500+dy-45,x+dx+55,500+dy+45),fill=(45,145,78,255))
        for x in (160,360,555):
            d.ellipse((x-30,760,x+30,820),fill=(220,115,151,255))
            d.line((x,820,x,870),fill=(39,117,59,255),width=8)
        d.text((360,200),"ORBIT GARDEN",font=font(28,True),fill=(255,255,255,225),anchor="mm")
    elif location=="cinema_lobby":
        d.rectangle((0,0,W,875),fill=(31,24,55,255))
        d.rectangle((0,875,W,H),fill=(52,48,70,255))
        rr(d,(70,170,650,405),20,(9,13,33,255),(244,74,95,255),5)
        d.text((360,270),"NOW SHOWING",font=font(32,True),fill=(255,220,142,255),anchor="mm")
        for x in (90,520):
            rr(d,(x,500,x+105,820),12,(119,58,53,255),(255,190,120,210),4)
            d.ellipse((x+18,540,x+87,650),fill=(255,190,76,255))
        d.text((360,455),"SNACK BAR",font=font(24,True),fill=(255,235,215,230),anchor="mm")
    elif location in ("delivery_room","office_lobby","building_lobby","office","workshop","arcade","car_wash"):
        d.rectangle((28,180,692,875),fill=(5,28,53,180),outline=(*accent,210),width=4)
        for x in [75,240,405,570]:
            rr(d,(x,235,x+105,825),9,(13,58,88,205),(*accent,130),3)
        if location=="arcade":
            for x in [80,250,420,585]:
                rr(d,(x,380,x+86,820),14,(120,38,125,255),(*accent,255),4)
                d.ellipse((x+25,445,x+60,480),fill=(255,220,70,255))
        elif location=="car_wash":
            for x in range(95,670,75):
                line(d,[(x,260),(x-35,790)],(*accent,190),18)
        elif location=="delivery_room":
            d.ellipse((240,250,480,490),outline=(*accent,100),width=8)
    else:
        d.rectangle((0,875,W,H),fill=(*floor,255))
        if location=="supermarket":
            for y in [320,520,720]:
                d.rectangle((35,y,685,y+18),fill=(116,78,48,255))
                for x in range(65,660,95):
                    rr(d,(x,y-75,x+50,y),6,(220,105+(x%60),65,255),(255,226,150,180),2)
        elif location=="gym":
            d.rectangle((525,460,680,870),fill=(23,34,49,255),outline=(*accent,255),width=4)
            d.ellipse((560,505,645,590),outline=(*accent,255),width=8)
        elif location=="living_room":
            rr(d,(55,640,665,875),32,(92,67,126,255),(*accent,255),4)
            rr(d,(240,250,480,525),10,(8,16,31,255),(*accent,255),6)
        elif location=="kitchen":
            d.rectangle((20,600,700,875),fill=(104,74,57,255))
            for x in [65,295,525]:
                rr(d,(x,245,x+130,590),12,(34,94,111,255),(*accent,255),4)

    # subtle parallax dots
    for i in range(16):
        x=(i*71+int(t*17))%720; y=190+(i*131)%620
        d.ellipse((x,y,x+4,y+4),fill=(*accent,95))
    return im

def draw_background(location, palette, t, ep=None):
    """Reuse expensive static environment renders; animate only light overlays.

    The old path rebuilt the gradient, glow blur, architecture and set dressing
    for all 480 frames. Caching that layer materially reduces free-runner time.
    Weather particles, character, props, camera and the beach water remain live.
    """
    seed=int((ep or {}).get("scene_seed",(ep or {}).get("background_variant",0)) or 0)
    key=(location,int(palette)%len(PALETTES),seed%1000000)
    if key not in _SCENE_BG_CACHE:
        _SCENE_BG_CACHE[key]=_build_static_background(location,palette,0,ep).convert("RGBA")
    im=_SCENE_BG_CACHE[key].copy()
    if location=="beach":
        d=ImageDraw.Draw(im,"RGBA")
        for band in range(4):
            y=627+band*54
            pts=[(x,y+int(6*math.sin(x*.025+t*1.7+band))) for x in range(0,W+8,8)]
            line(d,pts,(145,231,242,150),3)
    return im

def _draw_character_sprite(action,t,hook_style="prop-first"):
    sprite=Image.new("RGBA",(330,520),(0,0,0,0))
    d=ImageDraw.Draw(sprite,"RGBA")
    # Act timing phases
    run_windows={
        "beachball":(2.8,7.4),"pizza":(5.5,11.8),"slip":(5.0,9.6),
        "cart":(4.8,10.5),"treadmill":(2.0,18.0),"arcade":(7.5,10.8),
        "skateboard":(4.0,11.5),"vacuum":(7.0,12.5),"laser":(5.2,11.8),
        "snowball":(6.0,14.0),"door":(1.0,7.5),"laundry":(7.0,12.5),
        "sprinkler":(4.0,13.5),"checkout":(1.0,5.0),"kite":(5.0,13.5),
        "popcorn":(8.0,14.0)
    }
    a,b=run_windows.get(action,(3.0,5.8))
    run=ease(a,a+.9,t)*(1-ease(b-.8,b,t))
    impact = ease(12.6,13.2,t)*(1-ease(14.0,14.8,t))
    fall = ease(8.0,9.0,t)*(1-ease(11.4,12.4,t)) if action in ("slip","cart","pizza","beachball","chair","arcade","skateboard","snowball","laser","coffee","door","laundry","sprinkler","checkout","kite","popcorn") else 0
    cold_reaction = (1-ease(0.78,1.12,t)) if hook_style in ("reaction-first","impact-first") else 0.0
    surprise = max(ease(7.0,8.2,t)*(1-ease(10.7,11.7,t)), cold_reaction)
    stride = math.sin(t*12.5)*39*run
    # Character anatomy with articulated limb endpoints
    # hips and body
    d.ellipse((126,286,204,350),fill=(249,251,255,255),outline=(206,224,240,255),width=3)
    rr(d,(118,172,212,325),36,(250,252,255,255),(210,228,242,255),4)
    # arms swing / specific gestures. The first second starts with an intentional
    # reaction/reach pose so the opening frame is not a static standing mascot.
    if t < 1.08 and hook_style == "reaction-first":
        left_elbow=(78,160); left_hand=(38,100)
        right_elbow=(252,160); right_hand=(292,100)
    elif t < 1.08 and hook_style == "impact-first":
        left_elbow=(78,154); left_hand=(28,86)
        right_elbow=(252,154); right_hand=(302,86)
    elif t < 1.08 and hook_style == "prop-first":
        left_elbow=(92,215); left_hand=(60,280)
        right_elbow=(240,185); right_hand=(285,150)
    elif action in ("pizza","beachball") and 9<t<16:
        left_elbow=(88,185); left_hand=(52,112)
        right_elbow=(250,180); right_hand=(284,105)
    elif action=="slip" and 7<t<12:
        left_elbow=(70,160); left_hand=(32,85)
        right_elbow=(260,155); right_hand=(296,62)
    elif action in ("wind_spin","balloon") and 4<t<14:
        left_elbow=(95,150); left_hand=(36,100)
        right_elbow=(235,150); right_hand=(294,72)
    elif action=="vending" and t<1.15:
        # Cold open: right hand reaches for the coin slot; left hand shows the last coin.
        left_elbow=(92,205); left_hand=(72,164)
        right_elbow=(258,185); right_hand=(307,170)
    elif action=="vending" and 1.15<=t<4.2:
        # Orbit checks the empty slot, then leans closer.
        left_elbow=(90,215); left_hand=(60,245)
        right_elbow=(250,190); right_hand=(292,210)
    elif action=="vending" and 4.2<=t<8.5:
        # Repeated machine taps.
        left_elbow=(82,155); left_hand=(44,95)
        right_elbow=(254,155); right_hand=(298,95)
    elif action=="vending" and 8.5<=t<14:
        # Surprise as the wrong snacks begin to fall.
        left_elbow=(75,145); left_hand=(28,80)
        right_elbow=(258,145); right_hand=(306,78)
    elif action=="remote":
        left_elbow=(90,245); left_hand=(68,305)
        right_elbow=(245,205); right_hand=(294,185)
    elif action=="elevator":
        left_elbow=(90,245); left_hand=(65,300)
        right_elbow=(242,180); right_hand=(280,165)
    elif action=="toaster" and 6<t<14:
        left_elbow=(82,165); left_hand=(45,95)
        right_elbow=(248,165); right_hand=(288,90)
    elif action=="arcade" and 5<t<13:
        left_elbow=(92,205); left_hand=(63,145)
        right_elbow=(248,185); right_hand=(286,118)
    elif action=="carwash" and 5<t<15:
        left_elbow=(80,185); left_hand=(45,128)
        right_elbow=(250,185); right_hand=(286,128)
    elif action=="magnet" and 5<t<14:
        left_elbow=(92,215); left_hand=(55,190)
        right_elbow=(245,215); right_hand=(285,190)
    elif action=="chair" and 6<t<13:
        left_elbow=(86,235); left_hand=(58,285)
        right_elbow=(250,235); right_hand=(280,285)
    elif action=="skateboard" and 4<t<14:
        left_elbow=(75,150); left_hand=(24,100)
        right_elbow=(255,150); right_hand=(305,90)
    elif action=="vacuum" and 6<t<14:
        left_elbow=(80,175); left_hand=(40,115)
        right_elbow=(248,170); right_hand=(294,105)
    elif action=="laser" and 5<t<15:
        left_elbow=(90,190); left_hand=(48,155)
        right_elbow=(240,190); right_hand=(288,155)
    elif action=="copier" and 3<t<14:
        left_elbow=(80,220); left_hand=(45,260)
        right_elbow=(250,160); right_hand=(294,120)
    elif action=="snowball" and 5<t<15:
        left_elbow=(65,155); left_hand=(26,85)
        right_elbow=(265,155); right_hand=(305,85)
    elif action=="coffee" and 6<t<15:
        left_elbow=(82,160); left_hand=(44,102)
        right_elbow=(250,160); right_hand=(290,105)
    elif action=="door" and t<8:
        left_elbow=(70,190); left_hand=(32,160)
        right_elbow=(255,190); right_hand=(300,160)
    elif action=="laundry" and 6<t<14:
        left_elbow=(65,150); left_hand=(28,85)
        right_elbow=(265,150); right_hand=(305,85)
    elif action=="sprinkler" and 3<t<15:
        left_elbow=(70,155); left_hand=(28,92)
        right_elbow=(260,155); right_hand=(305,92)
    elif action=="checkout" and t<7:
        left_elbow=(88,225); left_hand=(60,275)
        right_elbow=(250,195); right_hand=(300,205)
    elif action=="kite" and 4<t<15:
        left_elbow=(80,170); left_hand=(42,110)
        right_elbow=(250,145); right_hand=(302,75)
    elif action=="popcorn" and 7<t<15:
        left_elbow=(70,150); left_hand=(30,80)
        right_elbow=(260,150); right_hand=(305,80)
    else:
        left_elbow=(88-int(stride*.45),245); left_hand=(62-int(stride*.65),305)
        right_elbow=(242+int(stride*.45),245); right_hand=(268+int(stride*.65),305)
    shoulder_l=(130,195); shoulder_r=(200,195)
    for sh,el,hand in [(shoulder_l,left_elbow,left_hand),(shoulder_r,right_elbow,right_hand)]:
        line(d,[sh,el,hand],(250,252,255,255),22)
        d.ellipse((hand[0]-17,hand[1]-17,hand[0]+17,hand[1]+17),fill=(255,255,255,255),outline=(220,233,245,255),width=2)
        # glove fingers
        for k in [-1,0,1]:
            d.ellipse((hand[0]+k*8-5,hand[1]+10,hand[0]+k*8+5,hand[1]+23),fill=(255,255,255,255))
    # legs: kick, run, airborne, stumble, stand
    if action=="beachball" and 5<t<7.5:
        l_foot=(85,450);r_foot=(275,330+int(25*math.sin(t*8)))
    elif action=="pizza" and 11<t<14:
        l_foot=(90,447);r_foot=(260,445)
    elif action=="slip" and 8<t<11:
        l_foot=(42,400);r_foot=(290,360)
    elif run:
        l_foot=(110+int(stride),450-abs(int(stride*.65)))
        r_foot=(235-int(stride),450-abs(int(stride*.65)))
    else:
        l_foot=(105,450);r_foot=(235,450)
    hip_l=(139,320);hip_r=(190,320)
    line(d,[hip_l,(120+(l_foot[0]-120)*.5,390),l_foot],(250,252,255,255),24)
    line(d,[hip_r,(205+(r_foot[0]-205)*.5,390),r_foot],(250,252,255,255),24)
    # Red sneakers with white soles, angled to foot direction
    for fx,fy,flip in [(l_foot[0],l_foot[1],-1),(r_foot[0],r_foot[1],1)]:
        rr(d,(fx-37,fy-2,fx+37,fy+32),14,(235,41,53,255),(255,150,155,255),3)
        d.line((fx-25,fy+22,fx+25,fy+22),fill=(255,255,255,255),width=5)
    # Head with expressive face
    hy=88 + int(8*math.sin(t*9)*run) - int(30*fall)
    hx=165
    d.ellipse((hx-77,hy-77,hx+77,hy+77),fill=(255,255,255,255),outline=(208,229,245,255),width=4)
    eye_y=hy-12
    if int(t*3)%11==0:
        d.line((hx-34,eye_y,hx-17,eye_y),fill=(20,31,47,255),width=6)
        d.line((hx+17,eye_y,hx+34,eye_y),fill=(20,31,47,255),width=6)
    else:
        d.ellipse((hx-34,eye_y-13,hx-17,eye_y+14),fill=(18,29,46,255))
        d.ellipse((hx+17,eye_y-13,hx+34,eye_y+14),fill=(18,29,46,255))
    if surprise or impact or (action in ("vending","remote","elevator","door","laundry","sprinkler","checkout","kite","popcorn") and 7<t<13):
        d.ellipse((hx-13,hy+22,hx+13,hy+57),fill=(24,35,51,255))
        d.arc((hx-52,hy-49,hx-12,hy-23),190,345,fill=(30,40,55,255),width=6)
        d.arc((hx+12,hy-49,hx+52,hy-23),195,350,fill=(30,40,55,255),width=6)
    elif action=="slip" and t>7:
        d.arc((hx-24,hy+16,hx+24,hy+55),190,350,fill=(25,37,52,255),width=6)
    else:
        d.arc((hx-24,hy+15,hx+24,hy+50),5,175,fill=(25,37,52,255),width=6)
    return sprite

def character_position(action,t,hook_style="prop-first"):
    x=360;y=860;tilt=0.0
    if action=="beachball":
        x+=75*ease(3.8,5.8,t)-150*ease(8.0,9.8,t)+70*ease(14.3,16.0,t)
        if 5<t<7.2:y-=60*math.sin(math.pi*ease(5,7.2,t))
        if 13<t<14.8:y-=70*math.sin(math.pi*ease(13,14.8,t))
        tilt=-.32*ease(5,6,t)*(1-ease(7,8,t))+.42*ease(13,14,t)*(1-ease(14.5,15.5,t))
    elif action=="pizza":
        x+=25*math.sin(t*2)+90*ease(6.8,8.5,t)*(1-ease(12.5,14,t))
        y-=90*math.sin(math.pi*ease(9.4,13.2,t)) if 9.4<t<13.2 else 0
        tilt=.42*ease(9.8,10.8,t)*(1-ease(14,15,t))
    elif action=="slip":
        x+=90*ease(8,9,t)*(1-ease(11,12.5,t))
        y+=135*ease(8,9.5,t)*(1-ease(11.8,13,t))
        tilt=1.0*ease(7.5,9,t)*(1-ease(11,12.5,t))
    elif action=="wind_spin":
        tilt=math.sin(t*8)*.7*ease(4,6,t)*(1-ease(12,14,t))
        x+=28*math.sin(t*5)*ease(4,6,t)
    elif action=="cart":
        x-=145*ease(6,8,t)*(1-ease(11,13,t))
        y-=25*abs(math.sin(t*10))*ease(6,8,t)*(1-ease(11,13,t))
        tilt=-.35*ease(6,8,t)*(1-ease(11,12,t))
    elif action=="treadmill":
        y-=18*abs(math.sin(t*12))
        tilt=-.12+.03*math.sin(t*12)
    elif action=="vending":
        x += 28*ease(0.2,1.0,t)*(1-ease(3.2,4.1,t))
        x += 24*ease(7.5,8.5,t)*(1-ease(10.2,11.2,t))
        y -= 32*ease(4.0,4.8,t)*(1-ease(5.8,6.6,t))
        y += 48*ease(10.0,11.0,t)*(1-ease(12.0,13.0,t))
        tilt = (-.20*ease(.25,1.1,t)*(1-ease(2.4,3.2,t))
                + .24*ease(7.6,8.5,t)*(1-ease(9.8,10.7,t)))
    elif action=="remote":
        tilt=.05*math.sin(t*2)
        if 7<t<12:tilt=.18
    elif action=="elevator":
        x+=18*math.sin(t*1.1)
        if 12<t<15:x+=30*ease(12,15,t)
    elif action=="balloon":
        y-=90*ease(6,11,t)
        tilt=-.2-.08*math.sin(t*3)*ease(7,11,t)
    elif action=="toaster":
        y-=70*ease(9,10,t)*(1-ease(12,13,t))
        tilt=.18*ease(8,9,t)*(1-ease(12,13,t))
    elif action=="chair":
        x+=60*math.sin(t*3)*ease(5,6,t)
        y+=90*ease(8,9,t)*(1-ease(11,12,t))
        tilt=.4*ease(8,9,t)*(1-ease(11,12,t))
    elif action=="magnet":
        x-=36*ease(7,9,t)*(1-ease(12,14,t))
        tilt=-.18*ease(7,8,t)*(1-ease(12,13,t))
    elif action=="arcade":
        y-=55*ease(9,10,t)*(1-ease(12,13,t))
        tilt=.25*ease(8,9,t)*(1-ease(12,13,t))
    elif action=="carwash":
        x+=20*math.sin(t*4)*ease(6,8,t)
        y-=35*abs(math.sin(t*5))*ease(5,7,t)*(1-ease(13,15,t))
        tilt=.12*math.sin(t*4)*ease(5,7,t)
    elif action=="skateboard":
        x+=150*ease(4,7,t)-95*ease(10,12,t)
        y-=100*math.sin(math.pi*ease(8.2,10.5,t)) if 8.2<t<10.5 else 0
        tilt=.22*math.sin(t*4)*ease(4,6,t)*(1-ease(11,13,t))
    elif action=="vacuum":
        x+=70*ease(6,8,t)*(1-ease(12,14,t))
        y-=90*math.sin(math.pi*ease(8.2,10.5,t)) if 8.2<t<10.5 else 0
        tilt=-.15*ease(7,8,t)*(1-ease(11.5,13,t))
    elif action=="laser":
        x+=65*math.sin(t*3)*ease(5,7,t)
        y+=65*ease(8,9,t)*(1-ease(11,12,t))
        tilt=.45*math.sin(t*5)*ease(6,8,t)*(1-ease(12,14,t))
    elif action=="copier":
        x-=30*ease(8,9,t)*(1-ease(13,14,t))
        y-=35*math.sin(math.pi*ease(8,9.5,t)) if 8<t<9.5 else 0
        tilt=-.12*ease(8,9,t)*(1-ease(12,13,t))
    elif action=="snowball":
        x+=90*ease(5,8,t)-190*ease(10,13,t)
        y-=85*math.sin(math.pi*ease(12.6,14.6,t)) if 12.6<t<14.6 else 0
        tilt=.45*ease(11,12,t)*(1-ease(14,15,t))
    elif action=="coffee":
        x-=35*ease(8,9,t)*(1-ease(13,14,t))
        y-=90*math.sin(math.pi*ease(9.0,11.2,t)) if 9<t<11.2 else 0
        tilt=-.15*math.sin(t*5)*ease(8,9,t)*(1-ease(13,14,t))
    elif action=="door":
        x+=95*ease(1.4,3.0,t)*(1-ease(4.3,5.3,t))
        x-=80*ease(5.6,6.5,t)*(1-ease(7.8,8.8,t))
        tilt=.14*math.sin(t*6)*ease(3,5,t)*(1-ease(8,9,t))
    elif action=="laundry":
        x-=60*ease(7,8.5,t)*(1-ease(11.5,13,t))
        y-=100*math.sin(math.pi*ease(9,11.5,t)) if 9<t<11.5 else 0
        tilt=.25*ease(8.5,9.5,t)*(1-ease(11.5,12.5,t))
    elif action=="sprinkler":
        x+=78*math.sin(t*4.3)*ease(3,5,t)*(1-ease(14,15,t))
        tilt=.34*math.sin(t*5.2)*ease(4,5,t)*(1-ease(14,15,t))
        y-=28*abs(math.sin(t*5))*ease(4,5,t)*(1-ease(13,14,t))
    elif action=="checkout":
        x+=32*ease(1,2.5,t)*(1-ease(5,6,t))
        y-=28*math.sin(math.pi*ease(6,7,t)) if 6<t<7 else 0
        tilt=-.12*ease(2,3,t)*(1-ease(6,7,t))
    elif action=="kite":
        x+=125*ease(5,8,t)*(1-ease(12,14,t))
        y-=42*ease(7,9,t)*(1-ease(12,14,t))
        tilt=-.22*ease(5,6,t)*(1-ease(12,13,t))
    elif action=="popcorn":
        x-=48*ease(7,8,t)*(1-ease(12,13,t))
        y-=54*math.sin(math.pi*ease(9,10.4,t)) if 9<t<10.4 else 0
        tilt=.20*ease(8,9,t)*(1-ease(12,13,t))
    # A micro-move in the opening beat adds an immediate visual cue.
    if t < 1.1:
        q=(1-ease(.72,1.1,t))
        if hook_style=="impact-first":
            y -= 24*q
            tilt += 0.10*q
        elif hook_style=="reaction-first":
            x += 10*q
            tilt -= 0.08*q
        else:
            x -= 9*q
            tilt += 0.05*q
    y-=4*math.sin(t*3.2)
    return x,y,tilt

def draw_character(im,action,t,ep=None):
    hook_style=(ep or {}).get("hook_style","prop-first")
    x,base,tilt=character_position(action,t,hook_style)
    sprite=_draw_character_sprite(action,t,hook_style)
    # Rotate around character center and place on current action position.
    sprite=sprite.rotate(math.degrees(tilt),resample=Image.Resampling.BICUBIC,expand=False)
    top=int(base-480)
    im.alpha_composite(sprite,(int(x-165),top))
    return int(x), int(top+88)

def draw_ball(draw,x,y,r,t):
    # beach ball with colored curved panels, changing rotation
    draw.ellipse((x-r,y-r,x+r,y+r),fill=(255,255,255,255),outline=(22,65,105,255),width=5)
    cols=[(255,70,75,255),(255,220,65,255),(55,185,245,255),(71,204,125,255)]
    for i,col in enumerate(cols):
        a=i*90+t*95
        bbox=(x-r+3,y-r+3,x+r-3,y+r-3)
        draw.pieslice(bbox,int(a),int(a+90),fill=col,outline=(255,255,255,255),width=2)
    draw.ellipse((x-8,y-8,x+8,y+8),fill=(255,255,255,255))

def draw_props(d,ep,t,cx,hy):
    act=ep["action"]
    if act=="beachball":
        # Kick -> sky arc -> rebound off umbrella -> head bonk -> catch
        if t<4.8:
            bx,by=235,855
        elif t<7.6:
            q=ease(4.8,7.6,t);bx=lerp(300,570,q);by=lerp(850,430,q)-100*math.sin(math.pi*q)
        elif t<10.0:
            q=ease(7.6,10,t);bx=lerp(570,570,q);by=lerp(430,670,q)
        elif t<13.8:
            q=ease(10,13.8,t);bx=lerp(570,360,q);by=lerp(670,hy+25,q)-130*math.sin(math.pi*q)
        elif t<15.8:
            q=ease(13.8,15.8,t);bx=lerp(360,cx+10,q);by=lerp(hy+25,560,q)+38*math.sin(math.pi*q)
        else:
            # Settle in Orbit's raised hands for a readable catch pose.
            bx,by=cx+10,560
        r=58
        d.ellipse((bx-r,by-r+14,bx+r,by+r+18),fill=(0,0,0,75))
        draw_ball(d,int(bx),int(by),r,t)
        # visible umbrella rebound path
        if 9.5<t<11.2:
            d.arc((480,490,680,710),180,330,fill=(255,255,255,180),width=8)
    elif act=="pizza":
        # recognizable drone + square pizza box, then a deliberate flight to Orbit
        # Drone enters immediately in the cold open, so viewers see the conflict
        # before a slow setup can trigger another swipe.
        dx=610-265*ease(0.35,3.8,t);dy=405+24*math.sin(t*4)
        d.ellipse((dx-54,dy-14,dx+54,dy+14),fill=(15,28,44,255),outline=(105,226,255,255),width=4)
        for side in [-1,1]:
            d.line((dx+side*25,dy,dx+side*75,dy-20),fill=(15,28,44,255),width=8)
            d.ellipse((dx+side*68-13,dy-34,dx+side*68+13,dy-10),outline=(105,226,255,255),width=3)
        q=ease(5.8,10.8,t);px=dx+(cx-dx)*q;py=dy+140*q-260*math.sin(math.pi*q)
        if t>13: px=cx;py=hy-5
        rr(d,(px-58,py-34,px+58,py+29),9,(243,171,62,255),(255,238,189,255),4)
        for ox,oy in [(-18,-16),(16,-4),(2,15)]:
            d.ellipse((px+ox-8,py+oy-8,px+ox+8,py+oy+8),fill=(190,48,42,255))
    elif act=="slip":
        # phone, banana peel skid
        rr(d,(cx+83,hy-50,cx+137,hy+43),8,(17,28,44,255),(112,220,255,255),3)
        rr(d,(cx+89,hy-41,cx+131,hy+26),4,(66,166,235,255))
        if t>5.5:
            d.arc((cx-70,880,cx+70,940),0,180,fill=(255,213,36,255),width=12)
    elif act=="wind_spin":
        # umbrella canopy is visible and spins
        ux,uy=555,700
        d.pieslice((ux-100,uy-80,ux+100,uy+80),180+int(t*40)%130,360+int(t*40)%130,fill=(232,60,72,255),outline=(255,255,255,255),width=3)
        d.line((ux,uy,ux+int(35*math.sin(t*5)),970),fill=(115,67,40,255),width=8)
        for k in range(4):
            yy=400+k*80;d.line((60,yy,130,yy-18),fill=(255,255,255,110),width=5)
    elif act=="vending":
        # Large glass vending cabinet with spiral tracks and a clear coin slot.
        shake = math.sin(t*34)*8*ease(6.8,7.2,t)*(1-ease(9.2,9.8,t))
        mx=548+shake
        rr(d,(mx,398,mx+132,895),16,(12,25,43,242),(104,218,255,255),5)
        rr(d,(mx+10,410,mx+120,814),10,(28,68,94,235),(147,224,250,210),2)
        # Interior shelves and spirals.
        for yy in (500,620,740):
            d.line((mx+17,yy+48,mx+112,yy+48),fill=(125,177,202,190),width=4)
            for xx in (mx+31,mx+74):
                rr(d,(xx-13,yy-17,xx+16,yy+24),6,(242,151,65,255),(255,230,160,255),2)
                d.arc((xx-10,yy+8,xx+18,yy+43),180,350,fill=(195,210,220,220),width=3)
        # The selected snack gets visibly stuck and wobbles in its spiral.
        wobble=math.sin(t*16)*5*ease(2.0,2.4,t)*(1-ease(8.2,8.8,t))
        snack_x=mx+72+wobble
        snack_y=575+2*math.sin(t*10)
        if t<8.7:
            rr(d,(snack_x-16,snack_y-21,snack_x+18,snack_y+24),5,(255,191,58,255),(255,245,193,255),2)
            d.ellipse((snack_x-7,snack_y-10,snack_x+7,snack_y+5),fill=(210,65,47,255))
        else:
            # Wrong snacks tumble first; selected snack finally escapes later.
            q=ease(8.7,10.1,t)
            for k in range(3):
                fall_y=500+k*52+q*250
                fall_x=mx+35+k*28+math.sin(t*12+k)*10
                if fall_y<890:
                    rr(d,(fall_x-13,fall_y-18,fall_x+14,fall_y+19),5,
                       (255,177-18*k,60+25*k,255),(255,235,180,255),2)
        # Coin slot and a tiny red status LED.
        rr(d,(mx+91,835,mx+120,856),5,(6,15,26,255),(190,220,235,255),2)
        led=(255,65,70,255) if t>1.0 else (85,245,160,255)
        d.ellipse((mx+100,867,mx+112,879),fill=led)
        # A gold coin travels from Orbit's fingers into the slot in the first second.
        coin_q=ease(.05,.95,t)
        coin_x=480+coin_q*70
        coin_y=560+coin_q*275
        if t<1.0:
            d.ellipse((coin_x-12,coin_y-12,coin_x+12,coin_y+12),
                      fill=(255,213,78,255),outline=(255,246,190,255),width=3)
            d.ellipse((coin_x-5,coin_y-5,coin_x+5,coin_y+5),outline=(190,132,35,255),width=2)
        # A rejected coin drops out near the tray as the punchline beat begins.
        if t>11.4:
            q=ease(11.4,12.5,t)
            reject_x=mx+105+q*30
            reject_y=865+q*95
            d.ellipse((reject_x-11,reject_y-11,reject_x+11,reject_y+11),
                      fill=(255,211,75,255),outline=(255,245,190,255),width=2)
    elif act=="treadmill":
        d.polygon([(150,965),(570,965),(625,1040),(100,1040)],fill=(23,30,42,255))
        d.line((155,984,570,984),fill=(100,220,255,255),width=7)
        for k in range(8):
            xx=170+k*50+int(t*70)%50;d.line((xx,992,xx-25,1024),fill=(180,200,215,180),width=3)
    elif act=="cart":
        q=ease(5,11,t);x=590-340*q
        rr(d,(x-62,830,x+62,916),12,(115,166,198,210),(242,249,255,255),4)
        d.line((x-48,915,x-28,1002),fill=(30,39,49,255),width=7)
        d.line((x+48,915,x+28,1002),fill=(30,39,49,255),width=7)
        d.line((x-60,824,x-85,785),fill=(30,39,49,255),width=7)
    elif act=="remote":
        rr(d,(545,790,625,970),14,(19,28,42,255),(130,216,255,255),4)
        for yy in [824,870,916]:d.ellipse((570,yy,598,yy+25),fill=(250,69,76,255))
    elif act=="balloon":
        yy=310+int(280*ease(5,12,t));x=cx+95
        d.line((cx+20,hy-20,x,yy+48),fill=(255,255,255,240),width=3)
        d.ellipse((x-45,yy-40,x+45,yy+50),fill=(243,68,116,255),outline=(255,255,255,255),width=4)
    elif act=="toaster":
        rr(d,(548,805,677,925),17,(39,48,60,255),(225,231,238,255),4)
        for i in range(2):
            yy=755-int(270*ease(7+i,9+i,t))
            rr(d,(575+i*43,yy,605+i*43,yy+50),7,(229,164,70,255),(255,226,150,255),3)
    elif act=="chair":
        x=590-210*ease(6,11,t)
        rr(d,(x-72,845,x+72,918),17,(173,64,64,255),(255,220,205,255),4)
        d.line((x,845,x,725),fill=(173,64,64,255),width=23)
        d.line((x,915,x,960),fill=(35,45,58,255),width=9)
    elif act=="magnet":
        d.arc((530,690,680,845),180,360,fill=(240,65,67,255),width=24)
        for k in range(4):
            xx=545+k*30;yy=740+int(25*math.sin(t*3+k))
            rr(d,(xx,yy,xx+16,yy+75),3,(190,204,219,255))
    elif act=="arcade":
        rr(d,(535,420,685,895),14,(76,31,91,255),(251,151,229,255),5)
        d.ellipse((580,490,640,550),fill=(255,214,68,255))
        d.line((610,560,610,785),fill=(180,193,213,255),width=12)
    elif act=="carwash":
        for k in range(8):
            xx=65+k*84;yy=330+int(40*math.sin(t*5+k))
            d.line((xx,yy,xx-30,yy+380),fill=(90,210,240,175),width=16)


    elif act=="skateboard":
        q=ease(3.8,12,t);bx=200+300*q;by=950-70*math.sin(math.pi*q)
        # board deck
        rr(d,(bx-78,by-10,bx+78,by+14),12,(37,43,58,255),(255,255,255,255),3)
        for wx in [bx-49,bx+49]:
            d.ellipse((wx-12,by+10,wx+12,by+34),fill=(235,64,65,255),outline=(255,255,255,255),width=2)
        if 8<t<11:
            for k in range(4): d.line((bx+85+k*12,by-20,bx+125+k*12,by-36),fill=(255,255,255,140),width=4)
    elif act=="vacuum":
        q=ease(4,13,t);vx=540-330*q;vy=1030+8*math.sin(t*8)
        d.ellipse((vx-58,vy-25,vx+58,vy+25),fill=(24,37,54,255),outline=(105,215,235,255),width=4)
        d.ellipse((vx-17,vy-17,vx+17,vy+17),fill=(255,74,69,255))
        d.ellipse((vx-42,vy+13,vx-25,vy+27),fill=(9,13,22,255))
        d.ellipse((vx+25,vy+13,vx+42,vy+27),fill=(9,13,22,255))
        for k in range(4):
            ang=t*4+k*math.pi/2
            d.line((vx+math.cos(ang)*38,vy+math.sin(ang)*8,vx+math.cos(ang)*49,vy+math.sin(ang)*12),fill=(220,235,245,160),width=3)
    elif act=="laser":
        # freestanding posts and timed beams in a museum security grid
        for xx in [105,260,420,575]:
            d.rectangle((xx-10,820,xx+10,1000),fill=(36,43,57,255),outline=(220,228,238,220),width=2)
            d.ellipse((xx-16,808,xx+16,840),fill=(240,65,65,255))
        if t>5:
            for yy in [610,725,840]:
                alpha=int(110+100*abs(math.sin(t*4+yy)))
                d.line((105,yy,575,yy+int(24*math.sin(t*2+yy))),fill=(255,45,65,alpha),width=5)
    elif act=="copier":
        rr(d,(530,650,690,940),16,(42,51,66,255),(210,224,240,255),4)
        rr(d,(550,690,670,780),7,(15,25,40,255),(110,215,245,255),2)
        d.rectangle((548,845,675,866),fill=(220,229,236,255))
        # Paper stack grows as the copier runs.
        sheets=min(12,max(0,int((t-5)*1.3)))
        for k in range(sheets):
            yy=835-k*7
            d.rectangle((555,yy,665,yy+9),fill=(245,248,250,255),outline=(180,195,205,255),width=1)
        if 7<t<13:
            d.rectangle((cx+60,770,cx+104,820),fill=(255,255,255,245),outline=(190,200,210,255),width=2)
            d.ellipse((cx+70,779,cx+80,789),fill=(25,35,50,255))
            d.ellipse((cx+87,779,cx+97,789),fill=(25,35,50,255))
    elif act=="snowball":
        q=ease(5,13,t);radius=30+170*q;bx=70+420*q;by=940-radius*.72
        d.ellipse((bx-radius,by-radius,bx+radius,by+radius),fill=(239,248,255,255),outline=(185,211,233,255),width=5)
        for k in range(15):
            xx=bx+math.cos(k*2.4+t)*radius*.65
            yy=by+math.sin(k*2.4+t)*radius*.65
            d.ellipse((xx-5,yy-5,xx+5,yy+5),fill=(210,230,246,210))
        if t>14:
            d.ellipse((cx-12,hy+26,cx+12,hy+44),fill=(255,142,48,255))
    elif act=="coffee":
        rr(d,(540,560,685,910),18,(47,40,42,255),(230,193,155,255),4)
        rr(d,(563,605,662,700),10,(15,26,40,255),(175,190,205,255),2)
        d.ellipse((595,620,630,655),fill=(255,214,112,255))
        rr(d,(565,850,655,942),13,(239,238,231,255),(170,185,194,255),3)
        d.arc((638,866,680,920),260,90,fill=(239,238,231,255),width=7)
        if t>8:
            for k in range(5):
                x=560-k*17
                y=735+int(14*math.sin(t*4+k))
                d.ellipse((x-18,y-10,x+18,y+15),fill=(247,243,235,200))


    elif act=="door":
        # Sensor door: panels repeatedly part and close when Orbit approaches.
        # The old 132px maximum gap moved left_edge to x=408 while the frame
        # starts at x=480, causing Pillow to reject a rectangle with x1 < x0.
        # Keep both moving panels inside the 480..690 frame at every animation time.
        open_q=ease(1.2,2.1,t)*(1-ease(4.1,5.2,t)) + ease(5.7,6.3,t)*(1-ease(7.6,8.4,t))
        open_q=max(0.0,min(1.0,open_q))
        center_x=585
        max_gap=100  # leaves a visible 5px frame margin on both sides
        gap=8+(max_gap-8)*open_q
        left_edge=max(480,min(center_x,center_x-gap))
        right_edge=min(690,max(center_x,center_x+gap))
        rr(d,(480,360,690,900),12,(10,25,43,90),(195,228,244,235),4)
        # Explicit guards ensure valid, non-reversed drawing coordinates.
        if left_edge>480:
            d.rectangle((480,360,left_edge,900),fill=(82,162,191,185),outline=(207,239,249,255),width=3)
        if right_edge<690:
            d.rectangle((right_edge,360,690,900),fill=(82,162,191,185),outline=(207,239,249,255),width=3)
        d.rectangle((550,310,634,330),fill=(255,220,105,255))
        if 4.4<t<5.3 or 7.5<t<8.5:
            d.text((585,285),"BEEP!",font=font(24,True),fill=(255,93,92,255),anchor="mm")
    elif act=="laundry":
        # Washer door, spinning drum and socks ejected in a staged burst.
        mx,my=585,760
        rr(d,(mx-85,my-185,mx+85,my+160),18,(202,215,224,255),(74,99,122,255),5)
        d.ellipse((mx-67,my-112,mx+67,my+22),fill=(13,30,48,255),outline=(190,218,231,255),width=7)
        d.ellipse((mx-50,my-96,mx+50,my+6),fill=(82,133,158,255),outline=(221,238,245,255),width=3)
        d.arc((mx-45,my-88,mx+45,my),int(t*85),int(t*85+235),fill=(230,246,250,205),width=5)
        for x in (mx-42,mx-5,mx+32):
            d.ellipse((x-13,my+58,x+15,my+84),fill=(255,255,255,235),outline=(150,174,190,255),width=2)
        if t>7:
            q=ease(7.0,8.5,t)
            for k in range(5):
                sx=mx-35+k*17+math.sin(t*7+k)*20
                sy=my-25-q*220+abs(math.sin(t*6+k))*35
                if sy>180:
                    d.line((sx,sy-18,sx+int(8*math.sin(t*4+k)),sy+13),fill=(245,250,255,255),width=10)
                    d.ellipse((sx-5,sy+8,sx+12,sy+22),fill=(255,255,255,255))
    elif act=="sprinkler":
        sx,sy=575,980
        rr(d,(sx-48,sy-22,sx+48,sy+18),9,(48,61,74,255),(199,221,230,255),3)
        d.ellipse((sx-18,sy-35,sx+18,sy+4),fill=(90,177,210,255),outline=(235,248,255,255),width=2)
        if t>3:
            angle=t*3.4
            for arm in range(5):
                a=angle+arm*math.tau/5
                ex=sx+int(math.cos(a)*225);ey=sy-150+int(math.sin(a)*100)
                d.line((sx,sy-22,ex,ey),fill=(125,222,255,175),width=6)
                for q in range(1,6):
                    px=sx+(ex-sx)*q/6;py=(sy-22)+(ey-(sy-22))*q/6
                    d.ellipse((px-4,py-4,px+4,py+4),fill=(193,240,255,220))
    elif act=="checkout":
        rr(d,(540,470,690,935),18,(42,55,72,255),(195,218,232,255),4)
        rr(d,(560,500,670,625),8,(8,23,40,255),(117,222,247,255),3)
        d.text((615,548),"SCAN ITEM",font=font(15,True),fill=(161,247,213,255),anchor="mm")
        d.rectangle((555,665,675,690),fill=(27,39,55,255))
        d.line((565,678,665,678),fill=(255,75,78,220),width=4)
        rr(d,(560,790,675,885),10,(19,33,48,255),(167,192,208,255),3)
        # Item slides from scanner to bagging area, then the scale flashes.
        if t<7.4:
            ix=510+int(42*ease(3,6,t));iy=735
            rr(d,(ix-18,iy-20,ix+18,iy+22),7,(240,164,63,255),(255,231,170,255),2)
        if 7.0<t<11.5:
            d.ellipse((617,705,647,735),fill=(255,78,78,255))
            d.text((615,748),"REMOVE",font=font(12,True),fill=(255,225,225,255),anchor="mm")
    elif act=="kite":
        q=ease(2,12,t);kx=470+135*math.sin(t*.55);ky=335-125*q+24*math.sin(t*2)
        # Diamond kite with cross spars and tail bows.
        d.polygon([(kx,ky-57),(kx+58,ky),(kx,ky+58),(kx-58,ky)],fill=(242,76,112,255),outline=(255,246,230,255))
        d.line((kx-58,ky,kx+58,ky),fill=(255,241,225,255),width=4)
        d.line((kx,ky-57,kx,ky+58),fill=(255,241,225,255),width=4)
        d.line((cx+45,hy+2,kx,ky+58),fill=(255,255,255,235),width=3)
        for k in range(6):
            tx=kx+int(16*math.sin(t*2+k));ty=ky+70+k*30
            d.ellipse((tx-6,ty-5,tx+6,ty+5),fill=(255,211,93,255))
        if t>11.8:
            d.line((kx,ky+58,kx+100,ky+110),fill=(255,255,255,110),width=3)
    elif act=="popcorn":
        mx,my=580,735
        rr(d,(mx-70,my-150,mx+70,my+125),18,(25,36,52,255),(248,204,126,255),4)
        d.rectangle((mx-48,my-120,mx+48,my+70),fill=(248,189,78,220),outline=(255,241,205,255),width=3)
        d.ellipse((mx-40,my-114,mx+40,my-34),fill=(255,239,198,255))
        # Random-looking but deterministic kernels rise and scatter after the button press.
        if t>6.5:
            for k in range(34):
                q=(k*0.61803398875)%1
                phase=(t*1.7+k*.47)
                px=mx-115+((k*67+int(t*26))%235)
                py=my-45-int((q*210+abs(math.sin(phase))*85)*ease(6.5,8.2,t))
                if 8.2<t<15.5:
                    py += int((t-8.2)*24)
                if 160<py<1070:
                    d.ellipse((px-7,py-6,px+7,py+6),fill=(255,211,105,255),outline=(255,248,215,255),width=1)
        rr(d,(mx-76,910,mx+76,1030),14,(197,50,57,255),(255,222,187,255),4)
        d.text((mx,970),"POP!",font=font(25,True),fill=(255,248,224,255),anchor="mm")

def _build_world_variation(im, ep, t):
    """Seeded location dressing, time-of-day grading, weather and seasonal motion."""
    seed=int(ep.get("scene_seed",ep.get("background_variant",0)) or 0)
    rng=random.Random(seed)
    loc=ep.get("location","park")
    weather=ep.get("weather","clear")
    tod=ep.get("time_of_day","day")
    season=ep.get("season","summer")
    d=ImageDraw.Draw(im,"RGBA")

    # Lighting treatment changes scene mood but keeps Orbit readable.
    if tod=="sunrise":
        overlay=Image.new("RGBA",(W,H),(255,150,100,36))
        im=Image.alpha_composite(im,overlay)
    elif tod=="golden_hour":
        overlay=Image.new("RGBA",(W,H),(255,176,78,38))
        im=Image.alpha_composite(im,overlay)
    elif tod=="sunset":
        overlay=Image.new("RGBA",(W,H),(116,60,130,56))
        im=Image.alpha_composite(im,overlay)
    elif tod=="night":
        overlay=Image.new("RGBA",(W,H),(3,8,28,105))
        im=Image.alpha_composite(im,overlay)
        d=ImageDraw.Draw(im,"RGBA")
        for i in range(30):
            x=(rng.randrange(15,705)+int(t*(2+i%3)))%720
            y=rng.randrange(80,480)
            d.ellipse((x,y,x+2,y+2),fill=(246,250,255,210))
    elif tod=="neon":
        overlay=Image.new("RGBA",(W,H),(22,5,52,35))
        im=Image.alpha_composite(im,overlay)
        d=ImageDraw.Draw(im,"RGBA")
        for x,col in [(22,(50,220,255,125)),(690,(255,70,190,125))]:
            d.rounded_rectangle((x,200,x+7,860),4,fill=col)
    d=ImageDraw.Draw(im,"RGBA")

    # Distinct location-specific set dressing selected by a stable episode seed.
    decor={
        "beach":["surfboard","cooler","sandcastle","beach_flag","bucket","towel"],
        "park":["flowerpot","lamp","picnic_basket","bench_sign","fountain","bike_rack"],
        "city_street":["traffic_light","bus_stop","street_sign","hydrant","mailbox","road_cone"],
        "rooftop":["antenna","planter","water_tank","warning_sign","satellite","roof_vent"],
        "delivery_room":["parcel_stack","route_screen","charging_pad","delivery_sign","crate","barcode_panel"],
        "office_lobby":["plant","wall_clock","directory","water_cooler","sofa","floor_sign"],
        "gym":["weight_rack","mat","water_bottle","scoreboard","towel","timer"],
        "supermarket":["shopping_basket","aisle_sign","produce_crate","price_board","cart_sign","shelf_end"],
        "living_room":["floor_lamp","plant","picture_frame","side_table","book_stack","clock"],
        "building_lobby":["directory","plant","mail_slots","wall_clock","bench_sign","floor_indicator"],
        "kitchen":["fridge_magnet","hanging_pan","fruit_bowl","cabinet_sign","kettle","dish_rack"],
        "office":["desk_lamp","file_stack","wall_clock","plant","notice_board","coffee_mug"],
        "workshop":["tool_board","parts_crate","warning_sign","work_light","gear","safety_chart"],
        "arcade":["neon_sign","token_machine","scoreboard","prize_shelf","game_panel","ticket_roll"],
        "car_wash":["soap_bottle","hose_reel","wash_sign","bucket","foam_tank","squeegee"],
        "skatepark":["rail","ramp_sign","board_rack","safety_sign","bench","cone"],
        "museum":["display_case","pedestal","exhibit_sign","rope_barrier","spotlight","bench"],
        "snowpark":["snowbank","snow_cone","snow_sign","sled","pine_tree","flag"],
        "cafe":["menu_board","coffee_sign","cup_stack","pastry_case","plant","table"],
        "mall":["shop_sign","bench","plant","directory","sale_board","floor_tile"],
        "laundry_room":["laundry_basket","detergent","sock_stack","timer","hanger","towel"],
        "garden":["flowerpot","watering_can","garden_sign","plant","birdbath","sprinkler"],
        "cinema_lobby":["movie_poster","ticket_sign","popcorn_bucket","seat","snack_sign","lamp"]
    }
    options=decor.get(loc,["plant","sign","crate","lamp"])
    count=2+(seed%3)
    for i in range(count):
        prop=options[(seed//(i+1)+i*3)%len(options)]
        side=0 if i%2==0 else 1
        x=(28+((seed>>(i*3))%125)) if side==0 else (555+((seed>>(i*4+2))%115))
        y=360+((seed>>(i*5+1))%370)
        palette=PALETTES[int(ep.get("palette",0))%len(PALETTES)][2]
        color=tuple(palette)+(210,)
        if prop in ("surfboard","mat","towel","squeegee"):
            rr(d,(x,y-76,x+28,y+76),13,color,(255,255,255,165),3)
            d.line((x+14,y-50,x+14,y+48),fill=(255,255,255,160),width=3)
        elif prop in ("sandcastle","produce_crate","parts_crate","crate","bucket","parcel_stack"):
            rr(d,(x-10,y,x+64,y+48),7,(176,119,67,235),(255,231,183,185),2)
            d.line((x,y+15,x+54,y+15),fill=(255,228,178,150),width=2)
            d.line((x,y+31,x+54,y+31),fill=(255,228,178,150),width=2)
        elif prop in ("traffic_light","scoreboard","route_screen","price_board","neon_sign","directory","notice_board","wash_sign","delivery_sign","street_sign","aisle_sign","warning_sign","bench_sign","cabinet_sign","floor_indicator"):
            rr(d,(x-8,y-34,x+92,y+17),7,(7,20,39,235),color,2)
            labels={"traffic_light":"WALK","scoreboard":"SCORE","route_screen":"ROUTE","price_board":"SALE","neon_sign":"PLAY","directory":"INFO","notice_board":"NEWS","wash_sign":"WASH","delivery_sign":"DROP","street_sign":"WAY","aisle_sign":"AISLE","warning_sign":"CAUTION","bench_sign":"REST","cabinet_sign":"OPEN","floor_indicator":"UP"}
            d.text((x+42,y-9),labels.get(prop,"ORBIT"),font=font(12,True),fill=(255,255,255,245),anchor="mm")
        elif prop in ("rail","rope_barrier","board_rack"):
            d.line((x-12,y+15,x+90,y+15),fill=(188,202,217,255),width=8)
            d.line((x,y+15,x,y+70),fill=(75,87,104,255),width=6)
            d.line((x+78,y+15,x+78,y+70),fill=(75,87,104,255),width=6)
        elif prop in ("laundry_basket","popcorn_bucket","watering_can"):
            rr(d,(x-8,y+5,x+78,y+65),10,(63,93,116,235),(225,238,246,210),3)
            for q in range(4):d.arc((x+q*16,y+8,x+q*16+24,y+50),180,350,fill=(240,246,250,160),width=2)
        elif prop in ("display_case","pastry_case","movie_poster"):

            rr(d,(x-8,y-15,x+96,y+75),9,(30,54,77,190),(210,230,241,220),3)
            d.rectangle((x+3,y+22,x+84,y+32),fill=(255,223,167,180))
            d.ellipse((x+23,y-2,x+45,y+20),fill=(232,168,93,220))
        elif prop in ("snowbank","snow_cone"):
            d.ellipse((x-10,y+15,x+84,y+70),fill=(240,248,255,245),outline=(195,220,239,220),width=2)
        elif prop in ("plant","flowerpot"):
            rr(d,(x,y+28,x+40,y+66),5,(151,85,53,255),(255,220,175,165),2)
            d.line((x+20,y+30,x+20,y-22),fill=(39,130,70,255),width=5)
            d.ellipse((x-2,y-24,x+20,y-5),fill=(51,167,88,245))
            d.ellipse((x+18,y-34,x+40,y-13),fill=(51,167,88,245))
        elif prop in ("lamp","floor_lamp","work_light","desk_lamp"):
            d.line((x+18,y-55,x+18,y+45),fill=(33,42,57,255),width=6)
            d.ellipse((x,y-75,x+36,y-45),fill=(255,225,145,225))
        elif prop in ("cooler","water_cooler","foam_tank","kettle","water_bottle","soap_bottle","coffee_mug"):
            rr(d,(x,y-14,x+42,y+55),9,color,(255,255,255,165),3)
            rr(d,(x+10,y-24,x+32,y-12),4,(226,239,245,225))
        elif prop in ("antenna","satellite","bike_rack","hydrant","road_cone"):
            d.line((x+12,y-34,x+12,y+45),fill=(43,50,63,255),width=5)
            d.line((x-8,y-13,x+34,y-13),fill=color,width=5)
        else:
            rr(d,(x,y,x+50,y+38),6,color,(255,255,255,170),2)

    # Weather and seasonal ambience. Particles move deterministically between frames.
    outdoor=loc in ("beach","park","city_street","rooftop","skatepark","snowpark","garden")
    if outdoor and season=="spring":
        for i in range(20):
            x=(i*79+seed%113+int(t*8))%720
            y=890+(i*47)%330
            d.ellipse((x,y,x+4,y+4),fill=(255,190,210,190))
    elif outdoor and season=="autumn":
        for i in range(22):
            x=(i*67+seed%89+int(t*25*(1+i%3)))%720
            y=(i*59+int(t*35+i*9))%1180
            d.ellipse((x,y,x+8,y+5),fill=(236,139,49,190))
    elif outdoor and season=="winter":
        for i in range(26):
            x=(i*53+seed%71+int(math.sin(t+i)*15))%720
            y=(i*73+int(t*26+i*13))%1270
            d.ellipse((x,y,x+4,y+4),fill=(245,250,255,185))
    if weather=="light_rain":
        for i in range(55):
            x=(i*41+seed%137+int(t*120+i*7))%720
            y=(i*83+int(t*210+i*19))%1280
            d.line((x,y,x-7,y+21),fill=(190,220,255,125),width=2)
    elif weather=="snow":
        for i in range(50):
            x=(i*57+seed%83+int(math.sin(t+i)*17))%720
            y=(i*71+int(t*32+i*11))%1280
            d.ellipse((x,y,x+4,y+4),fill=(255,255,255,205))
    elif weather=="breezy":
        for i in range(12):
            x=(i*61+seed%91+int(t*85+i*12))%720
            y=350+i*62
            d.arc((x,y,x+43,y+17),180,350,fill=(245,250,255,110),width=3)
    elif weather=="mist":
        fog=Image.new("RGBA",(W,H),(225,238,248,0))
        fd=ImageDraw.Draw(fog,"RGBA")
        alpha=int(15+8*math.sin(t*.7))
        fd.rectangle((0,500,W,1030),fill=(220,235,245,alpha))
        im=Image.alpha_composite(im,fog)
    elif weather=="sparkles":
        for i in range(22):
            x=(i*97+seed%71+int(math.sin(t*1.5+i)*13))%720
            y=(i*113+180+int(math.cos(t+i)*9))%1120
            d.ellipse((x,y,x+3,y+3),fill=(255,242,170,210))
    return im

def apply_world_variation(im,ep,t):
    """Cache static set dressing; draw only a small number of live ambience particles.

    Architecture, signs, props, lighting overlays and seasonal dressing are stable
    within an episode. Rebuilding hundreds of PIL primitives 480 times was the main
    render-time cost, so cache that layer and animate a compact weather overlay.
    """
    seed=int(ep.get("scene_seed",ep.get("background_variant",0)) or 0)
    key=(seed%1000000,ep.get("location","park"),int(ep.get("palette",0)),
         ep.get("weather","clear"),ep.get("time_of_day","day"),ep.get("season","summer"))
    if key not in _WORLD_VARIATION_CACHE:
        _WORLD_VARIATION_CACHE[key]=_build_world_variation(im.copy(),ep,0).convert("RGBA")
    out=_WORLD_VARIATION_CACHE[key].copy()
    d=ImageDraw.Draw(out,"RGBA")
    weather=ep.get("weather","clear")
    if weather=="light_rain":
        for i in range(24):
            x=(i*53+seed%127+int(t*135+i*9))%720
            y=(i*91+int(t*225+i*17))%1280
            d.line((x,y,x-7,y+18),fill=(190,220,255,125),width=2)
    elif weather=="snow":
        for i in range(24):
            x=(i*59+seed%83+int(math.sin(t+i)*17))%720
            y=(i*73+int(t*34+i*13))%1280
            d.ellipse((x,y,x+4,y+4),fill=(255,255,255,205))
    elif weather=="breezy":
        for i in range(7):
            x=(i*91+seed%89+int(t*90+i*13))%720
            y=360+i*95
            d.arc((x,y,x+48,y+18),180,350,fill=(245,250,255,110),width=3)
    elif weather=="sparkles":
        for i in range(14):
            x=(i*97+seed%71+int(math.sin(t*1.5+i)*13))%720
            y=(i*113+180+int(math.cos(t+i)*9))%1120
            d.ellipse((x,y,x+3,y+3),fill=(255,242,170,210))
    if ep.get("season")=="autumn":
        for i in range(8):
            x=(i*83+seed%97+int(t*28*(1+i%2)))%720
            y=(i*97+int(t*38+i*12))%1180
            d.ellipse((x,y,x+8,y+5),fill=(236,139,49,190))
    return out

def apply_camera(im,ep,t):
    """Five-beat virtual camera: establishing, track, reaction close-up, impact, payoff."""
    seed=int(ep.get("scene_seed",0) or 0)
    mode=ep.get("camera_mode","gentle_push")
    # Smooth shot-to-shot zooms; captions are drawn afterwards and remain crisp.
    shot_specs=[
        (0.0,3.2,1.00),
        (3.2,7.0,1.035),
        (7.0,12.2,1.075),
        (12.2,16.0,1.105),
        (16.0,20.0,1.025)
    ]
    zoom=1.0
    for idx,(a,b,z) in enumerate(shot_specs):
        if a<=t<=b:
            next_z=shot_specs[min(idx+1,len(shot_specs)-1)][2]
            local=ease(a,min(a+0.55,b),t)
            tail=ease(max(a,b-0.55),b,t)
            zoom=lerp(z,next_z,tail*.25) if idx<len(shot_specs)-1 else z
            zoom=lerp(1.0,z,local) if idx==0 else lerp(shot_specs[idx-1][2],z,local)
            break
    if mode=="reaction_punch" and 11.8<t<15.5:
        zoom+=.025*ease(11.8,12.6,t)*(1-ease(14.6,15.5,t))
    elif mode=="documentary":
        zoom+=.008*math.sin(t*.45+(seed%100)/100)
    # Retention cold-open: fast 16% punch-in on the first frame, then pull back
    # into the establishing shot by 1.1s. Subtitle UI is drawn after this crop.
    hook_style=ep.get("hook_style","prop-first")
    hook_blend=1-ease(.55,1.12,t)
    hook_zoom={"impact-first":1.19,"prop-first":1.15,"reaction-first":1.17}.get(hook_style,1.15)
    zoom=max(zoom,1.0+(hook_zoom-1.0)*hook_blend)
    pan=math.sin(t*.35+(seed%31))*(8 if mode in ("drift_left","drift_right") else 3)
    focus_shift={
        "pizza":48,"vending":50,"cart":42,"toaster":40,"arcade":38,
        "beachball":-30,"skateboard":-18,"snowball":-28,"coffee":35,
        "balloon":35,"remote":28,"laser":-18
    }.get(ep.get("action"),0)
    if hook_style=="prop-first": pan += focus_shift*hook_blend
    elif hook_style=="impact-first": pan += (focus_shift*.65)*hook_blend
    shake=(ease(12.4,12.8,t)*(1-ease(13.5,14.2,t)))
    if t<.72: shake=max(shake,0.18*(1-ease(.38,.72,t)))
    dx=pan + math.sin(t*39+seed%13)*7*shake
    dy=math.cos(t*35+seed%17)*6*shake
    nw=max(W,int(W*zoom));nh=max(H,int(H*zoom))
    scaled=im.resize((nw,nh),Image.Resampling.BICUBIC)
    left=max(0,min(nw-W,int((nw-W)/2+dx)))
    top=max(0,min(nh-H,int((nh-H)/2+dy)))
    return scaled.crop((left,top,left+W,top+H)).convert("RGBA")


def draw_optional_assets(im,ep):
    """Place manually vetted, license-checked props/effects without replacing Orbit."""
    seed=int(ep.get("scene_seed",0) or 0)
    for category,tag,x,y,target_w in (
        ("prop",ep.get("location","all"),560,760,112),
        ("effect",ep.get("action","all"),90,500,92)
    ):
        asset=choose_asset(category,tag,seed+len(category))
        if not asset:
            continue
        key=str(asset)
        try:
            if key not in _OPTIONAL_IMAGE_CACHE:
                with Image.open(asset) as source:
                    sprite=source.convert("RGBA")
                    scale=target_w/max(1,sprite.width)
                    height=max(1,int(sprite.height*scale))
                    sprite=sprite.resize((target_w,height),Image.Resampling.LANCZOS)
                    _OPTIONAL_IMAGE_CACHE[key]=sprite
            sprite=_OPTIONAL_IMAGE_CACHE[key]
            # Slight bob so foreground objects do not look pasted/stationary.
            bob=int(3*math.sin(seed%13+len(category)))
            pos=(max(0,min(W-sprite.width,x)),max(160,min(H-sprite.height,y+bob)))
            im.alpha_composite(sprite,pos)
        except Exception as exc:
            print(f"Optional {category} asset skipped: {exc}",flush=True)
    return im



def draw_frame(ep,t):
    loc=ep.get("location","park"); palette=int(ep.get("palette",0))
    im=draw_background(loc,palette,t,ep)
    im=apply_world_variation(im,ep,t)
    im=draw_optional_assets(im,ep)
    x,hy=draw_character(im,ep["action"],t,ep)
    d=ImageDraw.Draw(im,"RGBA")
    draw_props(d,ep,t,x,hy)
    act=ep["action"]
    if 4.5<t<8.0 and act in ("beachball","cart","slip","treadmill"):
        for k in range(5):
            yy=600+k*37
            d.line((60,yy,155,yy-15),fill=(255,255,255,125),width=4)
    if 12.7<t<15.2 and act in ("beachball","pizza","slip","arcade"):
        for a in range(0,360,45):
            r=112;xx=x+math.cos(math.radians(a))*r;yy=hy+math.sin(math.radians(a))*r
            d.text((xx,yy),"✦",font=font(32,True),fill=(255,225,75,255),anchor="mm")
    # Short action streaks at frame zero make the hook read even before narration.
    if t < .72:
        alpha=int(145*(1-t/.72))
        if ep.get("hook_style")=="reaction-first":
            for off in (-26,0,26):
                d.arc((x-104+off,hy-106,x+104+off,hy+106),205,330,fill=(255,225,95,alpha),width=4)
        else:
            for k in range(4):
                yy=500+k*35
                d.line((70,yy,160,yy-18),fill=(255,255,255,alpha),width=4)

    # Cinematic camera affects art/props, but not the subtitle UI.
    im=apply_camera(im,ep,t)
    d=ImageDraw.Draw(im,"RGBA")
    timeline=ep.get("caption_timeline") or []
    active=None
    for item in timeline:
        if item.get("start",0)<=t<=item.get("end",0):
            active=item;break
    if active is None:
        caps=ep.get("captions") or ep.get("voice_lines") or [ep.get("hook","ORBIT HAS A PLAN")]
        if timeline:
            active=timeline[0] if t<timeline[0].get("start",0) else timeline[-1]
            cap=str(active.get("text",caps[-1])).upper()
        else:
            idx=min(len(caps)-1,int(t/(DURATION/max(1,len(caps)))))
            cap=str(caps[idx]).upper()
    else:
        cap=str(active.get("text","")).upper()

    measure=ImageDraw.Draw(im)
    rows=[];f=font(22,True)
    # Reduce type size before truncating; every spoken word must remain visible.
    for size in (22,20,18,16,14,13):
        f=font(size,True);candidate_rows=[];row=""
        for word in cap.split():
            candidate=(row+" "+word).strip()
            if measure.textlength(candidate,font=f)>620 and row:
                candidate_rows.append(row);row=word
            else:
                row=candidate
        if row:candidate_rows.append(row)
        if len(candidate_rows)<=2:
            rows=candidate_rows
            break
    if not rows:
        # Extremely long captions are split into short readable two-line chunks
        # only as a final guard; script quality checks should normally prevent this.
        f=font(13,True);rows=[cap[:75],cap[75:150]]
    rr(d,(24,52,696,164),22,(4,16,33,225),(83,216,255,225),3)
    if len(rows)==1:
        d.text((360,108),rows[0],font=f,fill=(255,255,255,255),anchor="mm")
    else:
        d.text((360,91),rows[0],font=f,fill=(255,255,255,255),anchor="mm")
        d.text((360,128),rows[1],font=f,fill=(255,255,255,255),anchor="mm")
    # Small episode identity mark and active-beat progress underline.
    d.text((360,1218),"SLAPSTICK ORBIT  •  ORIGINAL CARTOON",font=font(17,True),fill=(235,247,255,235),anchor="mm")
    if active:
        span=max(.05,active.get("end",t+1)-active.get("start",t))
        progress=max(0,min(1,(t-active.get("start",t))/span))
        d.rounded_rectangle((44,151,44+632*progress,156),3,fill=(255,203,80,255))
    return im.convert("RGB")

def render(ep,out):
    cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-vcodec","rawvideo",
         "-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an",
         "-c:v","libx264","-preset","ultrafast","-threads","4","-crf","20","-pix_fmt","yuv420p",
         "-movflags","+faststart",str(out)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(TOTAL):
            frame=draw_frame(ep,i/FPS)
            proc.stdin.write(frame.tobytes())
            if i%48==0: print(f"Action animation: frame {i}/{TOTAL}",flush=True)
        proc.stdin.close();rc=proc.wait()
        if rc: raise RuntimeError(f"FFmpeg renderer exited with {rc}")
    except Exception:
        try: proc.stdin.close()
        except Exception: pass
        proc.kill();proc.wait();raise
    if not os.path.exists(out) or os.path.getsize(out)<12000:
        raise RuntimeError("Renderer created an empty or invalid MP4")
    return out
