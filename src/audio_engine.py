"""Original procedural cartoon audio: action SFX, ambience and per-episode music."""
import math, wave, struct, random
from pathlib import Path
from asset_manager import choose as choose_asset, USED

RATE=22050

def _write_mono(path,samples):
    # Soft limiter prevents clipping when several effects overlap.
    out=[]
    for x in samples:
        y=math.tanh(float(x)*1.15)/math.tanh(1.15)
        out.append(max(-32768,min(32767,int(y*32767))))
    with wave.open(str(path),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE)
        w.writeframes(struct.pack("<"+"h"*len(out),*out))

def _tone(samples,start,length,freq,kind="tone",amp=.18,seed=0):
    a=max(0,int(start*RATE));b=min(len(samples),int((start+length)*RATE))
    if b<=a:return
    rng=random.Random(f"{seed}|{start}|{freq}")
    phase0=rng.random()*math.tau
    for i in range(a,b):
        t=(i-a)/RATE
        q=max(0,min(1,t/max(.001,length)))
        env=min(1,q*18)*max(0,1-q)**1.2
        if kind=="sweep":
            f=freq*(.55+2.0*q)
            v=math.sin(math.tau*f*t+phase0)
        elif kind=="boing":
            f=freq*(1+.55*math.sin(t*24)*math.exp(-t*4))
            v=math.sin(math.tau*f*t+phase0)+.25*math.sin(math.tau*f*2.01*t)
        elif kind=="thump":
            f=freq*(1-0.72*q)
            v=math.sin(math.tau*f*t)*math.exp(-t*8)
        elif kind=="rattle":
            v=(rng.random()*2-1)*.45+math.sin(math.tau*freq*t)*.55
        elif kind=="sparkle":
            f=freq*(1+4*q)
            v=math.sin(math.tau*f*t)+.3*math.sin(math.tau*f*2.4*t)
        elif kind=="rotor":
            v=math.sin(math.tau*freq*t)+.28*math.sin(math.tau*(freq*2.03)*t)
        else:
            v=math.sin(math.tau*freq*t+phase0)
        samples[i]+=v*env*amp

def _mix_optional_asset(out_sfx,action,seed):
    path=choose_asset("sound",action,seed)
    if not path:return
    try:
        with wave.open(str(out_sfx),"rb") as dst, wave.open(str(path),"rb") as src:
            if (src.getnchannels(),src.getsampwidth(),src.getframerate())!=(1,2,RATE):return
            base=list(struct.unpack("<"+"h"*dst.getnframes(),dst.readframes(dst.getnframes())))
            add=struct.unpack("<"+"h"*src.getnframes(),src.readframes(src.getnframes()))
        rng=random.Random(str(seed)+"|external")
        start=int(rng.uniform(2.0,15.5)*RATE)
        for i,v in enumerate(add[:max(0,len(base)-start)]):
            fade=min(1,i/500,max(0,(len(add)-i)/1000))
            base[start+i]=max(-32768,min(32767,int(base[start+i]+v*.28*fade)))
        with wave.open(str(out_sfx),"wb") as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE)
            w.writeframes(struct.pack("<"+"h"*len(base),*base))
    except Exception as exc:
        USED.pop(str(path),None)
        print(f"Optional licensed sound not mixed: {exc}",flush=True)

def create_audio(out_sfx,out_bed,action,duration=20,seed="orbit",weather="clear"):
    rng=random.Random(str(seed))
    samples=[0.0]*int(duration*RATE)
    cue_map={
      "pizza":[(2.2,.35,440,"rotor",.15),(5.2,.55,700,"sweep",.22),(8.2,.55,1050,"sweep",.24),(11.4,.55,130,"thump",.42),(13.1,.35,760,"sparkle",.18),(16.2,.22,330,"tone",.1)],
      "slip":[(4.6,.25,850,"sweep",.16),(7.2,.5,140,"boing",.42),(8.5,.3,240,"thump",.3),(12.4,.2,900,"sparkle",.16)],
      "wind_spin":[(3.4,1.1,260,"sweep",.2),(6.7,.85,220,"boing",.28),(9.4,.75,310,"rotor",.18),(13.0,.25,180,"thump",.25)],
      "vending":[(3.2,.15,600,"tone",.14),(5.8,.2,210,"rattle",.22),(8.5,.3,150,"thump",.22),(12,.28,760,"sparkle",.15)],
      "treadmill":[(3.5,.25,240,"tone",.12),(5.5,1.1,720,"rotor",.19),(9,.45,800,"sweep",.18),(13,.3,180,"boing",.25)],
      "cart":[(4.5,.5,450,"sweep",.18),(7.4,.45,250,"rotor",.17),(10.5,.4,130,"thump",.3),(14.5,.2,850,"sparkle",.14)],
      "remote":[(3,.18,760,"tone",.16),(6.5,.3,120,"thump",.2),(9,.25,520,"tone",.16),(13,.18,860,"sparkle",.12)],
      "beachball":[(4.2,.35,620,"sweep",.18),(6.5,.25,180,"thump",.24),(9.5,.55,400,"sweep",.18),(12.7,.35,135,"boing",.4),(14.5,.2,950,"sparkle",.16)],
      "elevator":[(3,.12,500,"tone",.13),(6,.12,620,"tone",.13),(9,.12,720,"tone",.13),(13,.35,160,"boing",.23)],
      "balloon":[(4.4,.8,400,"sweep",.15),(7.2,.4,540,"rotor",.1),(11,.3,160,"thump",.23),(14,.3,800,"sparkle",.13)],
      "toaster":[(3.3,.3,230,"rotor",.12),(7.5,.4,880,"sweep",.2),(9.2,.25,1150,"sparkle",.16),(12,.4,150,"boing",.26)],
      "chair":[(4.5,.5,470,"sweep",.15),(7.5,.25,190,"thump",.25),(10,.4,240,"rotor",.12),(14,.2,700,"sparkle",.12)],
      "magnet":[(3.4,.45,720,"sweep",.14),(6.2,.5,250,"rotor",.14),(9,.3,180,"thump",.22),(12.4,.3,900,"sparkle",.15)],
      "arcade":[(3.2,.15,850,"tone",.14),(6.8,.35,500,"sweep",.16),(9.5,.45,190,"boing",.28),(13.4,.2,980,"sparkle",.15)],
      "carwash":[(3.8,.8,350,"sweep",.14),(7.2,.7,500,"rotor",.13),(10.2,.65,200,"rattle",.17),(13.4,.3,160,"boing",.24)],
      "skateboard":[(3.8,.6,190,"rotor",.18),(6.2,.5,600,"sweep",.2),(9.2,.25,130,"thump",.3),(12.8,.3,800,"sparkle",.14)],
      "vacuum":[(2.8,.9,110,"rotor",.16),(6.5,.2,720,"tone",.14),(9.2,.45,220,"sweep",.16),(13,.25,940,"sparkle",.12)],
      "laser":[(3.4,.18,820,"tone",.16),(6.5,.35,1400,"sweep",.18),(9.4,.2,1100,"tone",.16),(13,.4,170,"thump",.18)],
      "copier":[(3.2,.4,280,"rotor",.15),(5.6,.65,700,"rattle",.2),(9.4,.5,420,"rattle",.2),(13.1,.25,180,"thump",.2)],
      "snowball":[(4.4,.5,160,"rotor",.16),(7.4,.7,230,"sweep",.22),(11.6,.45,125,"thump",.34),(14,.25,850,"sparkle",.16)],
      "coffee":[(3.2,.25,360,"tone",.14),(6.2,.75,750,"sweep",.18),(9.3,.4,190,"rattle",.22),(12.8,.35,880,"sparkle",.16)],
      "door":[(.35,.18,920,"tone",.14),(2.0,.42,520,"sweep",.18),(5.1,.24,165,"thump",.24),(8.0,.22,760,"tone",.15),(13.8,.24,440,"sparkle",.12)],
      "laundry":[(.45,.16,520,"tone",.13),(4.0,.55,105,"rotor",.18),(7.2,.42,260,"rattle",.22),(9.4,.28,180,"thump",.28),(14.3,.24,880,"sparkle",.13)],
      "sprinkler":[(.55,.2,640,"tone",.12),(3.1,.65,420,"sweep",.18),(6.8,.65,310,"rotor",.15),(10.3,.25,160,"thump",.24),(15.0,.2,850,"sparkle",.12)],
      "checkout":[(.3,.15,1100,"tone",.14),(2.4,.18,1250,"tone",.12),(7.0,.3,420,"rattle",.18),(9.2,.22,980,"tone",.17),(14.2,.25,180,"thump",.2)],
      "kite":[(.45,.75,260,"sweep",.14),(4.5,.6,480,"rotor",.16),(7.3,.55,740,"sweep",.18),(11.8,.28,150,"thump",.24),(15.4,.2,850,"sparkle",.13)],
      "popcorn":[(.3,.18,760,"tone",.14),(4.6,.38,1200,"sparkle",.15),(6.8,.55,520,"rattle",.2),(9.7,.32,185,"thump",.23),(14.8,.3,960,"sparkle",.16)]
    }
    cues=cue_map.get(action,[(5,.3,500,"tone",.16),(11,.35,180,"boing",.22)])
    for i,(start,length,freq,kind,amp) in enumerate(cues):
        _tone(samples,max(0,start+rng.uniform(-.12,.12)),length*rng.uniform(.9,1.1),
              freq*rng.uniform(.96,1.04),kind,amp*rng.uniform(.92,1.06),seed)
    # Add gentle weather ambience without overwhelming the voice.
    if weather=="light_rain":
        for i in range(60):
            _tone(samples,rng.uniform(0,duration-1),rng.uniform(.03,.08),rng.uniform(1800,5000),"rattle",.018,seed)
    elif weather=="snow":
        for i in range(12):
            _tone(samples,rng.uniform(1,duration-1),.2,rng.uniform(900,1800),"sparkle",.012,seed)
    _write_mono(out_sfx,samples)

    # Seeded, original 4-bar light comedy motif: no sampled/copyrighted recording.
    music=[0.0]*int(duration*RATE)
    scales=[
        [392.0,440.0,523.25,587.33,659.25],
        [349.23,392.0,466.16,523.25,587.33],
        [440.0,493.88,587.33,659.25,783.99]
    ]
    scale=rng.choice(scales)
    beat=.34
    t=0.0
    bar=rng.choice([.68,.85,1.02])
    while t<duration:
        note=rng.choice(scale)
        length=rng.uniform(.14,.26)
        _tone(music,t,length,note,"tone",rng.uniform(.014,.026),seed)
        if rng.random()<.25:
            _tone(music,t+length*.45,length*.35,note*2,"sparkle",.008,seed)
        t+=bar*rng.choice([.5,.75,1.0])
    _write_mono(out_bed,music)
    _mix_optional_asset(out_sfx,action,seed)
