import cv2
import numpy as np

from app.camera import start_camera, take_frame, save_snapshot
from app.detector import load_model

model = load_model()
input_info = model.get_input_details()[0]
print("Input:", input_info["shape"], input_info["dtype"])

# Beeld nemen en bewaren, zodat je kunt controleren wat de camera ziet
camera = start_camera()
frame = take_frame(camera)
print("Snapshot:", save_snapshot(frame, "debug"))
camera.stop()

# Zelfde voorbereiding als in detector.py
height, width = input_info["shape"][1], input_info["shape"][2]
image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
image = cv2.resize(image, (width, height))
image = np.expand_dims(image, axis=0)
if input_info["dtype"] == np.float32:
    image = (image.astype(np.float32) - 127.5) / 127.5

model.set_tensor(input_info["index"], image)
model.invoke()

# Scores opzoeken: de uitvoer met 90 klassen
for detail in model.get_output_details():
    output = model.get_tensor(detail["index"])[0]
    if output.shape[-1] == 90:
        scores = output

print("Kleinste en grootste waarde:", scores.min(), scores.max())

# Hoogste score per klasse, en de 5 beste klassen tonen
best_per_class = scores.max(axis=0)
top_classes = np.argsort(best_per_class)[::-1][:5]
for class_id in top_classes:
    print("klasse", class_id, "score", round(float(best_per_class[class_id]), 3))