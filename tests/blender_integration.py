# SPDX-License-Identifier: GPL-3.0-or-later

"""Run with blender -b --factory-startup --python-exit-code 1 --python tests/blender_integration.py."""

from pathlib import Path
import sys
import time
import unittest

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wible import build, collision, history, live, register, unregister

ctx = bpy.context


class WireTests(unittest.TestCase):
    def setUp(self):
        self.cube = bpy.data.objects["Cube"]
        self.cube.location.x = 0
        self.cube.scale = (0.35, 0.35, 0.98)
        ctx.view_layer.update()
        settings = ctx.scene.wible.defaults
        settings.physics = False
        settings.gravity = settings.drape = True
        self.wire = build.create_wire(ctx, [(-2, 0, 1), (2, 0, 1)], settings)
        ctx.view_layer.update()

    def tearDown(self):
        for obj in list(ctx.scene.objects):
            if obj.wible.is_wire or build.HANDLE_KEY in obj or obj.name.startswith("Far"):
                bpy.data.objects.remove(obj)
        if "Cube" not in bpy.data.objects:
            bpy.ops.mesh.primitive_cube_add()
        live.clear()

    def low(self):
        return min(p[2] for p in build.shown_points(self.wire))

    def move(self, x):
        self.cube.location.x = x
        ctx.view_layer.update()

    def test_departure(self):
        self.assertGreater(self.low(), 0)
        self.move(100)
        self.assertLess(self.low(), 0)

    def test_return(self):
        self.move(100)
        self.move(0)
        self.assertGreater(self.low(), 0)

    def test_delete(self):
        bpy.data.objects.remove(self.cube)
        ctx.view_layer.update()
        self.assertLess(self.low(), 0)

    def test_visibility(self):
        self.cube.hide_set(True)
        ctx.view_layer.update()
        self.assertLess(self.low(), 0)
        self.cube.hide_set(False)
        ctx.view_layer.update()
        self.assertGreater(self.low(), 0)

    def test_thin_support(self):
        self.move(100)
        before = len(build.shown_points(self.wire))
        self.cube.scale.x = 0.015
        self.move(0)
        self.assertGreater(len(build.shown_points(self.wire)), before)

    def test_rename(self):
        points = build.shown_points(self.wire)
        self.wire.name = "Renamed"
        self.assertEqual(points, build.shown_points(self.wire))

    def test_live(self):
        self.wire.wible.physics = True
        live.settle_at_rest(self.wire)
        self.move(100)
        self.assertIsNotNone(live.current_points(self.wire))
        live._tick()
        self.assertIn(self.wire.session_uid, live._states)

    def test_collection(self):
        group = bpy.data.collections.new("Supports")
        ctx.scene.collection.children.link(group)
        try:
            self.wire.wible.drape_collection = group
            ctx.view_layer.update()
            self.assertLess(self.low(), 0)
            group.objects.link(self.cube)
            ctx.view_layer.update()
            self.assertGreater(self.low(), 0)
            group.objects.unlink(self.cube)
            ctx.view_layer.update()
            self.assertLess(self.low(), 0)
        finally:
            bpy.data.collections.remove(group)

    def test_history(self):
        history._tick()
        history._tick()
        self.assertTrue(history.load(self.wire).current)
        self.assertFalse(history._dirty)

    def convert(self):
        bpy.ops.object.select_all(action="DESELECT")
        self.wire.select_set(True)
        ctx.view_layer.objects.active = self.wire
        bpy.ops.wible.accept_mesh()
        return ctx.object

    def test_properties(self):
        self.wire["example"] = 123
        self.assertEqual(self.convert()["example"], 123)

    def test_modifiers(self):
        self.wire.modifiers.new("Test", "MIRROR").use_axis[2] = True
        self.assertTrue(self.convert().modifiers["Test"].use_axis[2])
        bpy.ops.wible.edit_wire()
        self.assertIn("Test", ctx.object.modifiers)

    def test_reference(self):
        constraint = self.cube.constraints.new("COPY_LOCATION")
        constraint.influence = 0
        constraint.target = self.wire
        try:
            self.assertEqual(self.convert(), constraint.target)
        finally:
            self.cube.constraints.remove(constraint)

    def test_animation(self):
        self.wire.keyframe_insert(data_path="location", frame=1)
        self.assertEqual(self.convert().type, "CURVE")

    def test_bounds(self):
        for i in range(1000):
            obj = bpy.data.objects.new("Far", self.cube.data)
            obj.location.x = 100 + i
            ctx.scene.collection.objects.link(obj)
        ctx.view_layer.update()
        def query():
            return collision.collider_objects(self.wire.wible, self.wire)
        self.assertEqual(query(), [self.cube])
        start = time.perf_counter()
        for _ in range(20):
            query()
        print("Warm search (ms)", (time.perf_counter() - start) * 50)
        self.move(100)
        self.assertFalse(query())


if __name__ == "__main__":
    register()
    try:
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(WireTests))
        if not result.wasSuccessful():
            raise RuntimeError("Integration tests failed")
    finally:
        unregister()
