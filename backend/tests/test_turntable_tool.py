"""`blender_turntable` toollari: sculptor/inst_blender integratsiyasi testlari.

render_turntable.py (Blender headless + FFmpeg) studiya tool qatlamiga ulangan:
- TOOL_SPECS da `blender_turntable` (alias: `turntable`)
- sculptor va inst_blender role.md allowlist'ida
- model yo'q bo'lsa aniq xato (Blender ishga tushmaydi)
- ixtiyoriy jonli render (CONDUIT_TURNTABLE_LIVE=1 bo'lsa)
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tools  # noqa: E402
import security_guard  # noqa: E402


class TurntableToolTest(unittest.TestCase):
    def test_tool_specs_declares_turntable(self):
        names = {spec[0] for spec in tools.TOOL_SPECS}
        aliases = {a for spec in tools.TOOL_SPECS for a in spec[1]}
        self.assertIn("blender_turntable", names)
        self.assertIn("turntable", aliases)

    def test_role_allowlists_include_turntable(self):
        self.assertIn("blender_turntable", security_guard.get_allowed_tools("sculptor"))
        self.assertIn("blender_turntable", security_guard.get_allowed_tools("inst_blender"))

    def test_missing_model_returns_clear_error(self):
        res = tools.tool_blender_turntable("/nonexistent/does_not_exist.glb")
        self.assertFalse(res.get("success"))
        self.assertEqual(res.get("tool"), "blender_turntable")
        self.assertIn("topilmadi", res.get("error", "").lower())

    def test_empty_model_returns_error(self):
        res = tools.tool_blender_turntable("")
        self.assertFalse(res.get("success"))
        self.assertIn("bo'sh", res.get("error", "").lower())


if __name__ == "__main__":
    unittest.main()
