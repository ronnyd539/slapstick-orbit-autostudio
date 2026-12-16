"""Generate original royalty-free synthesized music and timed cartoon SFX.
No third-party samples or copyrighted soundtrack recordings are used.
"""
import math, random, struct, sys, wave, json
from pathlib import Path
RATE=48000

def tone(freq,duration,amp,sweep=0,noise=0,seed=0,kind="sine"):
    n=max(1,int(duration*RATE));rng=random.Random(seed);phase=0.0;out=[]
    for i in range(n):
        t=i/RATE;q=i/max(1,n-1);phase+=2*math.pi*(freq+sweep*q)/RATE
        if kind=="triangle": v=(2/math.pi)*math.asin(math.sin(phase))
        elif kind=="square": v=1.0 if math.sin(phase)>=0 else -1.0
        else:v=math.sin(phase)
        env=min(1,t/.018)*min(1,max(0,(duration-t)/max(.02,duration*.30)))
        out.append((v*amp+(rng.random()*2-1)*noise)*env)
    return out

def build(ep,path):
    duration=18;total=RATE*duration;left=[0.0]*total;right=[0.0]*total;seed=int(ep.get("seed",1))
    # Light, playful original marimba-like notes and plucked chords.
    chords=[(261.63,329.63,392.00),(220.00,261.63,329.63),(246.94,293.66,369.99),(196.00,246.94,293.66)]
    for k in range(36):
        chord=chords[(k//3)%len(chords)]
        freq=chord[k%3]
        samples=tone(freq,.33,.045,freq*.008,0,seed+k,"triangle")
        start=int(k*.5*RATE)
        for i,v in enumerate(samples):
            j=start+i
            if j<total:left[j]+=v;right[j]+=v*.90
    # Soft bass pulse every two seconds.
    for k in range(9):
        samples=tone([130.81,110.0,123.47,98.0][k%4],1.55,.026,0,0,seed+100+k)
        start=k*2*RATE
        for i,v in enumerate(samples):
            j=start+i
            if j<total:left[j]+=v;right[j]+=v
    sfx={
      "whoosh":(190,.42,.18,620,.035,"noise"),"boing":(420,.42,.20,-310,.012,"sine"),
      "impact":(82,.34,.25,-45,.12,"noise"),"slip":(700,.44,.16,-560,.025,"noise"),
      "camera":(1450,.10,.14,200,0,"sine"),"tick":(1000,.07,.10,0,0,"sine"),
      "pop":(540,.18,.16,460,.01,"sine"),"drone":(175,.62,.075,40,.018,"sine"),
      "sparkle":(1250,.42,.11,800,0,"sine"),"wind":(290,.85,.11,-210,.08,"noise"),
      "zap":(530,.25,.15,1050,.015,"square"),"creak":(220,.45,.12,-95,.025,"triangle"),
      "roll":(160,.58,.09,120,.035,"noise"),"squeak":(900,.20,.15,-350,.01,"sine"),
    }
    for n,cue in enumerate(ep.get("sound_cues",[])):
        at,kind=float(cue[0]),str(cue[1]);f,d,a,sw,no,waveform=sfx.get(kind,sfx["pop"])
        samples=tone(f,d,a,sw,no,seed+n*19,waveform);start=max(0,int(at*RATE));pan=-.38 if n%2==0 else .38
        for i,v in enumerate(samples):
            j=start+i
            if j>=total:break
            left[j]+=v*(1-pan*.28);right[j]+=v*(1+pan*.28)
    out=bytearray()
    for i in range(total):
        t=i/RATE;fade=min(1,t/.45,(duration-t)/.8)
        l=max(-.88,min(.88,left[i]*fade));r=max(-.88,min(.88,right[i]*fade))
        out.extend(struct.pack("<hh",int(l*32767),int(r*32767)))
    with wave.open(str(path),"wb") as wf:
        wf.setnchannels(2);wf.setsampwidth(2);wf.setframerate(RATE);wf.writeframes(out)

if __name__=="__main__":
    if len(sys.argv)!=3:raise SystemExit("Usage: python src/audio_engine.py episode.json output.wav")
    build(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")),sys.argv[2])
