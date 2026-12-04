"""Run with python3 tests/test_median.py /path/to/fastrasterfilter."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from osgeo import gdal

gdal.UseExceptions()


def check_medians(binary):
    radius = 2
    rng = np.random.default_rng(42)
    elevations = rng.integers(0, 1000, size=(47, 59)).astype(np.float32)
    height, width = elevations.shape
    expected = np.empty_like(elevations)
    for y, x in np.ndindex(elevations.shape):
        window = elevations[
            max(0, y - radius) : y + radius + 1, max(0, x - radius) : x + radius + 1
        ]
        expected[y, x] = np.median(window)

    with tempfile.TemporaryDirectory() as directory:
        src = Path(directory) / "input.tif"
        dst = Path(directory) / "output.tif"
        ds = gdal.GetDriverByName("GTiff").Create(
            str(src), width, height, 1, gdal.GDT_Float32
        )
        ds.GetRasterBand(1).WriteArray(elevations)
        ds = None

        for window_size in (24, 64):
            subprocess.run(
                [
                    binary,
                    str(src),
                    "-o",
                    str(dst),
                    "-r",
                    str(radius),
                    "-w",
                    str(window_size),
                ],
                check=True,
                env={**os.environ, "OMP_NUM_THREADS": "1"},
            )
            result = gdal.Open(str(dst))
            np.testing.assert_array_equal(result.ReadAsArray(), expected)
            result = None


if __name__ == "__main__":
    check_medians(str(Path(sys.argv[1]).resolve()))
