# vld2-reader

Read Keyence VL-series 3D scanner project files (`.vld2`) in Python: the fused mesh, per-point
intensity / footprint / status flags, camera intrinsics, per-view alignments and the raw per-view
depth images.

> Unofficial and independent. Not affiliated with or endorsed by KEYENCE CORPORATION.
> "Keyence" and "VL Analyzer" are trademarks of their owner. The format was worked out by
> inspecting files; it may differ between software versions. Only VL-500 files have been tested.

## Install

```bash
pip install git+https://github.com/verax-antiquity/vld2-reader
```

`pip install "vld2-reader[images] @ git+https://github.com/verax-antiquity/vld2-reader"` adds Pillow
for the depth images.

## Use

```python
import vld2
d = vld2.load("UC5408A-lo.vld2")
d.vertices, d.faces          # mesh, mm
d.intensities, d.radii, d.statuses
d.intrinsic, d.alignments    # 4x4 matrices, row-vector convention
d.depth_images()             # list of 16-bit arrays, one per turntable view
d.to_stl("out.stl")
d.keys(); d.raw("Extrinsic") # anything else in the project
```

Command line:

```bash
vld2 UC5408A-lo.vld2 --stl UC5408A-lo.stl
```

## File layout

A `KEYENCE VLANALYZER` header, a BMP thumbnail, then one zstd frame holding .NET DataContract XML.
Arrays are base64 strings in that XML; see `src/vld2/reader.py` for the details known so far.

## Status

0.1: mesh, per-vertex attributes, matrices, depth images. Checked: on Petrie Museum (UCL) VL-500
files the mesh matches the published STL vertex for vertex. The meanings of the status flag bits
and the depth-image scale are not documented.
