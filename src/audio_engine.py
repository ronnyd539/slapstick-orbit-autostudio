"""Generate original procedural comic SFX and a simple royalty-free synthesized bed."""
import math, wave, struct, random
from pathlib import Path

def make_wav(path, events, duration=15, rate=22050):
    n=int(duration*rate)
    samples=[0.0]*n
    for start,length,freq,kind,amp in events:
        a=max(0,int(start*rate));b=min(n,int((start+length)*rate))
        for i in range(a,b):
            t=(i-a)/rate
            env=min(1,t*18)*max(0,1-t/length)
            if kind=="sweep": f=freq*(0.65+1.6*t/length)
            elif kind=="boing": f=freq*(1+0.5*math.sin(t*22)*math.exp(-t*4))
            else: f=freq
            val=math.sin(2*math.pi*f*t)*env*amp
            samples[i]+=val
    with wave.open(str(path),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate)
        w.writeframes(b"".join(struct.pack("<h",int(max(-1,min(1,x))*32767)) for x in samples))

def create_audio(out_sfx,out_bed,action,duration=15):
    cue_map={
      "pizza":[(2.5,.35,600,"sweep",.25),(8.2,.4,800,"sweep",.25),(11.8,.55,180,"boing",.36),(12.5,.22,1050,"tone",.16)],
      "slip":[(6.0,.25,950,"sweep",.18),(7.5,.5,160,"boing",.36),(8.6,.2,900,"tone",.16)],
      "wind_spin":[(4.3,.8,500,"sweep",.18),(7.2,.7,260,"boing",.3)],
      "vending":[(4.8,.2,350,"tone",.2),(7.2,.3,140,"boing",.3),(10.2,.25,700,"tone",.2)],
      "treadmill":[(4,.35,300,"tone",.2),(7,.9,720,"sweep",.2),(11.5,.4,180,"boing",.28)],
      "cart":[(5,.6,600,"sweep",.17),(8,.5,220,"boing",.3),(11,.35,850,"tone",.16)],
      "remote":[(3,.2,720,"tone",.18),(7,.4,180,"tone",.22),(11,.2,720,"tone",.18)],
      "beachball":[(4,.35,500,"sweep",.2),(9,.35,200,"boing",.35),(11.5,.25,700,"tone",.15)],
      "elevator":[(3,.15,500,"tone",.15),(7,.15,650,"tone",.15),(11,.5,180,"boing",.25)],
      "balloon":[(5,.9,450,"sweep",.14),(10,.3,250,"boing",.25)],
      "toaster":[(6,.4,300,"sweep",.18),(8,.25,900,"tone",.22),(10,.3,170,"boing",.3)],
      "chair":[(5,.5,580,"sweep",.18),(8,.35,220,"boing",.25),(11,.2,650,"tone",.16)],
      "magnet":[(4,.5,800,"sweep",.15),(7,.5,300,"boing",.25),(10,.2,880,"tone",.15)],
      "arcade":[(5,.2,900,"tone",.18),(8,.5,220,"boing",.3),(11,.2,1000,"tone",.18)],
      "carwash":[(4,.9,420,"sweep",.15),(8,.6,250,"sweep",.2),(12,.35,180,"boing",.25)],
    }
    create=cue_map.get(action,[(5,.3,500,"tone",.18),(10,.4,200,"boing",.25)])
    make_wav(out_sfx,create,duration)
    # Original four-note playful synth pulse, no third-party recording.
    notes=[523.25,659.25,783.99,659.25]
    events=[]
    t=0; i=0
    while t<duration:
        events.append((t,.22,notes[i%4],"tone",.045))
        t+=.28;i+=1
    make_wav(out_bed,events,duration)
