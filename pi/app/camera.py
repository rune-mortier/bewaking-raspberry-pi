import time
from datetime import datetime

import cv2
from libcamera import controls
from picamera2 import Picamera2

from app import config


def start_camera():
    """Start de Camera Module 3 en geeft het camera-object terug."""
    camera = Picamera2()
    settings = camera.create_video_configuration(
        main={"size": (config.FRAME_WIDTH, config.FRAME_HEIGHT), "format": "RGB888"}
    )
    camera.configure(settings)
    camera.set_controls({"AfMode": controls.AfModeEnum.Continuous})  # continue autofocus
    camera.start()
    time.sleep(1)
    camera.autofocus_cycle()  # één keer scherpstellen voor we beginnen
    return camera


def take_frame(camera):
    """Geeft één beeld terug (numpy-array, kleurvolgorde BGR zoals OpenCV)."""
    return camera.capture_array()


def save_snapshot(frame, prefix="snapshot"):
    """Slaat het beeld op als .jpg en geeft het pad terug."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = config.SNAPSHOT_DIR / f"{prefix}_{timestamp}.jpg"
    cv2.imwrite(str(path), frame)
    return path