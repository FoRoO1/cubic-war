"""War of the Heroes level builder for Unreal Engine 5.

Run it inside the editor: Tools > Execute Python Script, then pick this file.
It imports the models next to it, then builds /Game/WarOfTheHeroes/Maps/Basin.
Running it again reuses imported models and rebuilds the map.
Every optional step is guarded, so one failure is reported and the rest continues.
"""
import glob
import json
import os
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = "/Game/WarOfTheHeroes"
MAP = ROOT + "/Maps/Basin"
problems = []


def step(name, fn, *args):
    try:
        return fn(*args)
    except Exception as e:  # report and carry on
        problems.append("%s: %s" % (name, e))
        unreal.log_warning("War of the Heroes: %s failed: %s" % (name, e))
        return None


actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
assets = unreal.EditorAssetLibrary
data = json.load(open(os.path.join(HERE, "game_data.json"), encoding="utf-8"))


# ---- import -----------------------------------------------------------------
def find_mesh(name):
    folder = "%s/Art/%s" % (ROOT, name)
    if not assets.does_directory_exist(folder):
        return None
    for path in assets.list_assets(folder, recursive=True):
        obj = assets.load_asset(path)
        if isinstance(obj, unreal.StaticMesh):
            return obj
    return None


def import_all():
    todo = []
    for f in sorted(glob.glob(os.path.join(HERE, "Art", "*.glb"))):
        name = os.path.splitext(os.path.basename(f))[0]
        if find_mesh(name):
            continue
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", f)
        t.set_editor_property("destination_path", "%s/Art/%s" % (ROOT, name))
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("save", True)
        todo.append(t)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    with unreal.ScopedSlowTask(max(1, len(todo)), "Importing War of the Heroes models") as bar:
        bar.make_dialog(True)
        for t in todo:
            if bar.should_cancel():
                raise RuntimeError("cancelled")
            bar.enter_progress_frame(1)
            tools.import_asset_tasks([t])


step("import", import_all)
names = [os.path.splitext(os.path.basename(f))[0] for f in glob.glob(os.path.join(HERE, "Art", "*.glb"))]
MESH = {n: find_mesh(n) for n in names}
for n, m in MESH.items():
    if not m:
        problems.append("no mesh came out of %s.glb" % n)


# ---- axes: a marker centred at (1, 2, 3) m shows how this engine converts glTF ----
def read_axes():
    b = MESH["SM_Axis"].get_bounding_box()
    c = [(b.min.x + b.max.x) / 2, (b.min.y + b.max.y) / 2, (b.min.z + b.max.z) / 2]
    out = []
    for v in c:
        src = min(range(3), key=lambda i: abs(abs(v) / (i + 1) - 100))
        out.append((src, v / (src + 1)))
    if sorted(s for s, _ in out) != [0, 1, 2]:
        raise RuntimeError("unexpected marker position %s" % c)
    return out


AXES = step("axes", read_axes) or [(0, 100.0), (2, 100.0), (1, 100.0)]


def pos(x, y, z, up=0.0):
    p = (x, y + up, z)
    return unreal.Vector(*[p[i] * k for i, k in AXES])


# ---- mesh settings ------------------------------------------------------------
def solid(name):  # walk on and hide behind the exact shape
    m = MESH.get(name)
    if m:
        m.get_editor_property("body_setup").set_editor_property(
            "collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        assets.save_loaded_asset(m)


for n in ("SM_Terrain", "SM_Structures", "SM_TreeTrunk", "SM_Rock0", "SM_Rock1", "SM_Rock2"):
    step("collision " + n, solid, n)

# ---- new map ------------------------------------------------------------------
if assets.does_asset_exist(MAP):
    levels.load_level(MAP)
    for a in actors.get_all_level_actors():
        if a.actor_has_tag("WarOfTheHeroes"):
            actors.destroy_actor(a)
else:
    levels.new_level(MAP)


def spawn(cls, loc=None, rot=None, label=None, folder="WarOfTheHeroes"):
    a = actors.spawn_actor_from_class(cls, loc or unreal.Vector(0, 0, 0), rot or unreal.Rotator(0, 0, 0))
    a.set_editor_property("tags", ["WarOfTheHeroes"])
    if label:
        a.set_actor_label(label)
    a.set_folder_path(folder)
    return a


def mesh_actor(name, loc=None, yaw=0.0, scale=1.0, label=None, folder="WarOfTheHeroes", collide=True):
    m = MESH.get(name)
    if not m:
        return None
    a = spawn(unreal.StaticMeshActor, loc, unreal.Rotator(roll=0, pitch=0, yaw=yaw), label or name, folder)
    c = a.static_mesh_component
    c.set_static_mesh(m)
    a.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    if not collide:
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    return a


for n in ("SM_Terrain", "SM_Structures"):
    step(n, mesh_actor, n)
step("water", lambda: mesh_actor("SM_Water", collide=False))


def scatter():
    for i, (k, x, y, z, yaw, s) in enumerate(data["rocks"]):
        mesh_actor("SM_Rock%d" % k, pos(x, y, z), yaw, s, "Rock_%d" % i, "WarOfTheHeroes/Rocks")
    for i, (x, y, z, yaw, s) in enumerate(data["trees"]):
        mesh_actor("SM_TreeTrunk", pos(x, y, z), yaw, s, "Tree_%d" % i, "WarOfTheHeroes/Trees")
        mesh_actor("SM_TreeLeaves", pos(x, y, z), yaw, s, "Leaves_%d" % i, "WarOfTheHeroes/Trees", False)


step("rocks and trees", scatter)


def grass():
    a = spawn(unreal.Actor, label="Grass")
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    root = sub.k2_gather_subobject_data_for_instance(a)[0]
    params = unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.HierarchicalInstancedStaticMeshComponent)
    handle, why = sub.add_new_subobject(params)
    comp = lib.get_object(lib.get_data(handle))
    if not comp:
        raise RuntimeError(why)
    comp.set_static_mesh(MESH["SM_Grass"])
    comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    comp.set_editor_property("cast_shadow", False)
    comp.set_cull_distances(6000, 9000)
    T = [unreal.Transform(location=pos(x, y, z), rotation=unreal.Rotator(roll=0, pitch=0, yaw=yaw),
                          scale=unreal.Vector(s, s, s)) for x, y, z, yaw, s in data["grass"]]
    comp.add_instances(T, False, True)


step("grass", grass)


# ---- light and air --------------------------------------------------------------
def light():
    s = spawn(unreal.DirectionalLight, rot=unreal.Rotator(roll=0, pitch=-24, yaw=38), label="Sun", folder="WarOfTheHeroes/Light")
    c = s.get_component_by_class(unreal.DirectionalLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property("intensity", 9.0)
    c.set_editor_property("atmosphere_sun_light", True)
    c.set_editor_property("light_source_angle", 0.6)
    spawn(unreal.SkyAtmosphere, label="Atmosphere", folder="WarOfTheHeroes/Light")
    spawn(unreal.VolumetricCloud, label="Clouds", folder="WarOfTheHeroes/Light")
    k = spawn(unreal.SkyLight, label="Sky light", folder="WarOfTheHeroes/Light").get_component_by_class(unreal.SkyLightComponent)
    k.set_mobility(unreal.ComponentMobility.MOVABLE)
    k.set_editor_property("real_time_capture", True)


def fog():
    f = spawn(unreal.ExponentialHeightFog, label="Salt haze", folder="WarOfTheHeroes/Light")
    c = f.get_component_by_class(unreal.ExponentialHeightFogComponent)
    c.set_editor_property("fog_density", 0.012)
    c.set_volumetric_fog(True)


def post():
    v = spawn(unreal.PostProcessVolume, label="Look", folder="WarOfTheHeroes/Light")
    v.set_editor_property("unbound", True)
    s = v.get_editor_property("settings")
    for k, val in (("auto_exposure_min_brightness", 0.6), ("auto_exposure_max_brightness", 2.5), ("vignette_intensity", 0.35), ("film_grain_intensity", 0.12)):
        s.set_editor_property("override_" + k, True)
        s.set_editor_property(k, val)
    v.set_editor_property("settings", s)


step("light", light)
step("fog", fog)
step("camera look", post)


# ---- play set-up ----------------------------------------------------------------
def look_at(a, b):
    return unreal.MathLibrary.find_look_at_rotation(a, b).yaw


centre = pos(25, 1.6, 0)
for i, (n, x, y, z) in enumerate(data["inserts"]):
    for j in range(2):  # two starts at each point, for co-op
        p = pos(x + j * 1.5, y, z, 1.1)
        step("start " + n, lambda: spawn(unreal.PlayerStart, p, unreal.Rotator(roll=0, pitch=0, yaw=look_at(p, centre)), "Start_%s_%d" % (n.replace(" ", ""), j), "WarOfTheHeroes/Starts"))


def pvp():
    for a in data["arenas"]:
        c = pos(*a["centre"])
        for t, s in enumerate(a["spawns"]):
            for j in range(4):
                p = pos(s[0], s[1], s[2] + (j - 1.5) * 1.6, 1.1)
                q = spawn(unreal.PlayerStart, p, unreal.Rotator(roll=0, pitch=0, yaw=look_at(p, c)), "PvP_%s_%s_%d" % (a["name"].replace(" ", ""), "AB"[t], j), "WarOfTheHeroes/PvP")
                q.set_editor_property("player_start_tag", "PvP_" + "AB"[t])


step("PvP starts", pvp)


def armoury():  # every weapon laid out in the processing hall
    r = next(q for q in data["rooms"] if q[0] == "processing hall")
    for i, g in enumerate(data["guns"]):
        mesh_actor(g["mesh"], pos(r[1] + 2 + (i % 6) * 0.7, r[2] + 1.0, r[3] - 1 + (i // 6) * 1.1), 0, 1, g["name"], "WarOfTheHeroes/Weapons", False)
    mesh_actor("SM_Soldier_Guard", pos(-58, 0.75, 1.5), 90, 1, "Harbour Guard", "WarOfTheHeroes/Soldiers")
    mesh_actor("SM_Soldier_Tarn", pos(-54, 0.75, 3), 90, 1, "Tarn Company", "WarOfTheHeroes/Soldiers")


step("weapons and soldiers", armoury)


def navmesh():
    v = spawn(unreal.NavMeshBoundsVolume, pos(0, 10, 0), label="AI area")
    v.set_actor_scale3d(unreal.Vector(220, 220, 30))


step("AI navigation", navmesh)


def game_mode():  # use the First Person template's character if the project has it
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    hits = [a for a in reg.get_assets_by_path("/Game", recursive=True) if "GameMode" in str(a.asset_name)]
    hits.sort(key=lambda a: ("Shooter" not in str(a.asset_name), "FirstPerson" not in str(a.asset_name)))
    if not hits:
        raise RuntimeError("no first-person game mode in this project; make the project from the First Person template")
    cls = assets.load_blueprint_class(str(hits[0].package_name))
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    world.get_world_settings().set_editor_property("default_game_mode", cls)
    unreal.log("War of the Heroes: using game mode %s" % hits[0].asset_name)


step("player", game_mode)
step("save", levels.save_current_level)

if problems:
    msg = "Built, but these steps need attention:\n\n- " + "\n- ".join(problems)
else:
    msg = "War of the Heroes is built. Press Play to walk around."
unreal.log(msg)
unreal.EditorDialog.show_message("War of the Heroes", msg, unreal.AppMsgType.OK)
