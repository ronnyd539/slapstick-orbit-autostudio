"""Slapstick Orbit 2D scene engine — action-led animation edition.
Keeps the same white Orbit stickman and red sneakers while adding clear acting,
prop trajectories, location-specific backgrounds, camera motion and captions.
"""
import math, os, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS, DURATION = 720, 1280, 24, 20
TOTAL = FPS * DURATION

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

def draw_background(location, palette, t):
    top, floor, accent = PALETTES[palette % len(PALETTES)]
    im = gradient(top, floor)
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
    run = ease(3.0,5.2,t)*(1-ease(7.0,8.0,t))
    impact = ease(12.6,13.2,t)*(1-ease(14.0,14.8,t))
    fall = ease(8.0,9.0,t)*(1-ease(11.4,12.4,t)) if action in ("slip","cart","pizza","beachball") else 0
    surprise = ease(7.0,8.2,t)*(1-ease(10.7,11.7,t))
    stride = math.sin(t*12.5)*39*run
    # Character anatomy with articulated limb endpoints
    # hips and body
    d.ellipse((126,286,204,350),fill=(249,251,255,255),outline=(206,224,240,255),width=3)
    rr(d,(118,172,212,325),36,(250,252,255,255),(210,228,242,255),4)
    # arms swing / specific gestures
    if action in ("pizza","beachball") and 10<t<16:
        left_elbow=(88,220); left_hand=(52,140)
        right_elbow=(250,205); right_hand=(284,125)
    elif action=="slip" and 7<t<12:
        left_elbow=(70,185); left_hand=(32,105)
        right_elbow=(260,175); right_hand=(296,82)
    elif action in ("wind_spin","balloon") and 4<t<13:
        left_elbow=(95,170); left_hand=(36,115)
        right_elbow=(235,170); right_hand=(294,90)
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
    if surprise or impact:
        d.ellipse((hx-13,hy+22,hx+13,hy+57),fill=(24,35,51,255))
        d.arc((hx-52,hy-49,hx-12,hy-23),190,345,fill=(30,40,55,255),width=6)
        d.arc((hx+12,hy-49,hx+52,hy-23),195,350,fill=(30,40,55,255),width=6)
    elif action=="slip" and t>7:
        d.arc((hx-24,hy+16,hx+24,hy+55),190,350,fill=(25,37,52,255),width=6)
    else:
        d.arc((hx-24,hy+15,hx+24,hy+50),5,175,fill=(25,37,52,255),width=6)
    return sprite

def character_position(action,t):
    # Screen center X and baseline for the sprite (top y derived below)
    x=360
    y=860
    tilt=0.0
    if action in ("slip","cart","treadmill","wind_spin","arcade"):
        x += 65*math.sin(t*2.6)*ease(3,5,t)
    if action=="beachball":
        x += 75*ease(3.8,5.8,t) - 150*ease(8.0,9.8,t) + 70*ease(14.3,16.0,t)
        if 5<t<7.2: y-=60*math.sin(math.pi*ease(5,7.2,t))
        if 13<t<14.8: y-=70*math.sin(math.pi*ease(13,14.8,t))
        tilt=-.32*ease(5.0,6.0,t)*(1-ease(7.0,8.0,t)) + .42*ease(13,14,t)*(1-ease(14.5,15.5,t))
    elif action=="pizza":
        x+=30*math.sin(t*2)
        if 10<t<14: y-=80*math.sin(math.pi*ease(10,14,t))
        tilt=.3*ease(10,11,t)*(1-ease(14,15,t))
    elif action=="slip":
        y+=135*ease(8,9.5,t)*(1-ease(11.8,13,t))
        tilt=1.0*ease(7.5,9,t)*(1-ease(11,12.5,t))
        x+=95*ease(8,9,t)*(1-ease(11,12.5,t))
    elif action=="wind_spin":
        tilt=math.sin(t*8)*.7*ease(4,6,t)*(1-ease(12,14,t))
    elif action=="cart":
        x-=145*ease(6,8,t)*(1-ease(11,13,t))
        y-=25*abs(math.sin(t*10))*ease(6,8,t)*(1-ease(11,13,t))
        tilt=-.35*ease(6,8,t)*(1-ease(11,12,t))
    elif action=="treadmill":
        y-=20*abs(math.sin(t*12))
        tilt=-.12
    elif action=="balloon":
        y-=90*ease(6,11,t)
        tilt=-.2
    elif action=="chair":
        x+=60*math.sin(t*3)*ease(5,6,t)
    elif action=="arcade":
        y-=55*ease(9,10,t)*(1-ease(12,13,t))
        tilt=.25*ease(8,9,t)*(1-ease(12,13,t))
    elif action=="toaster":
        y-=70*ease(9,10,t)*(1-ease(12,13,t))
    elif action=="beachball": pass
    # gentle idle breathing and foot bob; no frozen still pose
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

def draw_frame(ep,t):
    loc=ep.get("location","park"); palette=int(ep.get("palette",0))
    # slight camera drift; each location is visually recognizable
    im=draw_background(loc,palette,t)
    if loc=="beach":
        # add sand foreground and sea horizon
        pass
    x,hy=draw_character(im,ep["action"],t)
    d=ImageDraw.Draw(im,"RGBA")
    draw_props(d,ep,t,x,hy)
    act=ep["action"]
    # action accents: speed lines, impact stars, dust puffs
    if 4.5<t<8.0 and act in ("beachball","cart","slip","treadmill"):
        for k in range(5):
            yy=600+k*37
            d.line((60,yy,155,yy-15),fill=(255,255,255,125),width=4)
    if (13<t<15.2 and act in ("beachball","pizza","slip","arcade")):
        for a in range(0,360,45):
            r=112;xx=x+math.cos(math.radians(a))*r;yy=hy+math.sin(math.radians(a))*r
            d.text((xx,yy),"✦",font=font(32,True),fill=(255,225,75,255),anchor="mm")
    # captions: 8 authored beats, safely wrapped to maximum two lines
    caps=ep.get("captions") or [ep.get("hook","ORBIT HAS A PLAN"),ep.get("payoff","THEN PHYSICS HAPPENS")]
    idx=min(len(caps)-1,int(t/(DURATION/len(caps))))
    cap=str(caps[idx]).upper()
    # Wrap by measured pixel width
    f=font(22,True); words=cap.split(); rows=[]; row=""
    test=ImageDraw.Draw(im)
    for word in words:
        candidate=(row+" "+word).strip()
        if test.textlength(candidate,font=f)>620 and row:
            rows.append(row);row=word
        else:row=candidate
    if row:rows.append(row)
    rows=rows[:2]
    rr(d,(24,52,696,164),22,(4,16,33,225),(83,216,255,225),3)
    if len(rows)==1:
        d.text((360,108),rows[0],font=f,fill=(255,255,255,255),anchor="mm")
    else:
        d.text((360,91),rows[0],font=f,fill=(255,255,255,255),anchor="mm")
        d.text((360,128),rows[1],font=f,fill=(255,255,255,255),anchor="mm")
    d.text((360,1218),"SLAPSTICK ORBIT",font=font(21,True),fill=(235,247,255,235),anchor="mm")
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
