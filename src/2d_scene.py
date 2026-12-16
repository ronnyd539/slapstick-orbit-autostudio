import math, subprocess, sys, os, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W,H,FPS,DUR=720,1280,24,18
TOTAL=FPS*DUR

def ease(a,b,x):
    t=max(0,min(1,(x-a)/(b-a)))
    return t*t*(3-2*t)
def font(sz,bold=False):
    paths=["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
           "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"]
    for p in paths:
        if os.path.exists(p): return ImageFont.truetype(p,sz)
    return ImageFont.load_default()
def gradient():
    strip=Image.new("RGB",(1,H))
    strip.putdata([(int(14+18*y/H),int(52+52*y/H),int(94+65*y/H)) for y in range(H)])
    return strip.resize((W,H))
def draw_scene(t):
    im=gradient().convert("RGBA"); d=ImageDraw.Draw(im,"RGBA")
    # futuristic delivery room, floor and neon wall panels
    d.rectangle((0,0,W,890),fill=(13,48,86,255))
    d.rectangle((0,880,W,H),fill=(20,111,169,255))
    d.polygon([(0,890),(720,890),(720,1030),(0,1160)],fill=(26,126,184,255))
    # ambient neon panels
    d.rounded_rectangle((35,180,105,760),22,fill=(13,92,142,255),outline=(56,205,255,180),width=4)
    d.rounded_rectangle((610,230,688,750),20,fill=(17,72,123,255),outline=(45,194,255,180),width=4)
    for y in range(260,720,95):
        d.rounded_rectangle((55,y,86,y+12),6,fill=(52,224,255,190))
        d.rounded_rectangle((632,y,666,y+12),6,fill=(52,224,255,170))
    # overhead glow
    glow=Image.new("RGBA",(W,H),(0,0,0,0)); gd=ImageDraw.Draw(glow)
    gd.ellipse((130,40,590,330),fill=(35,193,255,65))
    glow=glow.filter(ImageFilter.GaussianBlur(75)); im=Image.alpha_composite(im,glow); d=ImageDraw.Draw(im,"RGBA")
    # floor shine and perspective lines
    d.ellipse((130,1010,590,1135),fill=(80,207,255,35))
    for x in range(-300,1100,150): d.line((360,880,x,1280),fill=(108,216,255,35),width=2)
    # character action
    run=ease(6.2,8.0,t)*(1-ease(12.6,14.0,t))
    stumble=ease(13.4,14.4,t)*(1-ease(15.2,16.0,t))
    x=360+math.sin(t*2.1)*9
    if t>6 and t<13: x=360+math.sin((t-6)*4)*55
    if t>=13: x=360+ease(13,14.5,t)*20
    bounce=abs(math.sin(t*9))*18*run
    if t>14: bounce=0
    tilt=math.sin(t*8)*.10*run + .45*stumble
    # character shadow
    d.ellipse((x-95,1090,x+95,1135),fill=(0,12,28,95))
    # draw mascot on separate layer to rotate
    char=Image.new("RGBA",(330,520),(0,0,0,0)); c=ImageDraw.Draw(char,"RGBA")
    # torso and neck
    c.rounded_rectangle((139,205,191,365),24,fill=(250,252,255,255),outline=(210,230,245,255),width=3)
    c.ellipse((151,185,179,222),fill=(250,252,255,255))
    # arms, swinging
    swing=math.sin(t*9)*35*run
    c.line((145,235,100+swing,330),fill=(250,252,255,255),width=24)
    c.line((185,235,230-swing,318),fill=(250,252,255,255),width=24)
    c.ellipse((86+swing,315,117+swing,347),fill=(255,255,255,255))
    c.ellipse((216-swing,303,247-swing,335),fill=(255,255,255,255))
    # legs
    leg=math.sin(t*9)*35*run
    c.line((151,355,130+leg,445),fill=(250,252,255,255),width=25)
    c.line((179,355,202-leg,445),fill=(250,252,255,255),width=25)
    # iconic red sneakers
    c.rounded_rectangle((88+leg,432,158+leg,466),15,fill=(239,43,55,255),outline=(255,130,135,255),width=3)
    c.rounded_rectangle((173-leg,432,243-leg,466),15,fill=(239,43,55,255),outline=(255,130,135,255),width=3)
    c.line((104+leg,450,144+leg,450),fill=(255,255,255,230),width=4)
    c.line((188-leg,450,228-leg,450),fill=(255,255,255,230),width=4)
    # oversized white head
    c.ellipse((91,34,239,190),fill=(255,255,255,255),outline=(210,229,243,255),width=4)
    # face expressions
    eye_y=103
    c.ellipse((128,eye_y,145,eye_y+24),fill=(21,32,49,255))
    c.ellipse((185,eye_y,202,eye_y+24),fill=(21,32,49,255))
    if t<6.5:
        c.arc((148,125,183,157),5,175,fill=(35,45,60,255),width=5)
    elif t<13.5:
        c.ellipse((151,135,182,169),fill=(35,45,60,255))
    elif t<16:
        c.arc((145,130,190,174),190,350,fill=(35,45,60,255),width=6)
    else:
        c.arc((145,125,190,163),5,175,fill=(35,45,60,255),width=5)
    # eyebrow surprise
    if 6.5<t<14:
        c.arc((118,72,151,97),190,340,fill=(28,39,55,255),width=5)
        c.arc((180,72,213,97),200,350,fill=(28,39,55,255),width=5)
    # rotate character gently around center
    char=char.rotate(math.degrees(tilt),resample=Image.Resampling.BICUBIC,expand=False)
    im.alpha_composite(char,(int(x-165),int(625-bounce)))
    d=ImageDraw.Draw(im,"RGBA")
    # delivery drone flies in from right and hovers above
    drone_x=850-((t-2.2)/1.8)*520 if t<4 else 330+math.sin(t*2)*12
    drone_alpha=int(255*ease(2.2,2.8,t))
    if t<2.2: drone_alpha=0
    if t>14.5: drone_alpha=int(255*(1-ease(14.5,15.5,t)))
    dx=int(drone_x); dy=int(410+math.sin(t*5)*13)
    if drone_alpha:
        dx=int(drone_x); dy=int(410+math.sin(t*5)*13)
        d.ellipse((dx-55,dy-15,dx+55,dy+15),fill=(5,17,32,drone_alpha),outline=(100,222,255,drone_alpha),width=3)
        d.rectangle((dx-16,dy+8,dx+16,dy+28),fill=(25,42,60,drone_alpha))
        for side in [-1,1]:
            d.line((dx+side*24,dy,dx+side*75,dy-22),fill=(15,25,39,drone_alpha),width=7)
            x1,x2=sorted((dx+side*65,dx+side*88))
            d.ellipse((x1,dy-32,x2,dy-12),outline=(110,225,255,drone_alpha),width=3)
        d.ellipse((dx-8,dy-5,dx+8,dy+8),fill=(255,70,70,drone_alpha))
    # pizza box on drone, then flies toward Orbit and lands on head
    pizza_t=ease(8.0,11.2,t)
    if t<8: px,py=dx if drone_alpha else 600,dy+48
    else:
        px=600+(x-600)*pizza_t
        py=490+250*pizza_t-330*math.sin(math.pi*pizza_t)
    if t>=15: px=x;py=650
    if t>8:
        d.ellipse((px-57,py-12,px+57,py+17),fill=(0,0,0,55))
        d.rounded_rectangle((px-58,py-40,px+58,py+24),10,fill=(255,184,55,255),outline=(255,232,166,255),width=4)
        d.line((px-45,py-18,px+45,py-18),fill=(255,244,214,255),width=4)
        d.ellipse((px-15,py-31,px+15,py-1),fill=(205,61,42,255))
        d.ellipse((px+17,py-7,px+36,py+11),fill=(205,61,42,255))
    # comic impact stars
    if 14.5<t<16.5:
        for ang in range(0,360,45):
            a=math.radians(ang); sx=x+math.cos(a)*100; sy=700+math.sin(a)*95
            d.text((sx,sy),"✦",font=font(42,True),fill=(255,226,76,255),anchor="mm")
    # caption cards
    captions=[
      (0,2.6,"PIZZA DELIVERY: ACTIVATED"),
      (2.6,6.2,"ORBIT TRUSTED THE DRONE…"),
      (6.2,10.0,"WHY IS IT FLYING LIKE THAT?!"),
      (10.0,14.4,"THE PIZZA IS COMING BACK!"),
      (14.4,18.0,"DELIVERY COMPLETE. FACE FIRST. 😂")
    ]
    cap=next((txt for a,b,txt in captions if a<=t<b),"")
    d.rounded_rectangle((38,82,682,157),22,fill=(3,17,36,190),outline=(80,212,255,180),width=2)
    d.text((360,120),cap,font=font(26,True),fill=(255,255,255,255),anchor="mm")
    # channel bug
    d.text((360,1215),"SLAPSTICK ORBIT",font=font(22,True),fill=(210,240,255,225),anchor="mm")
    return im.convert("RGB")

def main():
    out=sys.argv[1] if len(sys.argv)>1 else "work/short.mp4"
    cmd=["ffmpeg","-y","-f","rawvideo","-vcodec","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","ultrafast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",out]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for i in range(TOTAL):
        frame=draw_scene(i/FPS)
        proc.stdin.write(frame.tobytes())
        if i%48==0: print(f"2D render frame {i}/{TOTAL}",flush=True)
    proc.stdin.close()
    code=proc.wait()
    if code: raise RuntimeError(f"FFmpeg render failed: {code}")
    print("2D video ready:",out)
if __name__=="__main__":main()
