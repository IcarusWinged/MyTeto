"""Read the embedded preview image out of a .vrm (read-only; the model file is never modified)."""
from __future__ import annotations

import json
import struct
from pathlib import Path

MAX_JSON = 20_000_000


def read_thumbnail(vrm_path: Path) -> bytes | None:
    """PNG/JPEG bytes of the model's own thumbnail (VRM 0.x meta.texture / VRM 1.0 meta.thumbnailImage), or None."""
    try:
        with open(vrm_path, "rb") as f:
            magic, _version, _length = struct.unpack("<4sII", f.read(12))
            if magic != b"glTF":
                return None
            json_len, chunk = struct.unpack("<I4s", f.read(8))
            if chunk != b"JSON" or json_len > MAX_JSON:
                return None
            doc = json.loads(f.read(json_len))
            bin_len, chunk = struct.unpack("<I4s", f.read(8))
            bin_start = f.tell()
            ext = doc.get("extensions", {})
            meta = (ext.get("VRM") or {}).get("meta") or (ext.get("VRMC_vrm") or {}).get("meta") or {}
            if "texture" in meta:                                   # VRM 0.x: texture index
                image_index = doc["textures"][meta["texture"]]["source"]
            elif "thumbnailImage" in meta:                          # VRM 1.0: image index
                image_index = meta["thumbnailImage"]
            else:
                return None
            view = doc["bufferViews"][doc["images"][image_index]["bufferView"]]
            f.seek(bin_start + view.get("byteOffset", 0))
            return f.read(view["byteLength"])
    except (OSError, ValueError, KeyError, IndexError, struct.error):
        return None
