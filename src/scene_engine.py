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
_OPTIONAL_IMAGE_CACHE = {}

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

def draw_background(location, palette, t, ep=None):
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

def _draw_character_sprite(action,t):
    sprite=Image.new("RGBA",(330,520),(0,0,0,0))
    d=ImageDraw.Draw(sprite,"RGBA")
    # Act timing phases
    run_windows={
        "beachball":(4.0,7.4),"pizza":(8.0,11.8),"slip":(6.0,9.6),
        "cart":(4.8,10.5),"treadmill":(2.0,18.0),"arcade":(7.5,10.8),
        "skateboard":(4.0,11.5),"vacuum":(7.0,12.5),"laser":(5.2,11.8),
        "snowball":(6.0,14.0)
    }
    a,b=run_windows.get(action,(3.0,5.8))
    run=ease(a,a+.9,t)*(1-ease(b-.8,b,t))
    impact = ease(12.6,13.2,t)*(1-ease(14.0,14.8,t))
    fall = ease(8.0,9.0,t)*(1-ease(11.4,12.4,t)) if action in ("slip","cart","pizza","beachball","chair","arcade","skateboard","snowball","laser","coffee") else 0
    surprise = ease(7.0,8.2,t)*(1-ease(10.7,11.7,t))
    stride = math.sin(t*12.5)*39*run
    # Character anatomy with articulated limb endpoints
    # hips and body
    d.ellipse((126,286,204,350),fill=(249,251,255,255),outline=(206,224,240,255),width=3)
    rr(d,(118,172,212,325),36,(250,252,255,255),(210,228,242,255),4)
    # arms swing / specific gestures
    if action in ("pizza","beachball") and 9<t<16:
        left_elbow=(88,185); left_hand=(52,112)
        right_elbow=(250,180); right_hand=(284,105)
    elif action=="slip" and 7<t<12:
        left_elbow=(70,160); left_hand=(32,85)
        right_elbow=(260,155); right_hand=(296,62)
    elif action in ("wind_spin","balloon") and 4<t<14:
        left_elbow=(95,150); left_hand=(36,100)
        right_elbow=(235,150); right_hand=(294,72)
    elif action=="vending" and 3<t<13:
        left_elbow=(92,225); left_hand=(55,277)
        right_elbow=(248,205); right_hand=(286,230)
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
    if surprise or impact or (action in ("vending","remote","elevator") and 8<t<12):
        d.ellipse((hx-13,hy+22,hx+13,hy+57),fill=(24,35,51,255))
        d.arc((hx-52,hy-49,hx-12,hy-23),190,345,fill=(30,40,55,255),width=6)
        d.arc((hx+12,hy-49,hx+52,hy-23),195,350,fill=(30,40,55,255),width=6)
    elif action=="slip" and t>7:
        d.arc((hx-24,hy+16,hx+24,hy+55),190,350,fill=(25,37,52,255),width=6)
    else:
        d.arc((hx-24,hy+15,hx+24,hy+50),5,175,fill=(25,37,52,255),width=6)
    return sprite

def character_position(action,t):
    x=360;y=860;tilt=0.0
    if action=="beachball":
        x+=75*ease(3.8,5.8,t)-150*ease(8.0,9.8,t)+70*ease(14.3,16.0,t)
        if 5<t<7.2:y-=60*math.sin(math.pi*ease(5,7.2,t))
        if 13<t<14.8:y-=70*math.sin(math.pi*ease(13,14.8,t))
        tilt=-.32*ease(5,6,t)*(1-ease(7,8,t))+.42*ease(13,14,t)*(1-ease(14.5,15.5,t))
    elif action=="pizza":
        x+=25*math.sin(t*2)+90*ease(8.6,10.3,t)*(1-ease(12.5,14,t))
        y-=90*math.sin(math.pi*ease(10.2,14,t)) if 10.2<t<14 else 0
        tilt=.42*ease(10.5,11.4,t)*(1-ease(14,15,t))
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
        x+=18*math.sin(t*2.3)
        y-=18*math.sin(math.pi*ease(8,9,t)) if 8<t<9 else 0
        tilt=-.12*ease(5,6,t)*(1-ease(10,11,t))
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
    y-=4*math.sin(t*3.2)
    return x,y,tilt

def draw_character(im,action,t):
    x,base,tilt=character_position(action,t)
    sprite=_draw_character_sprite(action,t)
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
        dx=650-230*ease(2,5,t);dy=405+18*math.sin(t*4)
        d.ellipse((dx-54,dy-14,dx+54,dy+14),fill=(15,28,44,255),outline=(105,226,255,255),width=4)
        for side in [-1,1]:
            d.line((dx+side*25,dy,dx+side*75,dy-20),fill=(15,28,44,255),width=8)
            d.ellipse((dx+side*68-13,dy-34,dx+side*68+13,dy-10),outline=(105,226,255,255),width=3)
        q=ease(7.8,12.8,t);px=dx+(cx-dx)*q;py=dy+140*q-260*math.sin(math.pi*q)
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
        rr(d,(545,430,680,880),18,(25,40,56,255),(104,218,255,255),5)
        for yy in [515,630,745]:
            for xx in [570,625]:
                rr(d,(xx,yy,xx+37,yy+42),6,(241,148,54,255),(255,224,145,255),2)
        if t>9: d.ellipse((cx+115,895,cx+155,935),fill=(255,195,65,255))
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

def apply_world_variation(im, ep, t):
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
        "cafe":["menu_board","coffee_sign","cup_stack","pastry_case","plant","table"]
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
        elif prop in ("display_case","pastry_case"):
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
    outdoor=loc in ("beach","park","city_street","rooftop","skatepark","snowpark")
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
    pan=math.sin(t*.35+(seed%31))*(8 if mode in ("drift_left","drift_right") else 3)
    shake=ease(12.4,12.8,t)*(1-ease(13.5,14.2,t))
    dx=pan + math.sin(t*39+seed%13)*7*shake
    dy=math.cos(t*35+seed%17)*6*shake
    nw=max(W,int(W*zoom));nh=max(H,int(H*zoom))
    scaled=im.resize((nw,nh),Image.Resampling.LANCZOS)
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
    x,hy=draw_character(im,ep["action"],t)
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
         "-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",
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
