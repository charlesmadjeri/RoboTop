import sys
from pathlib import Path

import cv2
import numpy as np

DICTIONARY = cv2.aruco.DICT_4X4_50
REFERENCE_ID = 0
TABLE_IDS = (1, 2, 3)
TAG_IDS = (REFERENCE_ID, *TABLE_IDS)
TAG_SIDE_M = 0.08
MARKER_PIXELS = 160
MARGIN_PIXELS = MARKER_PIXELS // 6
PLATE_SIDE_M = TAG_SIDE_M * (MARKER_PIXELS + 2 * MARGIN_PIXELS) / MARKER_PIXELS


def marker_image(marker_id: int) -> np.ndarray:
    marker = cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(DICTIONARY), marker_id, MARKER_PIXELS)
    return cv2.copyMakeBorder(marker, *(MARGIN_PIXELS,) * 4, cv2.BORDER_CONSTANT, value=255)


def write_plates(folder: Path) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    paths = [folder / f"tag_{marker_id}.png" for marker_id in TAG_IDS]
    for path, marker_id in zip(paths, TAG_IDS):
        cv2.imwrite(str(path), marker_image(marker_id))
    return paths


def main(argv=None):
    arguments = sys.argv[1:] if argv is None else argv
    for path in write_plates(Path(arguments[0] if arguments else "plates")):
        print(path)


if __name__ == "__main__":
    main()
