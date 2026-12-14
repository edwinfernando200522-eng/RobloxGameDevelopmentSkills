import bpy, os, math
from mathutils import Vector
from pathlib import Path

root = Path(os.getcwd()) / "outputs" / "Fighters_v4"
for name in ("Fire", "Air", "Water", "Ground"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = 60
    bpy.ops.import_scene.gltf(
        filepath=str(root / (name + ".glb")), bone_heuristic="BLENDER"
    )
    arms = [x for x in s.objects if x.type == "ARMATURE"]
    print(
        "CHECK",
        name,
        len(arms),
        len(bpy.data.actions),
        [(a.name, len(a.data.bones)) for a in arms],
        flush=True,
    )
    print([(a.name, list(a.frame_range)) for a in bpy.data.actions], flush=True)
    assert len(arms) == 1 and len(bpy.data.actions) == 15
    arm = arms[0]
    points = [
        (o.matrix_world @ v.co).z
        for o in s.objects
        if o.name.endswith("_Geo")
        for v in o.data.vertices
    ]
    print("HEIGHT", name, max(points) - min(points), flush=True)
    assert abs(max(points) - min(points) - 9.97957848) < 0.0001
    import json

    markers = json.loads((root / "Studio" / "Events.json").read_text())
    for a in bpy.data.actions:
        a.use_fake_user = True
        assert abs(a.frame_range[1] - markers[a.name]["duration"] * 60) < 0.01
        for event in markers[a.name]["events"]:
            marker = a.pose_markers.new(event["name"] + " / " + event["value"])
            marker.frame = round(event["time"] * 60)
            if a.name == "CastBoth":
                s.timeline_markers.new(marker.name, frame=marker.frame)
    for track in arm.animation_data.nla_tracks:
        track.mute = True
    arm.animation_data.action = next(
        a for a in bpy.data.actions if a.name == "CastBoth"
    )
    s.frame_start = 0
    s.frame_end = 69
    s.frame_set(0)
    for im in bpy.data.images:
        if im.type == "IMAGE" and not im.packed_file:
            im.pack()
    for x in s.objects:
        if x.name.endswith("_Geo"):
            assert any(m.type == "ARMATURE" for m in x.modifiers)
    assert len([x for x in s.objects if x.name.endswith("_Geo")]) == 15
    s.world = bpy.data.worlds.new("Slate")
    s.world.use_nodes = True
    s.world.node_tree.nodes.get("Background").inputs[0].default_value = (
        0.12,
        0.14,
        0.20,
        1,
    )

    def aim(o, target):
        o.rotation_euler = (
            (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
        )

    for loc, en, size, col in [
        ((-3, -5, 5), 500, 5, (1, 0.93, 0.9)),
        ((4, -4, 2), 345, 4, (0.72, 0.82, 1)),
        ((2, 2, 4), 750, 3, (1, 0.9, 0.8)),
    ]:
        bpy.ops.object.light_add(type="AREA", location=tuple(2 * x for x in loc))
        l = bpy.context.object
        l.data.energy = 4 * en
        l.data.shape = "DISK"
        l.data.size = 2 * size
        l.data.color = col
        aim(l, (0, 0, 0))
    bpy.ops.object.camera_add(location=(15, -20, 4))
    s.camera = bpy.context.object
    s.camera.data.type = "ORTHO"
    s.camera.data.ortho_scale = 11.25
    aim(s.camera, (0, 0, -1))
    s.render.engine = "CYCLES"
    s.cycles.samples = 4
    s.cycles.max_bounces = 2
    s.cycles.use_denoising = True
    s.render.resolution_x = 500
    s.render.resolution_y = 820
    s.render.resolution_percentage = 100
    s.view_settings.view_transform = "Standard"
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    for screen in bpy.data.screens:
        for ar in screen.areas:
            if ar.type == "VIEW_3D":
                ar.spaces.active.region_3d.view_distance = 14
                ar.spaces.active.overlay.show_overlays = False
                ar.spaces.active.shading.color_type = "TEXTURE"
    bpy.ops.wm.save_as_mainfile(filepath=str(root / (name + ".blend")), compress=True)
    if False:
        s.render.filepath = str(Path.cwd() / "work" / "BlenderFire.png")
        bpy.ops.render.render(write_still=True)
