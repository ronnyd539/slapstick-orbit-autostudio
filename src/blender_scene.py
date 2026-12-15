import bpy, math, json, sys, os, random
from mathutils import Vector

def arg_after(flag, default=None):
    if flag in sys.argv:
        i = sys.argv.index(flag)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default

episode_path = arg_after("--episode")
out_path = arg_after("--out", "/tmp/orbit.mp4")
with open(episode_path, "r", encoding="utf-8") as f:
    episode = json.load(f)

# Clean scene and configure deterministic render.
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
engines = {x.identifier for x in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
    scene.eevee.taa_render_samples = 48
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 100
scene.render.fps = 30
scene.frame_start = 1
scene.frame_end = 660
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "HIGH"
scene.render.ffmpeg.ffmpeg_preset = "GOOD"
scene.render.filepath = out_path
scene.render.image_settings.color_mode = "RGB"
scene.world.color = (0.035, 0.045, 0.08)
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "Medium High Contrast"
scene.render.film_transparent = False

def material(name, color, metallic=0.0, rough=0.42, emission=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = rough
    if emission:
        emission_socket = bs.inputs.get("Emission Color") or bs.inputs.get("Emission")
        if emission_socket is not None:
            emission_socket.default_value = (*color, 1)
        strength_socket = bs.inputs.get("Emission Strength")
        if strength_socket is not None:
            strength_socket.default_value = emission
    return m

white = material("Orbit soft porcelain", (0.92, 0.95, 1.0), 0.04, 0.27)
black = material("Glossy charcoal", (0.012, 0.018, 0.03), 0, 0.22)
red = material("Orbit signature red", (0.9, 0.025, 0.055), 0.08, 0.25)
blue = material("Midnight teal", (0.018, 0.09, 0.16), 0.1, 0.55)
cyan = material("Neon cyan", (0.02, 0.65, 0.9), 0.15, 0.25, 0.35)
gold = material("Warm pizza gold", (1.0, 0.38, 0.035), 0, 0.38)
cheese = material("Cheese", (1.0, 0.68, 0.12), 0, 0.55)
green = material("Accent green", (0.08, 0.75, 0.38), 0, 0.4)
purple = material("Accent purple", (0.32, 0.12, 0.65), 0.05, 0.4)

def smooth(obj):
    if obj.type == "MESH":
        for p in obj.data.polygons: p.use_smooth = True
    return obj

def sphere(name, loc, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=loc)
    o = bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(mat)
    return smooth(o)

def cube(name, loc, scale, mat, bevel=0.08):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    if bevel:
        b=o.modifiers.new("Rounded cartoon edges","BEVEL"); b.width=bevel; b.segments=4
        o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return o

def rod(name, a, b, radius, mat):
    va,vb=Vector(a),Vector(b); d=vb-va
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=d.length, location=(va+vb)/2)
    o=bpy.context.object; o.name=name; o.rotation_mode="QUATERNION"
    o.rotation_quaternion=d.to_track_quat("Z","Y"); o.data.materials.append(mat)
    bevel=o.modifiers.new("Soft limb edges","BEVEL"); bevel.width=radius*0.45; bevel.segments=3
    o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return smooth(o)

def key(obj, frame, loc=None, rot=None):
    if loc is not None:
        obj.location=loc; obj.keyframe_insert(data_path="location", frame=frame)
    if rot is not None:
        obj.rotation_euler=rot; obj.keyframe_insert(data_path="rotation_euler", frame=frame)

def look_at(obj, point):
    obj.rotation_euler=(Vector(point)-obj.location).to_track_quat("-Z","Y").to_euler()

# Stage: glossy floor, layered city shapes and soft graphic lighting.
floor = cube("Stage floor",(0,0,-0.22),(18,18,0.35),blue,0.12)
for i,x in enumerate([-5.7,-4.2,-2.8,2.8,4.2,5.7]):
    h=2.0+(i%3)*0.8
    b=cube("Stylized skyline",(x,3.0,h/2-0.05),(1.0,0.8,h),purple if i%2 else blue,0.08)
    for z in [0.6,1.2,1.8,2.4]:
        if z < h:
            cube("Glowing window",(x,2.56,z),(0.18,0.025,0.22),cyan,0.015)
# Backdrop
cube("Deep backdrop",(0,4.2,3.0),(18,0.3,8),blue,0.1)

# Orbit character with separately animated limbs.
root=bpy.data.objects.new("ORBIT_ROOT",None); scene.collection.objects.link(root)
head=sphere("Orbit head",(0,0,2.75),(0.58,0.52,0.58),white)
torso=sphere("Orbit torso",(0,0,1.72),(0.29,0.22,0.66),white)
eye_l=sphere("Left eye",(-0.20,-0.485,2.83),(0.075,0.045,0.115),black)
eye_r=sphere("Right eye",(0.20,-0.485,2.83),(0.075,0.045,0.115),black)
# Smile curve
cv=bpy.data.curves.new("Orbit smile","CURVE"); cv.dimensions="3D"; cv.bevel_depth=0.022; cv.bevel_resolution=4
sp=cv.splines.new("POLY"); sp.points.add(12)
for i,p in enumerate(sp.points):
    x=-0.13+0.26*i/12; z=2.58+0.055*(1-(x/0.13)**2); p.co=(x,-0.515,z,1)
sm=bpy.data.objects.new("Orbit smile",cv); scene.collection.objects.link(sm); sm.data.materials.append(black)
# Parenting body/head/face
for obj in [head,torso,eye_l,eye_r,sm]:
    obj.parent=root; obj.matrix_parent_inverse=root.matrix_world.inverted()

# Pivoted limbs: cylinders are built in local coordinates around pivots.
def limb_pivot(name, loc, length, radius, mat, angle=0):
    pivot=bpy.data.objects.new(name+"_pivot",None); scene.collection.objects.link(pivot); pivot.location=loc
    segment=rod(name,(0,0,0),(0,0,-length),radius,mat)
    segment.parent=pivot; segment.location=(0,0,-length/2); segment.rotation_euler=(0,0,0)
    return pivot

arm_l=limb_pivot("Left arm",(-0.26,0,2.18),0.72,0.085,white)
arm_r=limb_pivot("Right arm",(0.26,0,2.18),0.72,0.085,white)
leg_l=limb_pivot("Left leg",(-0.14,0,1.20),0.78,0.105,white)
leg_r=limb_pivot("Right leg",(0.14,0,1.20),0.78,0.105,white)
shoe_l=sphere("Left red sneaker",(-0.17,-0.10,0.25),(0.25,0.37,0.14),red)
shoe_r=sphere("Right red sneaker",(0.17,-0.10,0.25),(0.25,0.37,0.14),red)
for shoe,piv in [(shoe_l,leg_l),(shoe_r,leg_r)]:
    shoe.parent=piv; shoe.location=(0,-0.10,-0.78)
for obj in [arm_l,arm_r,leg_l,leg_r]:
    obj.parent=root; obj.matrix_parent_inverse=root.matrix_world.inverted()

# Repeating walk cycle with body bounce and arm swing.
for f in range(1,661,15):
    phase=(f/30.0)*2*math.pi*1.6
    leg_l.rotation_euler.y=0.42*math.sin(phase)
    leg_r.rotation_euler.y=-0.42*math.sin(phase)
    arm_l.rotation_euler.y=-0.48*math.sin(phase)
    arm_r.rotation_euler.y=0.48*math.sin(phase)
    for obj in [leg_l,leg_r,arm_l,arm_r]:
        obj.keyframe_insert(data_path="rotation_euler",frame=f)
    root.location.z=0.045*(1+math.sin(phase*2))
    root.keyframe_insert(data_path="location",frame=f)

# Animate Orbit's reaction and a readable title in camera space.
for f,x,rz in [(1,-0.8,0),(90,-0.25,0),(180,0.25,0.08),(300,0.0,-0.15),(450,-0.25,0.10),(600,0.0,0)]:
    key(root,f,(x,0,0),(0,0,rz))
# Props by episode type.
gag=episode.get("gag","pizza")
prop_mat=gold if gag in ("pizza","button") else green
if gag=="pizza":
    # Pizza box and flying drone
    box=cube("Pizza delivery box",(1.8,0.0,1.0),(1.15,0.85,0.24),gold,0.12)
    cube("Pizza box lid",(1.8,0.0,1.14),(1.18,0.88,0.08),cheese,0.05)
    for x,y in [(1.5,-0.2),(1.9,-0.18),(1.7,0.16)]:
        sphere("Pepperoni",(x,y,1.20),(0.10,0.10,0.025),red)
    drone=sphere("Delivery drone",(1.8,0.15,2.15),(0.42,0.22,0.14),black)
    for dx in [-0.48,0.48]:
        rod("Drone arm",(1.8,0.15,2.15),(1.8+dx,0.15,2.22),0.045,black)
        bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=0.22,depth=0.025,location=(1.8+dx,0.15,2.24))
        bpy.context.object.data.materials.append(cyan)
    for f,loc in [(1,(2.8,0,3.4)),(150,(1.7,0,3.1)),(300,(0.15,-0.1,3.5)),(420,(0.0,-0.1,3.4)),(540,(1.7,0,2.5)),(660,(2.8,0,3.4))]:
        key(drone,f,loc)
        key(box,f,(loc[0],loc[1],max(0.6,loc[2]-1.1)))
elif gag=="door":
    door=cube("Automatic door",(2.1,0.6,1.8),(1.25,0.18,3.3),cyan,0.06)
    for f,x in [(1,2.1),(180,2.1),(300,3.3),(420,3.3),(540,2.1),(660,2.1)]:
        key(door,f,(x,0.6,1.8))
elif gag=="button":
    base=cube("Button pedestal",(2.0,0.4,0.65),(1.0,0.8,1.3),black,0.08)
    btn=sphere("Giant red button",(2.0,-0.05,1.42),(0.48,0.48,0.22),red)
    for f,z in [(1,1.42),(260,1.42),(300,1.18),(350,1.42),(660,1.42)]:
        key(btn,f,(2.0,-0.05,z))
elif gag=="chair":
    seat=cube("Smart chair seat",(2.0,0.1,1.0),(1.0,0.9,0.22),red,0.12)
    cube("Chair back",(2.0,0.48,1.8),(1.0,0.18,1.5),red,0.12)
    for f,x in [(1,2.0),(240,2.0),(320,3.3),(410,1.8),(500,3.0),(660,2.0)]:
        key(seat,f,(x,0.1,1.0))
elif gag=="robot":
    bot=cube("Helpful robot",(2.0,0.1,1.5),(0.8,0.65,1.8),green,0.18)
    sphere("Robot head",(2.0,-0.02,2.55),(0.48,0.38,0.42),green)
    for x in [1.83,2.17]: sphere("Robot eye",(x,-0.37,2.62),(0.06,0.04,0.08),black)
    for f,x in [(1,2.8),(220,2.0),(400,2.0),(520,2.8),(660,2.8)]:
        key(bot,f,(x,0.1,1.5))
elif gag=="umbrella":
    handle=rod("Umbrella handle",(2.0,0.0,0.6),(2.0,0.0,2.0),0.045,black)
    bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=0.85,radius2=0.08,depth=0.55,location=(2.0,0.0,2.0))
    canopy=bpy.context.object; canopy.name="Umbrella canopy"; canopy.data.materials.append(red)
    for f,rz in [(1,0),(180,0),(300,1.2),(420,3.2),(540,5.0),(660,6.28)]:
        key(canopy,f,(2.0,0,2.0),(0,0,rz))
        key(handle,f,(2.0,0,0.6),(0,0,rz))

# Camera: portrait composition, slight dolly and gentle reframing.
bpy.ops.object.camera_add(location=(0,-12,3.1))
cam=bpy.context.object; cam.data.lens=48; look_at(cam,(0.2,0,1.65)); scene.camera=cam
for f,loc in [(1,(0,-12,3.1)),(220,(-0.25,-11.5,3.0)),(440,(0.25,-11.5,3.0)),(660,(0,-12,3.1))]:
    key(cam,f,loc); look_at(cam,(0.2,0,1.65)); cam.keyframe_insert(data_path="rotation_euler",frame=f)
# Three-point lighting and rim.
for loc,power,size,color in [
    ((-4,-5,7),1500,5,(0.72,0.85,1.0)),
    ((4,-2,5),1100,4,(1.0,0.45,0.25)),
    ((0,3,6),1800,3,(0.25,0.65,1.0)),
]:
    bpy.ops.object.light_add(type="AREA",location=loc)
    l=bpy.context.object; l.data.energy=power; l.data.shape="DISK"; l.data.size=size; l.data.color=color
    look_at(l,(0,0,1.5))
# Camera-facing title, kept within safe top margin.
bpy.ops.object.text_add(location=(-2.3,-4.0,5.0))
title=bpy.context.object
title.data.body=episode.get("short_title","ORBIT'S BIG ADVENTURE")[:30]
title.data.size=0.30; title.data.extrude=0.004; title.data.align_x="CENTER"
title.data.materials.append(white)
title.rotation_euler=(math.radians(90),0,0)
scene.frame_set(1)
bpy.ops.render.render(animation=True)
