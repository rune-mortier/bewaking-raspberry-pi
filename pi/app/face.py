import cv2
import numpy as np

from app import config

_detector = None
_recognizer = None


def _load():
    """Laadt de modellen één keer, bij het eerste gebruik."""
    global _detector, _recognizer
    if _detector is None:
        _detector = cv2.FaceDetectorYN.create(
            str(config.FACE_DETECTOR_PATH), "", (320, 320), 0.6)
        _recognizer = cv2.FaceRecognizerSF.create(
            str(config.FACE_RECOGNIZER_PATH), "")
    return _detector, _recognizer


def _prepare(img):
    """Verkleint grote foto's, want de detector werkt het best rond 640 px."""
    h, w = img.shape[:2]
    if w > 640:
        img = cv2.resize(img, (640, int(h * 640 / w)))
    return img


def _quality_problem(img, gezicht):
    """Geeft een reden als het gezicht niet goed genoeg is, anders None."""
    h, w = img.shape[:2]
    x, y, bw, bh = gezicht[0], gezicht[1], gezicht[2], gezicht[3]
    marge = config.FACE_EDGE_MARGIN

    if x < marge or y < marge or x + bw > w - marge or y + bh > h - marge:
        return "afgesneden"
    if bw < config.FACE_MIN_WIDTH:
        return "te klein"

    uitsnede = img[int(y):int(y + bh), int(x):int(x + bw)]
    grijs = cv2.cvtColor(uitsnede, cv2.COLOR_BGR2GRAY)
    scherpte = cv2.Laplacian(grijs, cv2.CV_64F).var()
    if scherpte < config.FACE_MIN_SHARPNESS:
        return f"wazig ({scherpte:.0f})"
    return None


def _find_faces(img):
    """Geeft de (verkleinde) foto en een lijst met alle gevonden gezichten."""
    img = _prepare(img)
    detector, _ = _load()
    h, w = img.shape[:2]
    detector.setInputSize((w, h))
    _, gezichten = detector.detect(img)
    if gezichten is None:
        return img, []
    return img, list(gezichten)


def get_embedding(img):
    """Voor het inleren: geeft de vingerafdruk (1x128), maar alleen als er
    precies één bruikbaar gezicht in beeld is, zodat je nooit per ongeluk
    het gezicht van iemand anders inleert."""
    if img is None:
        return None
    img, gezichten = _find_faces(img)
    if len(gezichten) != 1 or _quality_problem(img, gezichten[0]):
        return None
    _, recognizer = _load()
    return recognizer.feature(recognizer.alignCrop(img, gezichten[0]))


def load_owner():
    """Laadt de opgeslagen vingerafdrukken van de eigenaar, of None."""
    if not config.OWNER_PATH.exists():
        return None
    return np.load(config.OWNER_PATH)


def identify(path, owner):
    """Controleert ALLE gezichten op de foto. Geeft (status, score) terug.
    status: eigenaar, onbekend, geen_gezicht of onduidelijk.
    Is er één bruikbaar gezicht niet van de eigenaar, dan is het 'onbekend'."""
    img = cv2.imread(str(path))
    if img is None:
        return "geen_gezicht", None

    img, gezichten = _find_faces(img)
    if not gezichten:
        return "geen_gezicht", None

    _, recognizer = _load()
    scores = []
    onduidelijk = 0
    for gezicht in gezichten:
        reden = _quality_problem(img, gezicht)
        if reden:
            onduidelijk += 1
            print(f"  -> gezicht niet bruikbaar: {reden}")
            continue
        emb = recognizer.feature(recognizer.alignCrop(img, gezicht))
        scores.append(max(
            float(recognizer.match(emb, ref.reshape(1, -1), cv2.FaceRecognizerSF_FR_COSINE))
            for ref in owner
        ))

    if scores:
        laagste = min(scores)  # het minst herkende gezicht bepaalt de uitslag
        if laagste < config.FACE_THRESHOLD:
            return "onbekend", laagste
        if onduidelijk == 0:
            return "eigenaar", laagste
    return "onduidelijk", None

def count_faces(path):
    """Telt het aantal gezichten op een foto (ook onbruikbare)."""
    img = cv2.imread(str(path))
    if img is None:
        return 0
    _, gezichten = _find_faces(img)
    return len(gezichten)