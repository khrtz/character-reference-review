"""Run in Blender background mode to render fixed orthographic character views."""

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def render(model, output, resolution=512, frame_path=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(model.resolve()))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if not meshes:
        raise ValueError("GLB does not contain a mesh")
    if frame_path:
        frame = json.loads(frame_path.read_text(encoding="utf-8"))
        center = Vector(frame["center"])
        scale = float(frame["scale"])
        if len(center) != 3 or scale <= 0:
            raise ValueError("invalid framing preset")
    else:
        points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
        low = Vector(tuple(min(point[i] for point in points) for i in range(3)))
        high = Vector(tuple(max(point[i] for point in points) for i in range(3)))
        center = (low + high) / 2
        scale = max(high - low) * 1.15
        if scale == 0:
            raise ValueError("mesh has empty bounds")
    output.mkdir(parents=True, exist_ok=True)
    (output / "framing.json").write_text(
        json.dumps({"center": list(center), "scale": scale}, indent=2), encoding="utf-8"
    )
    data = bpy.data.cameras.new("Review Ortho")
    data.type = "ORTHO"
    data.ortho_scale = scale
    data.clip_start = max(0.000001, scale * 0.001)
    data.clip_end = max(10.0, scale * 10)
    camera = bpy.data.objects.new("Review Ortho", data)
    scene = bpy.context.scene
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.show_cavity = False
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_x = scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    for name, direction in {
        "front": (0, -1, 0),
        "left": (-1, 0, 0),
        "back": (0, 1, 0),
        "right": (1, 0, 0),
    }.items():
        camera.location = center + Vector(direction) * (2.5 * scale)
        camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str((output / f"{name}.png").resolve())
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--use-framing", type=Path)
    parser.add_argument("--resolution", type=int, default=512)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    if args.resolution < 64:
        parser.error("resolution must be at least 64")
    render(args.model, args.output, resolution=args.resolution, frame_path=args.use_framing)
