"""OptiX studio renders and alpha-safe resampling of UI portraits."""

import bpy
import json
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from PIL import Image, ImageEnhance
from atlas import BUILD, UI, dds
from hulls import Hull, NAMES


def paint():
    mat = bpy.data.materials["Atlas"]
    mat.use_nodes = True
    tree = mat.node_tree
    bsdf = tree.nodes.get("Principled BSDF")
    for key, target in [
        ("diff", "Base Color"),
        ("metal", "Metallic"),
        ("rough", "Roughness"),
        ("norm", "Normal"),
    ]:
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(BUILD / f"{key}.png"))
        if key != "diff":
            node.image.colorspace_settings.name = "Non-Color"
        socket = node.outputs[0]
        if key == "norm":
            node.image.alpha_mode = "CHANNEL_PACKED"
            normal = tree.nodes.new("ShaderNodeNormalMap")
            normal.inputs["Strength"].default_value = 0.65
            tree.links.new(socket, normal.inputs["Color"])
            socket = normal.outputs[0]
        tree.links.new(socket, bsdf.inputs[target])


def aim(obj, target):
    obj.rotation_euler = (
        (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    )


def light(position, color, energy, size):
    bpy.ops.object.light_add(type="AREA", location=position)
    lamp = bpy.context.object
    lamp.data.color = color
    lamp.data.energy = energy
    lamp.data.shape = "DISK"
    lamp.data.size = size
    aim(lamp, (0, 0, 1))


def render(mesh_for):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    if not any(dev.use for dev in prefs.devices):
        raise RuntimeError("Cycles needs an OptiX GPU")
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_percentage = 100
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("North sky")
    scene.world.color = (0.46, 0.46, 0.46)
    light((6, -6, 10), (1, 1, 1), 1650, 6)
    light((-6, -8, 4), (0.75, 0.75, 0.75), 1050, 5)
    light((-3, 5, 6), (1, 1, 1), 4000, 4)
    light((5, 2, -3), (0.6, 0.6, 0.6), 320, 5)
    bpy.ops.object.camera_add()
    scene.camera = cam = bpy.context.object
    cam.data.lens = 51
    for i, name in enumerate(NAMES):
        hull = Hull(name, 0, portrait=True)
        obj = mesh_for(hull)
        if i == 0:
            paint()
        bevel = obj.modifiers.new("Milled edges", "BEVEL")
        bevel.width = 0.018
        bevel.segments = 2
        bevel.harden_normals = True
        for is_icon in [True, False]:
            air = i >= 3
            target = (0, 0, 0 if air else 2.1)
            eye = (
                (16, -16, (-7 if air else 11))
                if is_icon
                else (15, -24, (-6 if air else 9))
            )
            cam.location = Vector(target) + Vector(eye)
            aim(cam, target)
            width = 896 if is_icon else 1728
            scene.render.resolution_x = width
            scene.render.resolution_y = width if is_icon else 972
            file = BUILD / (name + ("_icon.png" if is_icon else ".png"))
            scene.render.filepath = str(file)
            bpy.ops.render.render(write_still=True)
            im = Image.open(file).convert("RGBA")
            alpha = im.getchannel("A")
            im = im.convert("L").convert("RGBA")
            im.putalpha(alpha)
            im.save(file)
            if not is_icon:
                if not air:
                    # The visible waterline follows the near side of the hull.
                    def project(point):
                        u, v, _ = world_to_camera_view(scene, cam, Vector(point))
                        return (u * width, (1 - v) * scene.render.resolution_y)

                    data = dict(
                        waterline=sorted(map(project, hull.waterline)),
                        funnels=list(map(project, hull.funnels)),
                    )
                    (BUILD / f"{name}.json").write_text(json.dumps(data))
                continue
            im = im.crop(im.getbbox())
            im.thumbnail((480, 480), Image.Resampling.LANCZOS)
            frame = Image.new("RGBA", (512, 512))
            frame.alpha_composite(
                ImageEnhance.Contrast(im).enhance(1.12),
                ((512 - im.width) // 2, (512 - im.height) // 2),
            )
            dds(UI / f"{name}_0.dds", frame)
            frame.save(BUILD / f"{name}_512.png")
        bpy.data.objects.remove(obj, do_unlink=True)
    from showcase import compose

    compose()
