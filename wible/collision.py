# SPDX-License-Identifier: GPL-3.0-or-later

"""Shared world-space collider bounds and triangle trees."""

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

_collider_cache = {}
_indices = {}
_contacts = {}


def clear():
    _collider_cache.clear()
    _indices.clear()
    _contacts.clear()


def forget(uid):
    _contacts.pop(uid, None)


def invalidate(obj):
    uid = obj.session_uid
    _collider_cache.pop(uid, None)
    for index in _indices.values():
        index[uid] = (obj, None)


def eligible(obj):
    return obj.type in COLLIDER_TYPES and not obj.wible.is_wire


def affected(uid, changed):
    return not changed.keys().isdisjoint(_contacts.get(uid, ()))


def contacts_changed(wire):
    uid = wire.session_uid
    previous = _contacts.get(uid)
    collider_objects(wire.wible, wire)
    return previous != _contacts[uid]


def reset_indices():
    _indices.clear()
    _collider_cache.clear()


def _collider_tree(obj, depsgraph):
    key = tuple(c for row in obj.matrix_world for c in row)
    cached = _collider_cache.get(obj.session_uid)
    if cached is not None and cached[0] == key:
        return cached[1]

    import numpy as np

    obj_eval = obj.evaluated_get(depsgraph)
    try:
        mesh = obj_eval.to_mesh()
    except RuntimeError:
        return None
    try:
        tree = None
        if mesh is not None and len(mesh.polygons):
            # Bulk copies instead of a Python loop per vertex: this runs again
            # every time a collider moves.
            count = len(mesh.vertices)
            co = np.empty(count * 3, dtype=np.float32)
            mesh.vertices.foreach_get("co", co)
            mw = np.array(obj_eval.matrix_world, dtype=np.float64)
            co = co.reshape(count, 3) @ mw[:3, :3].T + mw[:3, 3]
            mesh.calc_loop_triangles()
            tris = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
            mesh.loop_triangles.foreach_get("vertices", tris)
            tree = BVHTree.FromPolygons(co.tolist(), tris.reshape(-1, 3).tolist())
    finally:
        obj_eval.to_mesh_clear()
    _collider_cache[obj.session_uid] = (key, tree)
    return tree


COLLIDER_TYPES = {"MESH", "CURVE", "SURFACE", "META", "FONT"}


def _world_box(o):
    corners = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return (
        Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners))),
        Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners))),
    )


def _overlaps(a, b):
    lo, hi = a
    low, high = b
    return (lo.x <= high.x and low.x <= hi.x and lo.y <= high.y and low.y <= hi.y
            and lo.z <= high.z and low.z <= hi.z)



def collider_objects(settings, exclude):
    from . import build
    coll = settings.drape_collection
    scene = build.scene_of(exclude)
    layer = bpy.context.view_layer
    key = (scene.session_uid, layer.as_pointer(), coll.session_uid if coll else None)
    index = _indices.get(key)
    if index is None:
        objects = coll.all_objects if coll else scene.objects
        index = {o.session_uid: (o, None) for o in objects if eligible(o)}
        _indices[key] = index
    bounds = build.wire_bounds(exclude)
    out = []
    for uid, (obj, box) in index.items():
        if box is None:
            try:
                visible = obj.name in coll.all_objects if coll else obj.name in scene.objects
                box = _world_box(obj) if visible else False
            except ReferenceError:
                box = False
            index[uid] = (obj, box)
        if box and (bounds is None or _overlaps(bounds, box)):
            if coll or obj.visible_get(view_layer=layer):
                out.append(obj)
    _contacts[exclude.session_uid] = {o.session_uid for o in out}
    return out


def _make_nearest(trees):
    if not trees:
        return None

    def nearest(p):
        point = Vector(p)
        best = None
        for tree in trees:
            loc, normal, _index, dist = tree.find_nearest(point)
            if loc is not None and (best is None or dist < best[2]):
                best = (loc, normal, dist)
        if best is None:
            return None
        loc, normal, dist = best
        if dist <= 1e-6:
            return tuple(loc), tuple(normal)
        direction = (point - loc) / dist
        # Inside the mesh the offset runs straight against the face normal.
        # Anything else is outside, near an edge or corner: there the face
        # normal says nothing about which side the point is on, so push along
        # the offset instead and let the wire slide over the edge.
        if direction.dot(normal) < -0.9:
            return tuple(loc), tuple(normal)
        return tuple(loc), tuple(direction)

    return nearest


def _make_cast(trees):
    if not trees:
        return None

    def cast(start, end):
        a = Vector(start)
        direction = Vector(end) - a
        distance = direction.length
        if distance < 1e-9:
            return None
        direction /= distance
        best = None
        for tree in trees:
            loc, normal, _index, dist = tree.ray_cast(a, direction, distance)
            if loc is not None and (best is None or dist < best[2]):
                best = (loc, normal, dist)
        if best is None:
            return None
        loc, normal, _dist = best
        if normal.dot(direction) > 0.0:
            normal = -normal
        return tuple(loc), tuple(normal)

    return cast


def collision_funcs(obj, depsgraph=None, colliders=None):
    """(nearest, cast) for the wire's colliders, or (None, None)."""
    s = obj.wible
    if not s.drape:
        return None, None
    if depsgraph is None:
        depsgraph = bpy.context.evaluated_depsgraph_get()
    if colliders is None:
        colliders = collider_objects(s, obj)
    trees = [t for t in (_collider_tree(o, depsgraph) for o in colliders) if t is not None]
    if not trees:
        return None, None
    return _make_nearest(trees), _make_cast(trees)
