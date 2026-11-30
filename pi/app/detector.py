import cv2
import numpy as np
from ai_edge_litert.interpreter import Interpreter

from app import config


def load_model(path=None):
    """Laadt het TFLite-model (standaard het model uit .env)."""
    interpreter = Interpreter(model_path=str(path or config.MODEL_PATH))
    interpreter.allocate_tensors()
    return interpreter


def find_persons(interpreter, frame):
    """Geeft [score] terug als er een persoon in beeld is, anders een lege lijst."""
    input_info = interpreter.get_input_details()[0]
    height, width = input_info["shape"][1], input_info["shape"][2]

    # 1. Beeld klaarmaken: BGR -> RGB, juiste grootte, extra dimensie voor de batch
    image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    image = cv2.resize(image, (width, height))
    image = np.expand_dims(image, axis=0)

    # 2. Het model verwacht soms float32 (zie klasdemo), soms uint8
    if input_info["dtype"] == np.float32:
        image = (image.astype(np.float32) - 127.5) / 127.5

    # 3. Model uitvoeren
    interpreter.set_tensor(input_info["index"], image)
    interpreter.invoke()

    # 4. Scores opzoeken: (1, 19206, 90) = per ankerpunt een score voor elk van de 90 klassen
    scores = None
    for detail in interpreter.get_output_details():
        output = interpreter.get_tensor(detail["index"])[0]
        if output.shape[-1] == 90:
            scores = output

    # 5. Hoogste persoonsscore over alle ankerpunten
    best_score = float(scores[:, config.PERSON_CLASS_ID].max())
    if best_score >= config.SCORE_THRESHOLD:
        return [best_score]
    return []