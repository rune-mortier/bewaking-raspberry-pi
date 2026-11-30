import os
from pathlib import Path
from dotenv import load_dotenv

# Map van het project en het .env-bestand inladen
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# Camera
FRAME_WIDTH = int(os.getenv("FRAME_WIDTH", 1280))
FRAME_HEIGHT = int(os.getenv("FRAME_HEIGHT", 720))

# Bestanden en mappen
SNAPSHOT_DIR = BASE_DIR / os.getenv("SNAPSHOT_DIR", "data/snapshots")
MODEL_PATH = BASE_DIR / os.getenv("MODEL_PATH", "models/efficientdet_lite0.tflite")
DB_PATH = BASE_DIR / os.getenv("DB_PATH", "data/db/bewaking.db")
SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

# Detectie
SCORE_THRESHOLD = float(os.getenv("SCORE_THRESHOLD", 0.5))
PERSON_CLASS_ID = int(os.getenv("PERSON_CLASS_ID", 0))
COOLDOWN_SECONDS = int(os.getenv("COOLDOWN_SECONDS", 10))
DETECT_INTERVAL = float(os.getenv("DETECT_INTERVAL", 0.5))

# QuestDB
DEVICE_ID = os.getenv("DEVICE_ID", "rpi5_01")
QUESTDB_CONF = os.getenv("QUESTDB_CONF", "http::addr=localhost:9000;")

# MQTT
MQTT_HOST = os.getenv("MQTT_HOST", "192.168.137.1")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_USER = os.getenv("MQTT_USER", "")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "")

# Azure IoT Hub
IOTHUB_CONNECTION_STRING = os.getenv("IOTHUB_CONNECTION_STRING", "")

# Afbeelding in het bericht
IMAGE_MAX_WIDTH = int(os.getenv("IMAGE_MAX_WIDTH", 480))
IMAGE_QUALITY = int(os.getenv("IMAGE_QUALITY", 60))

# Gezichtsherkenning
FACE_DETECTOR_PATH = BASE_DIR / "models/face_detection_yunet_2023mar.onnx"
FACE_RECOGNIZER_PATH = BASE_DIR / "models/face_recognition_sface_2021dec.onnx"
OWNER_PATH = BASE_DIR / "data/eigenaar.npy"
FACE_THRESHOLD = float(os.getenv("FACE_THRESHOLD", 0.363))

# Kwaliteit van het gezicht
FACE_EDGE_MARGIN = int(os.getenv("FACE_EDGE_MARGIN", 5))        # pixels afstand tot de rand
FACE_MIN_WIDTH = int(os.getenv("FACE_MIN_WIDTH", 60))           # minimale breedte van het gezicht
FACE_MIN_SHARPNESS = float(os.getenv("FACE_MIN_SHARPNESS", 40)) # lager = wazig
FACE_TRIES = int(os.getenv("FACE_TRIES", 5))                    # aantal pogingen per detectie

# Dashboard -> Azure IoT Hub (Device Twin)
IOTHUB_SERVICE_CONNECTION_STRING = os.getenv("IOTHUB_SERVICE_CONNECTION_STRING", "")
IOTHUB_DEVICE_ID = os.getenv("IOTHUB_DEVICE_ID", "RPiBewaking")

# Opnieuw verbinden en niet-verstuurde detecties doorsturen
SYNC_INTERVAL = int(os.getenv("SYNC_INTERVAL", 30))