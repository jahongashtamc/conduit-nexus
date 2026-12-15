"""Pipeline (vazifa zanjiri) testlari — DB qatlamini tekshiradi."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pipeline


class PipelineTest(unittest.TestCase):
    def setUp(self):
        pipeline.init_pipeline_db()

    def test_create_and_get(self):
        pipe = pipeline.create_pipeline(
            [
                {"agent": "scout", "prompt": "sahifani tekshir"},
                {"agent": "painter", "prompt": "tekstura chiz"},
            ],
            name="test zanjir",
        )
        got = pipeline.get_pipeline(pipe["pipeline_id"])
        self.assertIsNotNone(got)
        self.assertEqual(got["status"], "running")
        self.assertEqual(len(got["steps"]), 2)
        self.assertEqual(got["steps"][0]["agent"], "scout")

    def test_validation_rejects_empty(self):
        with self.assertRaises(ValueError):
            pipeline.create_pipeline([])

    def test_validation_rejects_missing_fields(self):
        with self.assertRaises(ValueError):
            pipeline.create_pipeline([{"agent": "scout"}])

    def test_list_includes_newest(self):
        pipeline.create_pipeline([{"agent": "scout", "prompt": "a"}], name="bir")
        items = pipeline.list_pipelines()
        self.assertTrue(any(p["name"] == "bir" for p in items))

    def test_update_status(self):
        pipe = pipeline.create_pipeline([{"agent": "scout", "prompt": "a"}])
        pipeline._update(pipe["pipeline_id"], status="completed")
        self.assertEqual(pipeline.get_pipeline(pipe["pipeline_id"])["status"], "completed")


if __name__ == "__main__":
    unittest.main()


class PipelineUpdateGuardTest(unittest.TestCase):
    def test_update_rejects_unknown_column(self):
        pipe = pipeline.create_pipeline([{"agent": "scout", "prompt": "a"}])
        with self.assertRaises(ValueError):
            pipeline._update(pipe["pipeline_id"], evil_column="x")
        # Ustun nomi orqali injection urinishi ham rad etiladi.
        with self.assertRaises(ValueError):
            pipeline._update(pipe["pipeline_id"], **{"status = 'x'; --": 1})

    def test_update_accepts_known_columns(self):
        pipe = pipeline.create_pipeline([{"agent": "scout", "prompt": "a"}])
        pipeline._update(pipe["pipeline_id"], status="completed", task_ids="[]")
        got = pipeline.get_pipeline(pipe["pipeline_id"])
        self.assertEqual(got["status"], "completed")

    def test_stabilize_artifacts_survives_copy_failure(self):
        """Nusxa olinmasa ham funksiya yiqilmaydi va asl yo'lni qaytaradi.

        Regressiya (2026-12-15): `LOGGER` modulda e'lon qilinmagan edi — `OSError`
        bo'lsa `except` ichida `NameError` chiqib, butun nusxa bosqichi yiqilardi.
        """
        from unittest import mock

        source = os.path.abspath(__file__)
        with mock.patch.object(pipeline.shutil, "copyfile", side_effect=OSError("disk to'la")):
            out = pipeline.stabilize_artifacts("test_pid_copy_fail", [source])
        self.assertEqual(out, [source])


class PipelineArtifactTest(unittest.TestCase):
    def test_stabilize_artifacts_copies_and_numbers(self):
        """Ikki fayl ketma-ket nusxalanadi: 01_, 02_ prefikslari bilan."""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            first = os.path.join(tmp, "a.txt")
            second = os.path.join(tmp, "b.txt")
            for path in (first, second):
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write("x")
            out = pipeline.stabilize_artifacts("test_pid_numbering", [first, second])
            self.assertEqual(len(out), 2)
            self.assertTrue(os.path.isfile(out[0]) and os.path.isfile(out[1]))
            self.assertNotEqual(out[0], out[1])
            self.assertTrue(os.path.basename(out[0]).startswith("01_"))
            self.assertTrue(os.path.basename(out[1]).startswith("02_"))
