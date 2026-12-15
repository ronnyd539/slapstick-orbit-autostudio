import bpy, math, json, sys, os
from mathutils import Vector

def arg_after(flag, default=None):
    if flag in sys.argv:
        i = sys.argv.index(flag)
        if i + 1 < len(sys.argv): return sys.argv[i+1]
    return default

json_path = arg_after("--episode")
out_path = arg_after("--out", "/tmp/orbit_silent.mp4")
with open(json_path, "r", encoding="utf-8") as f:
    episode = json.load(f)

# Reset
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
engine_ids = {item.identifier for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engine_ids else "BLENDER_EEVEE"
if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
    scene.eevee.taa_render_samples = 16
scene.render.resolution_x = 540
scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
scene.render.fps = 15
scene.frame_start = 1
scene.frame_end = 330  # 22 seconds at 15fps
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
scene.render.filepath = out_path
scene.world.color = (0.035, 0.045, 0.08)

def mat(name, color, metallic=0.0, rough=0.5):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = rough
    return m

white = mat("Orbit porcelain white", (0.88,0.91,1.0), 0.05, 0.32)
black = mat("Eyes and mouth", (0.008,0.012,0.02), 0, 0.25)
red = mat("Orbit signature red sneakers", (0.85,0.025,0.045), 0.05, 0.3)
floor_mat = mat("Midnight blue floor", (0.025,0.055,0.11), 0.0, 0.75)
yellow = mat("Comedy prop gold", (1.0,0.52,0.035), 0.1, 0.4)

def uv(name, loc, scale, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return o

def rod(name, a, b, radius, material):
    mid=(Vector(a)+Vector(b))/2
    vec=Vector(b)-Vector(a)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius, depth=vec.length, location=mid)
    o=bpy.context.object; o.name=name; o.data.materials.append(material)
    o.rotation_mode='QUATERNION'; o.rotation_quaternion=vec.to_track_quat('Z','Y')
    bevel=o.modifiers.new("Soft rounded edges","BEVEL"); bevel.width=radius*0.65; bevel.segments=3
    o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return o

# Stage
bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-0.08))
bpy.context.object.data.materials.append(floor_mat)
# Background graphic pillars
for x in [-4.5,4.5]:
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x,1.5,2.3))
    p=bpy.context.object; p.scale=(0.12,0.12,2.5); p.data.materials.append(yellow)

# Orbit parts, parented to an animated root
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0,0,0))
root=bpy.context.object; root.name="ORBIT_ROOT"
head=uv("Orbit head",(0,0,2.65),(0.63,0.56,0.63),white)
body=uv("Orbit torso",(0,0,1.62),(0.25,0.20,0.62),white)
parts=[head,body]
# Eyes on front (-Y)
parts += [uv("Left eye",(-0.22,-0.51,2.76),(0.075,0.045,0.11),black),
          uv("Right eye",(0.22,-0.51,2.76),(0.075,0.045,0.11),black)]
# smile as tiny curve
curve=bpy.data.curves.new("Orbit smile","CURVE"); curve.dimensions='3D'; curve.bevel_depth=0.025; curve.bevel_resolution=3
s=curve.splines.new('POLY'); s.points.add(12)
for i,p in enumerate(s.points):
    x=-0.15+0.30*i/12
    z=2.49+0.08*(1-(x/0.15)**2)
    p.co=(x,-0.54,z,1)
sm=bpy.data.objects.new("Smile",curve); bpy.context.collection.objects.link(sm); sm.data.materials.append(black); parts.append(sm)

# Arms and legs
parts += [
 rod("Left arm",(-0.23,0,2.02),(-0.66,-0.02,1.45),0.075,white),
 rod("Right arm",(0.23,0,2.02),(0.66,-0.02,1.45),0.075,white),
 rod("Left leg",(-0.13,0,1.15),(-0.25,-0.02,0.38),0.09,white),
 rod("Right leg",(0.13,0,1.15),(0.25,-0.02,0.38),0.09,white),
 uv("Left red sneaker",(-0.29,-0.10,0.20),(0.25,0.36,0.13),red),
 uv("Right red sneaker",(0.31,-0.10,0.20),(0.25,0.36,0.13),red),
]
for o in parts:
    o.parent=root
    o.matrix_parent_inverse=root.matrix_world.inverted()

# Floating comic prop changes by episode type
prop = uv("Comedy prop",(1.35,0,1.7),(0.34,0.34,0.34),yellow)
prop.parent=root; prop.matrix_parent_inverse=root.matrix_world.inverted()
prop.keyframe_insert(data_path="location", frame=1)
prop.location.x=0.8; prop.location.z=2.7; prop.keyframe_insert(data_path="location", frame=140)
prop.location.x=1.5; prop.location.z=1.0; prop.keyframe_insert(data_path="location", frame=250)
prop.location.x=1.35; prop.location.z=1.7; prop.keyframe_insert(data_path="location", frame=330)

# Orbit comedic movement
for frame, loc, rot in [
    (1,(-0.4,0,0),(0,0,0)),
    (55,(-0.1,0,0),(0,0,0.08)),
    (110,(0.25,0,0),(0.0,0.0,-0.12)),
    (165,(0.1,0,0),(0.0,0.0,0.55)),
    (220,(-0.2,0,0),(0.0,0.0,-0.45)),
    (275,(0.0,0,0),(0.0,0.0,0.12)),
    (330,(0.0,0,0),(0.0,0.0,0)),
]:
    root.location=loc; root.rotation_euler=rot
    root.keyframe_insert(data_path="location",frame=frame)
    root.keyframe_insert(data_path="rotation_euler",frame=frame)

# Camera
bpy.ops.object.camera_add(location=(0,-10,2.3))
cam=bpy.context.object; cam.data.lens=48
cam.rotation_euler=(math.radians(82),0,0)
# Aim camera toward stage center
direction=Vector((0,0,1.55))-cam.location
cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
scene.camera=cam
cam.data.dof.use_dof=False

# Lights
for loc, energy, size in [((-4,-5,7),900,5),((4,-2,5),650,4),((0,3,6),1100,3)]:
    bpy.ops.object.light_add(type='AREA', location=loc)
    light=bpy.context.object; light.data.energy=energy; light.data.shape='DISK'; light.data.size=size
    light.rotation_euler=(Vector((0,0,1.5))-light.location).to_track_quat('-Z','Y').to_euler()

# Add title card text in 3D, parent to camera-facing area near upper frame.
bpy.ops.object.text_add(location=(-2.0,0,4.0), rotation=(math.radians(90),0,0))
txt=bpy.context.object; txt.data.body=episode.get("short_title","ORBIT'S BIG IDEA")[:28]
txt.data.size=0.27; txt.data.extrude=0.003; txt.data.materials.append(white)

scene.view_settings.view_transform='Standard'
scene.view_settings.look='Medium High Contrast'
scene.camera.data.lens=52
scene.render.image_settings.color_mode='RGB'
scene.frame_set(1)
bpy.ops.render.render(animation=True)
