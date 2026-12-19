"""Command line: python -m vld2 FILE.vld2 [--stl OUT.stl] [--keys]"""
import argparse

from . import load


def main(argv=None):
    p = argparse.ArgumentParser(prog="vld2", description=__doc__)
    p.add_argument("file")
    p.add_argument("--stl", help="write the fused mesh to this STL file")
    p.add_argument("--keys", action="store_true", help="list stored key names")
    a = p.parse_args(argv)
    d = load(a.file)
    print(f"{d.path.name}: {len(d.vertices)} vertices, {len(d.faces)} triangles, "
          f"{len(d.alignments)} view alignments, {len(d.xml)/1e6:.1f} MB XML")
    if a.keys:
        print("\n".join(d.keys()))
    if a.stl:
        d.to_stl(a.stl)
        print("wrote", a.stl)


if __name__ == "__main__":
    main()
