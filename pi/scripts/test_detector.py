import time

from app.camera import start_camera, take_frame
from app.detector import load_model, find_persons

model = load_model()
camera = start_camera()
frame = take_frame(camera)

start = time.perf_counter()
scores = find_persons(model, frame)
ms = (time.perf_counter() - start) * 1000

print(f"Inferentie: {ms:.0f} ms")
print(f"Personen gevonden: {len(scores)}")
print(f"Scores: {scores}")
camera.stop()