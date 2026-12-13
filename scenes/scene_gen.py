"""Build a small, reproducible stylised character set for render benchmarking.

Not an art project: it exists so a render time measured on one machine can be
compared with another. It contains the pieces a talking-character scene needs:
a ground plane, two walls, two low-poly humanoid figures, a three-light setup
and a camera that moves across 48 frames.

Usage:
    blender -b --python scenes/scene_gen.py -- /path/to/bench_scene.blend
"""

import math
import sys

import bpy

FRAME_START = 1
FRAME_END = 48
FPS = 24
RES_X = 1280
RES_Y = 720


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_material(name, color, roughness=0.5, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
    return mat


def add_cube(name, location, scale, mat, rotation=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.rotation_euler = rotation
    obj.data.materials.append(mat)
    return obj


def add_cylinder(name, location, radius, depth, mat, rotation=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=10, radius=radius, depth=depth, location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler = rotation
    obj.data.materials.append(mat)
    return obj


def add_sphere(name, location, radius, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=16, ring_count=8, radius=radius, location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def build_figure(prefix, origin, body_mat, skin_mat, facing=0.0):
    """A blocky humanoid: torso, head, two arms, two legs."""
    x, y, z = origin
    add_cube(prefix + "_torso", (x, y, z + 0.95), (0.42, 0.24, 0.62), body_mat)
    add_sphere(prefix + "_head", (x, y, z + 1.45), 0.18, skin_mat)
    for side, dx in (("L", -0.30), ("R", 0.30)):
        add_cylinder(
            prefix + "_arm_" + side,
            (x + dx, y, z + 1.00),
            0.07,
            0.62,
            body_mat,
            rotation=(0.0, math.radians(8.0 if dx < 0 else -8.0), 0.0),
        )
        add_cylinder(
            prefix + "_leg_" + side,
            (x + (0.14 if dx < 0 else -0.14), y, z + 0.32),
            0.09,
            0.64,
            skin_mat,
        )
    return None


def main():
    argv = sys.argv
    out_path = argv[argv.index("--") + 1] if "--" in argv else "bench_scene.blend"

    reset_scene()
    scene = bpy.context.scene

    floor_mat = make_material("floor", (0.35, 0.33, 0.30), 0.7)
    wall_mat = make_material("wall", (0.72, 0.70, 0.66), 0.8)
    skin_a = make_material("skin_a", (0.62, 0.45, 0.34), 0.6)
    skin_b = make_material("skin_b", (0.50, 0.36, 0.28), 0.6)
    coat_a = make_material("coat_a", (0.16, 0.28, 0.55), 0.55)
    coat_b = make_material("coat_b", (0.55, 0.20, 0.18), 0.55)

    # Set: ground plane plus two walls (a simple interior corner).
    add_cube("ground", (0.0, 0.0, -0.05), (14.0, 14.0, 0.1), floor_mat)
    add_cube("wall_back", (0.0, 2.6, 1.5), (12.0, 0.2, 3.0), wall_mat)
    add_cube("wall_side", (-3.6, 0.0, 1.5), (0.2, 5.2, 3.0), wall_mat)

    # Two characters, roughly facing each other, as in a dialogue shot.
    build_figure("char_a", (-0.75, -0.2, 0.0), coat_a, skin_a)
    build_figure("char_b", (0.85, 0.35, 0.0), coat_b, skin_b)

    # Simple prop so there is some geometry between them.
    add_cube("table", (0.05, 0.05, 0.35), (1.1, 0.7, 0.08), make_material("table", (0.28, 0.20, 0.14), 0.4))

    # Lights: key area light, fill area light, and a weak sun for ambient.
    bpy.ops.object.light_add(type="AREA", location=(-2.6, -3.0, 3.4))
    key = bpy.context.active_object
    key.name = "key_light"
    key.data.energy = 400.0
    key.data.size = 2.5
    key.rotation_euler = (math.radians(52.0), 0.0, math.radians(-38.0))

    bpy.ops.object.light_add(type="AREA", location=(2.8, -1.6, 2.4))
    fill = bpy.context.active_object
    fill.name = "fill_light"
    fill.data.energy = 120.0
    fill.data.size = 3.0
    fill.rotation_euler = (math.radians(70.0), 0.0, math.radians(50.0))

    bpy.ops.object.light_add(type="SUN", location=(0.0, 0.0, 6.0))
    sun = bpy.context.active_object
    sun.name = "sun"
    sun.data.energy = 0.8
    sun.rotation_euler = (math.radians(35.0), math.radians(15.0), 0.0)

    # World: soft grey so shadows are not pitch black.
    world = bpy.data.worlds.new("bench_world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.06, 0.08, 1.0)
    scene.world = world

    # Camera with a slow dolly across the 48-frame shot, aimed by a track-to.
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.05, 0.1, 1.05))
    target = bpy.context.active_object
    target.name = "camera_target"

    bpy.ops.object.camera_add(location=(-4.2, -5.4, 2.6))
    cam = bpy.context.active_object
    cam.name = "bench_camera"
    cam.data.lens = 50.0
    track = cam.constraints.new(type="TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    scene.camera = cam

    cam.location = (-4.2, -5.4, 2.6)
    cam.keyframe_insert("location", frame=FRAME_START)
    cam.location = (-2.6, -4.6, 2.2)
    cam.keyframe_insert("location", frame=FRAME_END)
    for fc in cam.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"

    # Render settings: the benchmark is defined here, not on the command line.
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 15
    scene.render.film_transparent = False
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 4

    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print("SCENE_SAVED " + out_path)


if __name__ == "__main__":
    main()
