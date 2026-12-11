"""78.1: parametrik GLB generatori testlari."""
import json
import struct

import pytest

import model_gen


def _read_glb(path):
    data = open(path, "rb").read()
    assert data[:4] == b"glTF"
    version, total = struct.unpack("<II", data[4:12])
    assert version == 2 and total == len(data)
    json_len, json_type = struct.unpack("<II", data[12:20])
    assert json_type == 0x4E4F534A
    doc = json.loads(data[20:20 + json_len].decode("utf-8"))
    return doc


@pytest.mark.parametrize("kind", sorted(model_gen.BUILDERS))
def test_each_kind_writes_valid_glb(tmp_path, kind):
    out = tmp_path / f"{kind}.glb"
    result = model_gen.build_model(kind, str(out))
    assert result["success"] is True
    assert result["triangles"] > 0 and result["vertices"] > 0
    doc = _read_glb(out)
    assert doc["asset"]["version"] == "2.0"
    assert doc["meshes"][0]["primitives"][0]["attributes"]["POSITION"] == 0
    accessor = doc["accessors"][0]
    assert len(accessor["min"]) == 3 and accessor["max"][0] > accessor["min"][0]


def test_unknown_kind_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        model_gen.build_model("spaceship", str(tmp_path / "x.glb"))


def test_same_kind_is_deterministic(tmp_path):
    first = model_gen.build_model("vase", str(tmp_path / "a.glb"))
    second = model_gen.build_model("vase", str(tmp_path / "b.glb"))
    assert first["bytes"] == second["bytes"]
    assert open(tmp_path / "a.glb", "rb").read() == open(tmp_path / "b.glb", "rb").read()
