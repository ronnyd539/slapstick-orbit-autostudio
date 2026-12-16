import bpy, math, json, sys, os
from mathutils import Vector

def arg(flag, default=None):
    if flag in sys.argv:
        i=sys.argv.index(flag)
        if i+1<len(sys.argv): return sys.argv[i+1]
    return default

with open(arg("--episode"), encoding="utf-8") as f: ep=json.load(f)
out=arg("--out","/tmp/orbit.mp4")
bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
s=bpy.context.scene
s.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in {x.identifier for x in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items} else "BLENDER_EEVEE"
s.render.resolution_x=720; s.render.resolution_y=1280; s.render.resolution_percentage=100
s.render.fps=30; s.frame_start=1; s.frame_end=450
s.render.image_settings.file_format="FFMPEG"; s.render.ffmpeg.format="MPEG4"; s.render.ffmpeg.codec="H264"
s.render.ffmpeg.constant_rate_factor="HIGH"; s.render.ffmpeg.ffmpeg_preset="GOOD"; s.render.filepath=out
s.render.image_settings.color_mode="RGB"
s.world.color=(0.18,0.24,0.34)
s.view_settings.view_transform="Standard"; s.view_settings.look="Medium High Contrast"
if hasattr(s,"eevee") and hasattr(s.eevee,"taa_render_samples"): s.eevee.taa_render_samples=32

def mat(n,c,rough=.4,metal=0,em=0):
    m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF"); p.inputs["Base Color"].default_value=(*c,1)
    p.inputs["Roughness"].default_value=rough; p.inputs["Metallic"].default_value=metal
    if em:
        sock=p.inputs.get("Emission Color") or p.inputs.get("Emission")
        if sock: sock.default_value=(*c,1)
        if p.inputs.get("Emission Strength"): p.inputs["Emission Strength"].default_value=em
    return m

orange=mat("Orbit signature tangerine",(1.0,.31,.025),.27)
orange_dark=mat("Orange shading",(0.72,.12,.012),.34)
white=mat("Glove white",(0.96,.98,1),.25)
eye=mat("Deep brown eyes",(0.045,.018,.012),.16)
iris=mat("Warm iris",(0.24,.08,.018),.22)
black=mat("Mouth",(0.035,.009,.006),.25)
shoe=mat("Orbit orange sneakers",(1,.24,.012),.25)
sole=mat("Sneaker soles",(0.98,.94,.83),.4)
grass=mat("Lush grass",(.12,.34,.12),.85)
pathmat=mat("Warm park path",(.43,.31,.19),.9)
wood=mat("Bench wood",(.25,.085,.025),.6)
metal=mat("Bench metal",(.12,.16,.18),.4,.55)
leaf1=mat("Tree leaves",(.12,.39,.13),.8)
leaf2=mat("Pink blossom",(.75,.29,.43),.8)
sky=mat("Park backdrop",(.18,.42,.68),.9)
banana=mat("Banana yellow",(1,.72,.025),.45)
phone_mat=mat("Phone graphite",(.025,.035,.05),.2,.4)
screen=mat("Phone screen",(.06,.42,.75),.2,0,.2)

def smooth(o):
    if o.type=="MESH":
        for p in o.data.polygons:p.use_smooth=True
    return o
def uv(n,loc,scale,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,location=loc)
    o=bpy.context.object;o.name=n;o.scale=scale;o.data.materials.append(m);return smooth(o)
def cube(n,loc,scale,m,bev=.06):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
    if bev:
        b=o.modifiers.new("Soft rounded edges","BEVEL");b.width=bev;b.segments=4
        o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return o
def rod(n,a,b,r,m):
    a,b=Vector(a),Vector(b);d=b-a
    bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=r,depth=d.length,location=(a+b)/2)
    o=bpy.context.object;o.name=n;o.rotation_mode="QUATERNION";o.rotation_quaternion=d.to_track_quat("Z","Y");o.data.materials.append(m)
    be=o.modifiers.new("Rounded ends","BEVEL");be.width=r*.4;be.segments=3
    o.modifiers.new("Weighted normals","WEIGHTED_NORMAL");return smooth(o)
def key(o,f,loc=None,rot=None):
    if loc is not None:o.location=loc;o.keyframe_insert(data_path="location",frame=f)
    if rot is not None:o.rotation_euler=rot;o.keyframe_insert(data_path="rotation_euler",frame=f)
def look(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()

# Outdoor park, curved walking path, grass, flower beds and stylized trees.
cube("Grass lawn",(0,1,-.28),(18,20,.5),grass,.12)
cube("Curved park path",(0,-1,-.005),(4.2,14,.12),pathmat,.08)
cube("Blue sky background",(0,5,5),(24,.25,12),sky,.1)
# Distant soft trees
for x,z,m in [(-5,3,leaf1),(-3.8,3.5,leaf2),(4.8,3.1,leaf1),(5.8,3.8,leaf2),(-6,2.5,leaf2)]:
    rod("Tree trunk",(x,2,0),(x,2,z),.22,wood)
    uv("Rounded tree canopy",(x,2,z+.4),(1.15,1,1.35),m)
    for j in range(7):
        a=j*math.tau/7
        uv("Canopy puff",(x+math.cos(a)*.75,1.8,z+.4+math.sin(a)*.65),(.55,.55,.62),m)
# Bench behind character
for z in [0.72,1.02]:
    cube("Bench wooden slat",(0,1.0,z),(3.1,.22,.16),wood,.07)
cube("Bench backrest",(0,1.2,1.45),(3.1,.18,.95),wood,.08)
for x in [-1.1,1.1]:
    rod("Bench leg",(x,1,0.1),(x,1,.8),.07,metal)
    rod("Bench back support",(x,1.15,.7),(x,1.2,1.8),.06,metal)
# Flower clumps
for x in [-4,-3.4,3.6,4.1]:
    for j in range(5):
        y=-1.5+j*.5
        uv("Flower center",(x,y,.16),(.09,.09,.09),banana)
        for a in range(5):
            ang=a*math.tau/5
            uv("Flower petal",(x+math.cos(ang)*.14,y+math.sin(ang)*.14,.16),(.12,.08,.07),leaf2)

# Single recurring mascot: orange round head/body, white gloves, orange sneakers.
root=bpy.data.objects.new("ORBIT - only recurring character",None);s.collection.objects.link(root)
head=uv("Orbit round orange head",(0,0,2.68),(.61,.54,.61),orange)
body=uv("Orbit slim orange torso",(0,0,1.62),(.31,.23,.65),orange)
# face toward camera (-Y)
for x in [-.22,.22]:
    uv("Eye white",(x,-.495,2.76),(.145,.075,.19),white)
    uv("Brown iris",(x+.015,-.56,2.75),(.075,.035,.105),iris)
    uv("Pupil",(x+.02,-.586,2.75),(.043,.025,.072),eye)
    uv("Eye sparkle",(x-.005,-.608,2.80),(.022,.014,.026),white)
# eyebrows
for x,ang in [(-.22,-.12),(.22,.12)]:
    brow=rod("Expressive eyebrow",(x-.12,-.52,3.02),(x+.12,-.52,3.04),.035,orange_dark)
# mouth
uv("Open smile mouth",(0,-.53,2.48),(.18,.045,.11),black)
uv("Smile tongue",(0,-.574,2.43),(.09,.018,.035),mat("Tongue",(0.95,.12,.18),.4))
# limb pivots
def pivot(name,loc,length,r,material,glove=False):
    p=bpy.data.objects.new(name+"_pivot",None);s.collection.objects.link(p);p.location=loc
    seg=rod(name+" orange limb",(0,0,0),(0,0,-length),r,material)
    seg.parent=p;seg.location=(0,0,-length/2)
    if glove:
        hand=uv(name+" white glove",(0,0,-length-.08),(.19,.16,.18),white);hand.parent=p;hand.location=(0,-.02,-length-.08)
        for j in range(3):
            finger=uv(name+" glove finger",(-.12+j*.12,-.03,-length-.22),(.055,.06,.11),white);finger.parent=p
            finger.location=(-.12+j*.12,-.03,-length-.22)
    return p
armL=pivot("Left arm",(-.27,0,2.08),.72,.095,orange,True)
armR=pivot("Right arm",(.27,0,2.08),.72,.095,orange,True)
legL=pivot("Left leg",(-.15,0,1.1),.78,.12,orange)
legR=pivot("Right leg",(.15,0,1.1),.78,.12,orange)
for leg,x in [(legL,-.16),(legR,.16)]:
    sh=uv("Orange sneaker",(0,-.13,-.79),(.27,.39,.16),shoe);sh.parent=leg
    so=uv("Cream sneaker sole",(0,-.13,-.88),(.28,.39,.055),sole);so.parent=leg
# attach all mascot parts to root, preserving world position
for o in [head,body,armL,armR,legL,legR]:
    o.parent=root
    o.matrix_parent_inverse=root.matrix_world.inverted()
# walk/run cycle and acting beats
for f in range(1,451,10):
    phase=(f/30)*math.tau*1.35
    legL.rotation_euler.y=.5*math.sin(phase);legR.rotation_euler.y=-.5*math.sin(phase)
    armL.rotation_euler.y=-.58*math.sin(phase);armR.rotation_euler.y=.58*math.sin(phase)
    for o in [legL,legR,armL,armR]:o.keyframe_insert(data_path="rotation_euler",frame=f)
    root.location.z=.035*(1+math.sin(phase*2));root.keyframe_insert(data_path="location",frame=f)
# phone held in right hand area
phone=cube("Orbit smartphone",(1.0,-.18,2.35),(.32,.13,.58),phone_mat,.055)
scr=cube("Phone glowing screen",(1.0,-.255,2.35),(.27,.018,.49),screen,.025)
for o in [phone,scr]:
    for f,loc in [(1,(1.15,-.18,2.2)),(90,(.78,-.25,2.55)),(170,(.78,-.25,2.55)),(240,(1.1,-.2,1.5)),(330,(.9,-.2,1.2)),(450,(.78,-.25,2.55))]:
        key(o,f,loc)
# Banana peel prop and staged slip for the selfie episode
if ep.get("gag")=="banana":
    # peel pieces as curved-ish yellow segments on ground
    for a in [-1,0,1]:
        rod("Banana peel strip",(1.25+a*.08,-.45,.12),(1.25+a*.34,-.45+a*.12,.08),.055,banana)
    banana_core=uv("Banana peel center",(1.25,-.45,.11),(.18,.12,.08),banana)
    # Orbit tilts backwards, flails, then lands seated
    for f,loc,rot in [(1,(0,0,0),(0,0,0)),(100,(0,0,0),(0,0,0)),(155,(.05,0,.35),(.1,0,-.15)),(205,(.2,0,.55),(.35,0,-.25)),(255,(.35,0,-.55),(1.25,0,-.35)),(320,(.25,0,-.65),(1.35,0,-.3)),(390,(.1,0,-.1),(.2,0,0)),(450,(0,0,0),(0,0,0))]:
        key(root,f,loc,rot)
elif ep.get("gag")=="bench":
    for f,loc in [(1,(0,1,0)),(170,(0,1,0)),(240,(.35,1,.1)),(320,(0,1,0)),(450,(0,1,0))]:
        pass
elif ep.get("gag")=="snack":
    snack=uv("Flying snack",(1.4,-.2,1.1),(.16,.16,.16),banana)
    for f,loc in [(1,(1.4,-.2,1.1)),(130,(1.4,-.2,1.1)),(230,(1.8,-.2,3.4)),(330,(2.5,-.2,4.0)),(450,(3,-.2,4.5))]:
        key(snack,f,loc)

# Camera and soft cinematic three-point lighting
bpy.ops.object.camera_add(location=(0,-11.5,3.25));cam=bpy.context.object;cam.data.lens=48;look(cam,(0,0,1.55));s.camera=cam
for f,loc in [(1,(0,-11.5,3.25)),(225,(.15,-11.2,3.1)),(450,(0,-11.5,3.25))]:
    key(cam,f,loc);look(cam,(0,0,1.55));cam.keyframe_insert(data_path="rotation_euler",frame=f)
for loc,power,size,color in [
    ((-4,-5,7),1250,5,(1,.78,.55)),
    ((4,-2,5),900,4,(.65,.82,1)),
    ((0,3,6),1300,3,(1,.48,.24))
]:
    bpy.ops.object.light_add(type="AREA",location=loc);l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=size;l.data.color=color;look(l,(0,0,1.5))
# On-screen title, safe margins
bpy.ops.object.text_add(location=(0,-4.0,5.25));t=bpy.context.object
t.data.body=ep.get("short_title","ORBIT'S BIG MOMENT").upper()[:25]
t.data.size=.26;t.data.align_x="CENTER";t.data.extrude=.003;t.data.materials.append(white)
t.rotation_euler=(math.radians(90),0,0)
s.frame_set(1)
bpy.ops.render.render(animation=True)
