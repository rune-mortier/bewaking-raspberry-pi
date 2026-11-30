import time

import cv2
import numpy as np

from app import config, face
from app.camera import start_camera, take_frame, save_snapshot

AANTAL = 15

camera = start_camera()
print("Kijk naar de camera en draai je hoofd een beetje tussen de foto's.")
time.sleep(2)

embeddings = []
pogingen = 0
while len(embeddings) < AANTAL and pogingen < 40:
    pogingen += 1
    frame = take_frame(camera)
    pad = save_snapshot(frame, "enroll")
    emb = face.get_embedding(cv2.imread(str(pad)))
    if emb is not None:
        embeddings.append(emb)
        print(f"Gezicht {len(embeddings)}/{AANTAL} opgeslagen")
    else:
        print("Geen gezicht gezien, probeer opnieuw")
    time.sleep(2)

camera.stop()

if len(embeddings) < 3:
    raise SystemExit("Te weinig gezichten gevonden. Sta dichterbij en met goed licht.")

config.OWNER_PATH.parent.mkdir(parents=True, exist_ok=True)
np.save(config.OWNER_PATH, np.vstack(embeddings))
print(f"Klaar: {len(embeddings)} vingerafdrukken opgeslagen in {config.OWNER_PATH}")