import numpy as np
from sensor_msgs.msg import Image


def rgb_from_image(message: Image) -> np.ndarray:
    if message.encoding != "rgb8":
        raise ValueError(f"expected an rgb8 image, got {message.encoding}")
    rows = np.frombuffer(bytes(message.data), np.uint8).reshape(message.height, message.step)
    return rows[:, : 3 * message.width].reshape(message.height, message.width, 3)


def image_from_rgb(rgb: np.ndarray, header) -> Image:
    message = Image(height=rgb.shape[0], width=rgb.shape[1], encoding="rgb8", step=rgb.shape[1] * 3)
    message.header = header
    message.data = np.ascontiguousarray(rgb).tobytes()
    return message
