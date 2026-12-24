# Raking-light sweep over one tile, flat vs with room-render's derived normal map (the "Tile maps" frames).
# Run in the room-render Blender image:
#   blender -b --factory-startup --python relief.py -- <face.jpg> <normal.png> <outdir> <flat|mapped> 72 0.5 0.3
# (the last two are normal strength and roughness; the frames in ../assets/relief/ used the greige floor tile).
# Every second frame, resized to 800x600, is in ../assets/relief/.
import bpy, sys, math
argv = sys.argv[sys.argv.index("--") + 1:]
face, normal, out, mode = argv[0], argv[1], argv[2], argv[3]  # mode: flat | mapped
N = int(argv[4]) if len(argv) > 4 else 60
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"; prefs.get_devices()
for d in prefs.devices: d.use = True
sc.cycles.device = "GPU"; sc.cycles.samples = 96; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1200, 900
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 90
sc.view_settings.view_transform = "AgX"
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.01, 0.012, 0.016, 1)
bpy.ops.mesh.primitive_plane_add(size=1)
p = bpy.context.object; p.scale = (0.6096 / 2 * 2, 1.2192 / 2 * 2, 1)  # 24 x 48 in
bpy.ops.object.transform_apply(scale=True)
m = bpy.data.materials.new("tile"); m.use_nodes = True; nt = m.node_tree
bsdf = nt.nodes["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = float(argv[6]) if len(argv) > 6 else 0.32
tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(face)
nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
if mode == "mapped":
    nx = nt.nodes.new("ShaderNodeTexImage"); nx.image = bpy.data.images.load(normal); nx.image.colorspace_settings.name = "Non-Color"
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = float(argv[5]) if len(argv) > 5 else 0.7
    nt.links.new(nx.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
p.data.materials.append(m)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 60
cam.location = (0, -1.25, 1.05); cam.rotation_euler = (math.radians(50), 0, 0)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
L = bpy.data.objects.new("L", bpy.data.lights.new("L", "SUN")); sc.collection.objects.link(L)
L.data.energy = 4.0; L.data.angle = math.radians(1.5)
for f in range(N):
    az = math.radians(-75 + 150 * f / (N - 1))   # sun swings across, grazing at 14 degrees
    L.rotation_euler = (math.radians(90 - 17), 0, az)
    sc.render.filepath = f"{out}/{mode}_{f:03d}.jpg"
    bpy.ops.render.render(write_still=True)
