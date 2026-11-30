import time

from app import config
from app.camera import start_camera, take_frame
from app.detector import load_model, find_persons

models = [
    "models/efficientdet_lite0.tflite",       # int8 (gequantiseerd)
    "models/efficientdet_lite0_f32.tflite",   # float32 (origineel)
]

# Eén beeld nemen, zodat beide modellen exact dezelfde input krijgen
camera = start_camera()
frame = take_frame(camera)
camera.stop()

for name in models:
    path = config.BASE_DIR / name
    model = load_model(path)
    find_persons(model, frame)  # eerste keer is trager (opwarmen), tellen we niet mee

    start = time.perf_counter()
    for _ in range(20):
        scores = find_persons(model, frame)
    avg_ms = (time.perf_counter() - start) / 20 * 1000

    size_mb = path.stat().st_size / (1024 * 1024)
    print(f"{name}: {size_mb:.2f} MB, {avg_ms:.0f} ms per beeld, score {scores}")