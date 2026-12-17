"""Action-matched 2D cartoon renderer. Single recurring white Orbit mascot."""
import math, os, sys, subprocess, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W,H,FPS,DURATION,ACTION_DURATION=720,1280,24,20,18
TOTAL=FPS*DURATION
PALETTES=[
 ((18,65,105),(15,135,182),(60,210,245)),
 ((63,42,89),(180,81,130),(255,186,105)),
 ((30,78,67),(105,157,100),(221,212,126)),
 ((70,47,34),(177,107,47),(247,203,114)),
 ((35,48,91),(88,120,195),(180,207,255)),
 ((65,37,63),(172,72,123),(246,160,190)),
 ((24,76,89),(36,155,167),(126,229,212)),
 ((67,68,78),(142,157,174),(228,235,241)),
]
def ease(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
def font(sz,bold=False):
 paths=["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
 "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"]
 for p in paths:
  if os.path.exists(p): return ImageFont.truetype(p,sz)
 return ImageFont.load_default()
def rr(d,box,r,fill,outline=None,w=1): d.rounded_rectangle(box,r,fill=fill,outline=outline,width=w)
def line(d,pts,fill,width): d.line(pts,fill=fill,width=width,joint="curve")
def background(location,palette,t):
 top,floor,accent=PALETTES[palette%len(PALETTES)]
 im=Image.new("RGB",(W,H),top);pix=im.load()
 # vertical gradient in efficient single column resize
 strip=Image.new("RGB",(1,H));strip.putdata([tuple(int(top[i]*(1-y/H)+floor[i]*(y/H)) for i in range(3)) for y in range(H)])
 im=strip.resize((W,H)).convert("RGBA");d=ImageDraw.Draw(im,"RGBA")
 # subtle atmospheric glow
 glow=Image.new("RGBA",(W,H),(0,0,0,0));gd=ImageDraw.Draw(glow)
 gd.ellipse((90,70,640,610),fill=(*accent,50));glow=glow.filter(ImageFilter.GaussianBlur(75));im=Image.alpha_composite(im,glow);d=ImageDraw.Draw(im,"RGBA")
 d.rectangle((0,870,W,H),fill=(*floor,255))
 # perspective ground
 d.polygon([(0,860),(720,860),(720,1280),(0,1280)],fill=(*floor,255))
 for x in range(-300,1100,150): d.line((360,860,x,1280),fill=(*accent,35),width=2)
 # location-specific design - each is a distinct readable setting
 if location in ("park","beach","rooftop"):
  d.rectangle((0,260,W,850),fill=(66,135,164,65))
  for x in [80,610]:
   d.rectangle((x-12,590,x+12,880),fill=(86,53,34,255))
   d.ellipse((x-95,390,x+95,670),fill=(39,135,82,230))
   for q in range(6): d.ellipse((x-80+q*24,435+(q%2)*30,x-25+q*24,495+(q%2)*30),fill=(54,165,93,255))
  if location=="beach":
   d.rectangle((0,810,720,900),fill=(31,140,179,255))
   d.ellipse((500,160,650,310),fill=(255,215,103,255))
  if location=="rooftop":
   d.rectangle((0,820,720,875),fill=(47,54,71,255))
 elif location in ("delivery_room","office_lobby","building_lobby","office","workshop","arcade","car_wash"):
  d.rectangle((35,180,685,870),fill=(8,32,57,145),outline=(*accent,170),width=4)
  for x in [75,240,405,570]:
   d.rectangle((x,220,x+105,820),fill=(14,54,83,160),outline=(*accent,100),width=3)
  if location=="arcade":
   for x in [85,250,415,580]:
    rr(d,(x,420,x+90,810),14,(153,46,120,255),(*accent,255),4)
    d.ellipse((x+30,470,x+60,500),fill=(255,229,97,255))
  if location=="car_wash":
   d.rectangle((100,250,620,345),fill=(15,26,38,255))
   for x in range(140,620,70): d.line((x,350,x-70,790),fill=(*accent,160),width=15)
 elif location in ("city_street","supermarket","gym","living_room","kitchen"):
  if location=="city_street":
   for x,h in [(20,530),(145,430),(530,600),(620,480)]:
    d.rectangle((x,400,x+100,880),fill=(24,43,73,255),outline=(*accent,140),width=3)
    for y in range(450,820,75): d.rectangle((x+20,y,x+45,y+30),fill=(*accent,170))
  elif location=="supermarket":
   for y in [330,560,770]:
    d.rectangle((35,y,685,y+22),fill=(112,72,40,255))
    for x in range(70,660,90):
     d.rectangle((x,y-70,x+42,y),fill=(235,105+(x%80),70,255))
  elif location=="gym":
   d.rectangle((520,500,665,840),fill=(22,33,48,255),outline=(*accent,255),width=4)
  elif location=="living_room":
   rr(d,(65,610,655,860),35,(80,75,122,255),(*accent,255),4)
   d.rectangle((250,290,470,540),fill=(8,17,28,255),outline=(*accent,255),width=6)
  elif location=="kitchen":
   d.rectangle((30,600,690,870),fill=(95,68,55,255))
   for x in [70,300,530]: rr(d,(x,250,x+120,590),12,(30,90,110,255),(*accent,255),4)
 # decorative light dots
 for i in range(12):
  x=(i*71+int(t*12))%720;y=200+(i*137)%650
  d.ellipse((x,y,x+4,y+4),fill=(*accent,85))
 return im
def draw_orbit(im,t,act,phase):
 d=ImageDraw.Draw(im,"RGBA")
 # one white round-headed mascot, red sneakers, clear silhouette
 x=360; base=850
 run=0
 if act in ("slip","cart","treadmill","wind_spin","arcade"): run=math.sin(t*12)*24
 if act=="slip":
  tilt=.0 if t<7.2 else .45*ease(7.2,8.5,t)-.95*ease(8.5,9.5,t)+.35*ease(10.5,12,t)
  yoff=0 if t<7.2 else 210*ease(8.3,9.8,t)*(1-ease(11.8,13.2,t))
 elif act=="pizza":
  tilt=.0 if t<9 else .32*ease(9,11,t)
  yoff=0
 elif act=="wind_spin":
  tilt=math.sin(t*8)*.34*ease(4,6,t);yoff=0
 elif act=="treadmill":
  tilt=-.08;yoff=abs(math.sin(t*14))*22
 elif act=="balloon":
  tilt=-.12*ease(5,11,t);yoff=-75*ease(6,11,t)
 elif act=="toaster":
  tilt=.18*ease(7,9,t);yoff=0
 elif act=="arcade":
  tilt=.22*ease(8,10,t);yoff=40*ease(8,10,t)
 else:
  tilt=math.sin(t*4)*.06;yoff=abs(math.sin(t*8))*8
 # shadow
 d.ellipse((x-105,base+190-yoff,x+105,base+225-yoff),fill=(0,0,0,90))
 # body and limbs (positions animate in action phases)
 cx=x+run
 # legs swing
 stride=math.sin(t*11)*35 if act in ("slip","cart","treadmill","wind_spin") else math.sin(t*5)*8
 hip=(cx,base+30-yoff)
 line(d,[hip,(cx-24+stride,base+105-yoff)],(250,252,255,255),19)
 line(d,[hip,(cx+24-stride,base+105-yoff)],(250,252,255,255),19)
 # sneakers
 rr(d,(cx-75+stride,base+95-yoff,cx-8+stride,base+130-yoff),14,(235,42,54,255),(255,153,160,255),3)
 rr(d,(cx+8-stride,base+95-yoff,cx+75-stride,base+130-yoff),14,(235,42,54,255),(255,153,160,255),3)
 # arms react
 arm=42*math.sin(t*10) if act in ("slip","cart","wind_spin","arcade") else 0
 # Action-specific arm poses: catch pizza, hold selfie phone, brace against wind, etc.
 if act=="pizza" and 8<t<14:
  left_hand=(cx-85,base-245-yoff); right_hand=(cx+95,base-260-yoff)
 elif act=="vending" and 4<t<12:
  left_hand=(cx-100,base-110-yoff); right_hand=(cx+125,base-80-yoff)
 elif act=="remote":
  left_hand=(cx-105,base-95-yoff); right_hand=(cx+120,base-150-yoff)
 elif act=="balloon":
  left_hand=(cx-80,base-180-yoff); right_hand=(cx+95,base-235-yoff)
 elif act=="toaster" and t>7:
  left_hand=(cx-100,base-230-yoff); right_hand=(cx+105,base-210-yoff)
 else:
  left_hand=(cx-85-arm,base-15-yoff); right_hand=(cx+85+arm,base-15-yoff)
 line(d,[(cx-30,base-100-yoff),left_hand],(255,255,255,255),19)
 line(d,[(cx+30,base-100-yoff),right_hand],(255,255,255,255),19)
 d.ellipse((left_hand[0]-17,left_hand[1]-17,left_hand[0]+17,left_hand[1]+17),fill=(255,255,255,255))
 d.ellipse((right_hand[0]-17,right_hand[1]-17,right_hand[0]+17,right_hand[1]+17),fill=(255,255,255,255))
 # torso is slightly angled using shifted center line
 body_shift=int(tilt*35)
 rr(d,(cx-32+body_shift,base-220-yoff,cx+32+body_shift,base-85-yoff),26,(255,255,255,255),(218,231,244,255),3)
 # head
 hx=cx+int(tilt*55)
 hy=base-300-yoff
 d.ellipse((cx-76,hy-78,cx+76,hy+78),fill=(255,255,255,255),outline=(215,231,245,255),width=4)
 # expression
 surprised=act in ("pizza","vending","arcade") and 7<t<13
 for ex in [cx-25,cx+25]:
  d.ellipse((ex-9,hy-14,ex+9,hy+13),fill=(22,32,48,255))
 if surprised:
  d.ellipse((hx-13,hy+25,hx+13,hy+57),fill=(35,38,48,255))
 elif act=="slip" and t>8:
  d.arc((hx-22,hy+18,hx+22,hy+57),190,350,fill=(27,38,52,255),width=6)
 else:
  d.arc((hx-23,hy+15,hx+23,hy+49),5,175,fill=(27,38,52,255),width=6)
 return (cx,hy)
def draw_prop(d,ep,t,cx,hy):
 act=ep["action"]
 # props have positions and timing explicitly matched to their story
 if act=="pizza":
  dx=int(600-250*ease(2,5,t));dy=int(360+math.sin(t*4)*18)
  d.ellipse((dx-55,dy-15,dx+55,dy+15),fill=(12,22,35,255),outline=(80,220,255,255),width=4)
  for side in [-1,1]:
   d.line((dx+side*25,dy,dx+side*75,dy-20),fill=(12,22,35,255),width=8)
   d.ellipse((dx+side*60-12,dy-32,dx+side*60+12,dy-8),outline=(110,230,255,255),width=3)
  p=ease(7.5,11.5,t);px=dx+(cx-dx)*p;py=dy+130*p-240*math.sin(math.pi*p)
  if t>12: px=cx;py=hy-52
  rr(d,(px-60,py-32,px+60,py+30),10,(245,170,55,255),(255,235,180,255),4)
  d.ellipse((px-17,py-24,px+9,py+2),fill=(195,54,43,255));d.ellipse((px+15,py-2,px+35,py+18),fill=(195,54,43,255))
 elif act=="slip":
  # phone held high then banana peel revealed under leading sneaker
  rr(d,(cx+75,hy-5,cx+128,hy+86),9,(18,27,43,255),(110,210,255,255),3)
  d.rectangle((cx+82,hy+5,cx+121,hy+67),fill=(50,150,225,255))
  if t>5.8:
   d.arc((cx-65,base_y:=880,cx+65,base_y+45),0,180,fill=(255,218,32,255),width=10)
 elif act=="wind_spin":
  d.line((cx+70,hy-5,cx+90,hy+120),fill=(245,50,60,255),width=9)
  d.arc((cx-15,hy-170,cx+165,hy+15),180,350,fill=(230,45,55,255),width=12)
 elif act=="vending":
  rr(d,(545,480,680,850),18,(28,42,57,255),(90,218,255,255),5)
  for y in [550,640,730]:
   for xx in [580,625]: rr(d,(xx,y,xx+34,y+33),5,(246,140,50,255),(255,225,140,255),2)
  if t>8: d.ellipse((cx+110,900,cx+145,935),fill=(255,193,63,255))
 elif act=="treadmill":
  d.polygon([(160,970),(565,970),(620,1040),(110,1040)],fill=(22,30,42,255))
  d.line((150,990,570,990),fill=(90,220,255,255),width=6)
 elif act=="cart":
  x=550-330*ease(5,11,t)
  d.line((x-65,900,x+65,900),fill=(30,35,45,255),width=15)
  d.line((x-50,900,x-25,1000),fill=(30,35,45,255),width=6)
  d.line((x+50,900,x+25,1000),fill=(30,35,45,255),width=6)
  d.rectangle((x-60,850,x+60,910),fill=(120,180,210,180),outline=(235,245,255,255),width=4)
 elif act=="remote":
  rr(d,(545,800,620,960),16,(20,27,38,255),(130,210,255,255),3)
  for y in [830,870,910]: d.ellipse((570,y,590,y+20),fill=(245,60,70,255))
 elif act=="beachball":
  xx=520-280*ease(4,10,t); yy=600-180*math.sin(math.pi*ease(4,10,t))
  d.ellipse((xx-45,yy-45,xx+45,yy+45),fill=(255,218,52,255),outline=(255,255,255,255),width=5)
 elif act=="elevator":
  rr(d,(540,250,690,850),12,(18,35,55,255),(100,220,255,255),5)
  if int(t*2)%2==0: d.text((615,300),"▲",font=font(38,True),fill=(80,240,255,255),anchor="mm")
 elif act=="balloon":
  yy=300+int(260*ease(5,12,t))
  d.line((cx+40,hy-40,cx+90,yy+45),fill=(255,255,255,255),width=3)
  d.ellipse((cx+60,yy-20,cx+125,yy+55),fill=(245,65,105,255),outline=(255,255,255,255),width=3)
 elif act=="toaster":
  rr(d,(550,780,670,890),16,(38,45,58,255),(210,220,230,255),4)
  for i in range(2):
   y=760-int(260*ease(7+i,9+i,t))
   rr(d,(575+i*40,y,602+i*40,y+45),6,(226,160,69,255),(255,222,145,255),2)
 elif act=="chair":
  rr(d,(535-220*ease(6,11,t),850,675-220*ease(6,11,t),930),18,(180,65,60,255),(255,210,190,255),4)
  d.line((605-220*ease(6,11,t),850,605-220*ease(6,11,t),720),fill=(180,65,60,255),width=24)
 elif act=="magnet":
  d.arc((530,700,670,840),180,360,fill=(255,75,75,255),width=24)
  for k in range(4):
   xx=555+k*28;yy=740+int(25*math.sin(t*3+k))
   d.rectangle((xx,yy,xx+15,yy+75),fill=(180,195,210,255))
 elif act=="arcade":
  rr(d,(540,430,680,880),14,(80,30,90,255),(255,155,235,255),5)
  d.ellipse((580,500,640,560),fill=(255,210,65,255))
  d.line((610,570,610,790),fill=(180,190,210,255),width=12)
 elif act=="carwash":
  for k in range(8):
   xx=80+k*82
   yy=300+int(45*math.sin(t*5+k))
   d.line((xx,yy,xx-25,yy+360),fill=(90,210,240,180),width=14)
 return
def draw_frame(ep,t):
 loc=ep["location"];palette=ep["palette"]
 action_t=min(ACTION_DURATION, t*ACTION_DURATION/DURATION)
 im=background(loc,palette,action_t)
 cx,hy=draw_orbit(im,action_t,ep["action"],ep["palette"])
 d=ImageDraw.Draw(im,"RGBA")
 draw_prop(d,ep,action_t,cx,hy)
 # scene-specific action effects
 if ep["action"] in ("slip","cart","treadmill","wind_spin") and 6<action_t<12:
  for j in range(5):
   xx=150+j*95; yy=620+(j%2)*45
   d.line((xx,yy,xx+38,yy-12),fill=(255,255,255,145),width=4)
 if ep["action"]=="pizza" and 11<t<14:
  for a in range(0,360,45):
   r=90;xx=cx+math.cos(math.radians(a))*r;yy=hy+math.sin(math.radians(a))*r
   d.text((xx,yy),"✦",font=font(34,True),fill=(255,225,75,255),anchor="mm")
 # changing caption by actual story beats
 caps=ep["captions"]
 idx=min(len(caps)-1,int(t/(DURATION/len(caps))))
 caption=caps[idx].upper()
 rr(d,(28,65,692,166),24,(4,16,33,220),(75,216,255,220),3)
 # split caption to max two lines
 if len(caption)>42:
  mid=caption.rfind(" ",0,42); lines=[caption[:mid],caption[mid+1:]]
 else: lines=[caption]
 for i,line_text in enumerate(lines):
  d.text((360,100+i*34),line_text,font=font(23,True),fill=(255,255,255,255),anchor="mm")
 d.text((360,1218),"SLAPSTICK ORBIT",font=font(22,True),fill=(230,247,255,235),anchor="mm")
 return im
def render(ep,out):
 cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-vcodec","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","22","-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
 p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 try:
  for i in range(TOTAL):
   frame=draw_frame(ep,i/FPS)
   # The background is RGBA; FFmpeg input is explicitly RGB24.
   p.stdin.write(frame.convert("RGB").tobytes())
   if i%48==0: print(f"2D render {i}/{TOTAL} frames",flush=True)
  p.stdin.close()
  rc=p.wait()
  if rc: raise RuntimeError(f"FFmpeg exited with code {rc}")
 except Exception:
  try:p.stdin.close()
  except Exception:pass
  p.kill();p.wait();raise
 if not out.exists() or out.stat().st_size<10000: raise RuntimeError("Video render produced an empty/invalid MP4")
 return out
