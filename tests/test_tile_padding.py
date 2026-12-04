"""Run with python3 tests/test_tile_padding.py /path/to/fastrasterfilter."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from osgeo import gdal


def check_tiles(binary):
    gdal.UseExceptions()
    with tempfile.TemporaryDirectory() as directory:
        src = Path(directory) / "input.tif"
        dst = Path(directory) / "output.tif"
        for width, height in ((32, 24), (29, 19), (7, 29), (29, 7)):
            rng = np.random.default_rng(42)
            grid = rng.integers(0, 1000, size=(height, width)).astype(np.float32)
            ds = gdal.GetDriverByName("GTiff").Create(
                str(src), width, height, 1, gdal.GDT_Float32
            )
            ds.GetRasterBand(1).WriteArray(grid)
            ds = None

            for radius in (9, 2, 0):
                subprocess.run(
                    [binary, str(src), "-o", str(dst), "-w", "8", "-r", str(radius)],
                    check=True,
                    env={**os.environ, "OMP_NUM_THREADS": "2"},
                )
                expected = np.empty_like(grid)
                for y, x in np.ndindex(grid.shape):
                    expected[y, x] = np.median(
                        grid[max(0, y-radius):y+radius+1, max(0, x-radius):x+radius+1]
                    )
                result = gdal.Open(str(dst))
                np.testing.assert_array_equal(result.ReadAsArray(), expected)
                result = None


if __name__ == "__main__":
    check_tiles(str(Path(sys.argv[1]).resolve()))
