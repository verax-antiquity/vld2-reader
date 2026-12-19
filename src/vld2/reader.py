"""Layout, as observed in VL-500 files (VL Analyzer project, 2025):

  'KEYENCE VLANALYZER' header -> BMP thumbnail -> one zstd frame of .NET DataContract XML.

The XML is a dictionary of named values. Large arrays are base64 strings:
  Vertex       float32 x 8 per vertex: x y z, nx ny nz, 2 unused
  Index        int32 x 3 per triangle
  Intensities  float32 per vertex
  Radiuses     float32 per vertex (point footprint, mm)
  Statuses     uint8 per vertex (flag bits; meanings undocumented)
  Values0..5   16-bit PNG depth images, one per turntable view
Matrices (Intrinsic, Extrinsic, Alignments...) are Matrix4X4D elements <_m11>..<_m44>, row-vector
convention (translation in the 4th row).
"""
from __future__ import annotations

import base64
import io
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import zstandard

ZSTD_MAGIC = b"\x28\xb5\x2f\xfd"
_M = re.compile(r"<b:_m(\d)(\d)>([^<]+)<")


def matrix(xml: str) -> np.ndarray:
    """Parse one Matrix4X4D XML fragment into a 4x4 array."""
    out = np.zeros((4, 4))
    for i, j, v in _M.findall(xml):
        out[int(i) - 1, int(j) - 1] = float(v)
    return out


@dataclass
class Vld2:
    path: Path
    xml: str = field(repr=False)
    thumbnail: bytes = field(repr=False)

    # ---- generic access -------------------------------------------------
    def keys(self) -> list[str]:
        """All dictionary key names found in the project XML."""
        return sorted(set(re.findall(r"<a:Key[^>]*>([^<]+)</a:Key>", self.xml)))

    def raw(self, key: str) -> str | None:
        """Text of the first value stored under ``key`` (None if absent)."""
        m = re.search(r"<a:Key[^>]*>" + re.escape(key) + r"</a:Key>\s*<a:Value[^>]*>(.*?)</a:Value>",
                      self.xml, re.S)
        return m.group(1) if m else None

    def blob(self, key: str) -> bytes | None:
        m = re.search(r"<a:Key[^>]*>" + re.escape(key) + r"</a:Key>\s*<a:Value[^>]*>([^<]+)<", self.xml)
        return base64.b64decode(m.group(1)) if m else None

    # ---- mesh -----------------------------------------------------------
    def _vertex(self) -> np.ndarray:
        return np.frombuffer(self.blob("Vertex"), "<f4").reshape(-1, 8)

    @property
    def vertices(self) -> np.ndarray:
        """(n, 3) float64, mm."""
        return self._vertex()[:, :3].astype(float)

    @property
    def normals(self) -> np.ndarray:
        return self._vertex()[:, 3:6].astype(float)

    @property
    def faces(self) -> np.ndarray:
        """(m, 3) int32 vertex indices."""
        return np.frombuffer(self.blob("Index"), "<i4").reshape(-1, 3)

    def _per_vertex(self, key, dtype):
        b = self.blob(key)
        return None if b is None else np.frombuffer(b, dtype)

    @property
    def intensities(self):
        return self._per_vertex("Intensities", "<f4")

    @property
    def radii(self):
        return self._per_vertex("Radiuses", "<f4")

    @property
    def statuses(self):
        return self._per_vertex("Statuses", "u1")

    # ---- capture geometry -----------------------------------------------
    @property
    def intrinsic(self) -> np.ndarray | None:
        r = self.raw("Intrinsic")
        return None if r is None else matrix(r)

    @property
    def alignments(self) -> list[np.ndarray]:
        """Per-view 4x4 alignment matrices (row-vector convention)."""
        r = self.raw("Alignments")
        if r is None:
            return []
        return [matrix(m) for m in re.findall(r"<b:Matrix4X4D[^>]*>(.*?)</b:Matrix4X4D>", r, re.S)]

    def depth_images(self) -> list[np.ndarray]:
        """The per-view 16-bit depth images (needs Pillow)."""
        from PIL import Image
        out, j = [], 0
        while (b := self.blob(f"Values{j}")) is not None:
            out.append(np.array(Image.open(io.BytesIO(b))))
            j += 1
        return out

    # ---- export ---------------------------------------------------------
    def to_stl(self, path) -> None:
        """Write the fused mesh as binary STL."""
        V, F = self.vertices.astype("<f4"), self.faces
        t = V[F]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)
        rec = np.zeros(len(F), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
        rec["n"], rec["v"] = n, t
        with open(path, "wb") as f:
            f.write(b"vld2-reader".ljust(80, b" "))
            f.write(np.uint32(len(F)).tobytes())
            f.write(rec.tobytes())


def load(path) -> Vld2:
    """Read a .vld2 file."""
    path = Path(path)
    b = path.read_bytes()
    i = b.find(ZSTD_MAGIC)
    if i < 0:
        raise ValueError(f"{path}: no zstd frame found; not a .vld2 file?")
    j = b.find(b"BM")
    thumb = b[j:i] if 0 <= j < i else b""
    xml = zstandard.ZstdDecompressor().decompressobj().decompress(b[i:]).decode("utf-8", "replace")
    return Vld2(path=path, xml=xml, thumbnail=thumb)
