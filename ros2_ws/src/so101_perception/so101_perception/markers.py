import sys
from pathlib import Path

import cv2
import numpy as np

DICTIONARY = cv2.aruco.DICT_4X4_50
CUBE_ID = 7
BOX_ID = 3
CUBE_PLATE_M = 0.046
BOX_PLATE_M = 0.055
MARKER_PIXELS = 160
MARGIN_PIXELS = MARKER_PIXELS // 6
PLATES = {"cube_marker": CUBE_ID, "box_marker": BOX_ID}


def marker_image(marker_id: int) -> np.ndarray:
    marker = cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(DICTIONARY), marker_id, MARKER_PIXELS)
    return cv2.copyMakeBorder(marker, *(MARGIN_PIXELS,) * 4, cv2.BORDER_CONSTANT, value=255)


def write_plates(folder: Path) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    paths = [folder / f"{name}.png" for name in PLATES]
    for path, marker_id in zip(paths, PLATES.values()):
        cv2.imwrite(str(path), marker_image(marker_id))
    return paths


def main(argv=None):
    arguments = sys.argv[1:] if argv is None else argv
    for path in write_plates(Path(arguments[0] if arguments else "markers")):
        print(path)


if __name__ == "__main__":
    main()
