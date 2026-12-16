"""Run from Python 3.11 with the bpy module. No display server required."""

import argparse
import json
import struct
import subprocess
import xml.etree.ElementTree as ET

import bpy
import numpy as np

from atlas import BUILD, GRAPHICS, bake
from hulls import Hull, NAMES, LIMITS

FORMAT = "P4h_N4b_G4b_B4b_T2h"
RDM = BUILD / "bin/rdm4-bin"
PREFIX = "data/graphics/pantheon/"


def mesh_for(hull):
    mesh = bpy.data.meshes.new(hull.name)
    mesh.from_pydata(hull.vertices, [], hull.faces)
    for index in hull.smooth_faces:
        mesh.polygons[index].use_smooth = True
    mesh.update()
    uv = mesh.uv_layers.new(name="Atlas")
    # Box projection within inset swatches, scaled to avoid bleeding at seams.
    points = np.array(hull.vertices)
    indices = np.fromiter((loop.vertex_index for loop in mesh.loops), int)
    sizes = np.array([p.loop_total for p in mesh.polygons])
    starts = np.cumsum(sizes) - sizes
    normals = np.array([tuple(p.normal) for p in mesh.polygons])
    dimensions = np.array([[1, 2], [0, 2], [0, 1]])[np.argmax(abs(normals), axis=1)]
    coords = np.take_along_axis(
        points[indices], np.repeat(dimensions, sizes, axis=0), axis=1
    )
    lower = np.minimum.reduceat(coords, starts)
    scale = np.maximum(np.maximum.reduceat(coords, starts) - lower, 1.15)
    paint = np.array(hull.colors)
    offset = np.column_stack((paint % 4, 3 - paint // 4))
    local = (coords - np.repeat(lower, sizes, axis=0)) / np.repeat(scale, sizes, axis=0)
    uv.data.foreach_set(
        "uv",
        ((local * 0.89 + 0.055 + np.repeat(offset, sizes, axis=0)) * 0.25)
        .astype("f")
        .ravel(),
    )
    mesh.calc_loop_triangles()
    mesh.materials.append(
        bpy.data.materials.get("Atlas") or bpy.data.materials.new("Atlas")
    )
    obj = bpy.data.objects.new(hull.name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def export(hull):
    obj = mesh_for(hull)
    triangles = len(obj.data.loop_triangles)
    if triangles > LIMITS[hull.lod]:
        raise ValueError((hull.name, hull.lod, triangles))
    glb = BUILD / f"{hull.name}_lod{hull.lod}.glb"
    rdm = GRAPHICS / glb.with_suffix(".rdm").name
    obj.select_set(True)
    obj.modifiers.new("Triangulate", "TRIANGULATE")
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=str(glb),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_tangents=True,
        export_yup=True,
        export_materials="PLACEHOLDER",
    )
    bpy.data.objects.remove(obj, do_unlink=True)
    subprocess.run([RDM, "-i", glb, "-g", FORMAT, "-o", rdm, "--force"], check=True)
    check = BUILD / "check.glb"
    subprocess.run([RDM, "-i", rdm, "-o", check, "--force"], check=True)
    data = check.read_bytes()
    gltf = json.loads(data[20 : 20 + struct.unpack_from("<I", data, 12)[0]])
    parts = gltf["meshes"][0]["primitives"]
    count = sum(gltf["accessors"][p["indices"]]["count"] for p in parts) // 3
    if count != triangles or len(parts) != 1:
        raise ValueError((rdm, count, triangles))
    print(hull.name, hull.lod, triangles, flush=True)


def fields(parent, **values):
    for key, value in values.items():
        ET.SubElement(parent, key).text = str(value)


def config(parent, kind, **values):
    node = ET.SubElement(parent, "Config")
    fields(node, ConfigType=kind, **values)
    return node


def transform(node, pos):
    values = {"Position." + axis: round(v, 6) for axis, v in zip("xyz", pos)}
    values.update({"Rotation." + axis: int(axis == "w") for axis in "xyzw"})
    config(
        ET.SubElement(node, "Transformer"),
        "ORIENTATION_TRANSFORM",
        Conditions=0,
        **values,
        Scale=1,
    )


def dummy(info, kind, label, point, extents=(0.1, 0.1, 0.1)):
    elem = ET.SubElement(info, kind)
    fields(elem, Name=label)
    for tag, vec in [
        ("Position", point),
        ("Rotation", (0, 0, 0, 1)),
        ("Extents", extents),
    ]:
        fields(
            ET.SubElement(elem, tag),
            **{k + "f": round(x, 6) for k, x in zip("xyzw", vec)},
        )


def game_config(hull):
    points = np.array(hull.vertices)[:, [0, 2, 1]]
    points[:, 2] *= -1
    center = (points.min(axis=0) + points.max(axis=0)) / 2
    extent = np.ptp(points, axis=0) / 2 + 0.03
    root = ET.Element("Config")
    fields(root, ConfigType="MAIN", RenderPropertyFlags=134414976, SimplygonFlags=0)
    for prefix in ("", "Mesh"):
        for label, value in [("Center", center), ("Extent", extent)]:
            fields(
                root,
                **{prefix + label + "." + k: round(v, 6) for k, v in zip("xyz", value)},
            )
        fields(root, **{prefix + "Radius": round(np.linalg.norm(extent), 6)})
    # Native renderer resolves _lod1 through _lod3 from the _lod0 file.
    model = config(
        ET.SubElement(root, "Models"),
        "MODEL",
        FileName=PREFIX + hull.name + "_lod0.rdm",
    )
    transform(model, (0, 0, 0))
    fields(model, Name=hull.name)
    tex = PREFIX + "pantheon_"
    config(
        ET.SubElement(model, "Materials"),
        "MATERIAL",
        VertexFormat=FORMAT,
        ShaderID=8,
        Common="Common",
        TerrainAdaption="TerrainAdaption",
        Environment="Environment",
        NumBonesPerVertex=0,
        DIFFUSE_ENABLED=1,
        NORMAL_ENABLED=1,
        METALLIC_TEX_ENABLED=1,
        SEPARATE_AO_TEXTURE=1,
        WATER_CUTOUT_ENABLED=int(bool(hull.funnels)),
        Name="Pantheon",
        cModelDiffTex=tex + "diff.psd",
        cModelNormalTex=tex + "norm.psd",
        cModelMetallicTex=tex + "metal.psd",
        cSeparateAOTex=tex + "ao.psd",
        **{"cDiffuseColor." + k: 1 for k in "rgb"},
    )
    if hull.funnels:
        particles = ET.SubElement(root, "Particles")
        for x, y, z in hull.funnels:
            p = config(
                particles,
                "PARTICLE",
                IsEmitterBound=1,
                DelayFadeOut=1,
                DarkenAtNight=1,
                FileName="data/graphics/effects/particles/smoke_fog_steam/smoke_light_small_01_loop.rdp",
                TimeScale=1.3,
                WindImpact=0.4,
                Alpha=0.68,
            )
            transform(p, (x, z, -y))
            fields(ET.SubElement(p, "Color"), x=0.16, y=0.16, z=0.16)
    info = ET.Element("Info")
    fields(info, DisableFeedbackArea=0)
    dummy(info, "BoundingBox", "BoundingBox", center, extent)
    dummy(info, "MeshBoundingBox", "MeshBoundingBox", center, extent)
    dummy(info, "IntersectBox", "Hitbox0", center, extent)
    dummy(info, "Dummy", "hit_metal_0", center, extent)
    for x, y, z in hull.mounts:
        dummy(info, "Dummy", "turret_0", (x, z, -y))
    for ext, doc in [("cfg", root), ("ifo", info)]:
        ET.indent(doc)
        ET.ElementTree(doc).write(GRAPHICS / f"{hull.name}.{ext}", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", choices=["geometry", "render", "textures"])
    args = parser.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if args.only in (None, "textures"):
        bake()
    if args.only in (None, "geometry"):
        for name in NAMES:
            for lod in range(4):
                hull = Hull(name, lod)
                if lod == 0:
                    game_config(hull)
                export(hull)
    if args.only in (None, "render"):
        from render import render

        render(mesh_for)
