"""Read Keyence VL-series .vld2 scan project files.

Independent, unofficial reader written from inspecting the file layout. Not affiliated with
or endorsed by KEYENCE CORPORATION. "Keyence" and "VL Analyzer" are their trademarks.
"""
from .reader import Vld2, load, matrix

__all__ = ["Vld2", "load", "matrix"]
__version__ = "0.1.0"
