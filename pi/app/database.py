import sqlite3
from datetime import datetime, timezone

from app import config
from datetime import datetime, timedelta, timezone

def init_db():
    """Maakt de tabel aan als ze nog niet bestaat en voegt ontbrekende kolommen toe."""
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS detections (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp     TEXT NOT NULL,
            person_count  INTEGER NOT NULL,
            confidence    REAL NOT NULL,
            image_file    TEXT NOT NULL,
            synced        INTEGER NOT NULL DEFAULT 0,
            cloud_result  TEXT,
            user_feedback TEXT
        )"""
    )

    # Kolommen voor de gezichtsherkenning toevoegen als ze er nog niet zijn.
    # Bestaande rijen blijven bestaan en krijgen hier de waarde NULL.
    bestaande = {rij[1] for rij in conn.execute("PRAGMA table_info(detections)")}
    if "face_status" not in bestaande:
        conn.execute("ALTER TABLE detections ADD COLUMN face_status TEXT")
    if "face_score" not in bestaande:
        conn.execute("ALTER TABLE detections ADD COLUMN face_score REAL")

    conn.commit()
    conn.close()


def save_detection(person_count, confidence, image_path):
    """Bewaart één detectie en geeft het id terug."""
    timestamp = datetime.now(timezone.utc).isoformat()
    conn = sqlite3.connect(config.DB_PATH)
    cursor = conn.execute(
        "INSERT INTO detections (timestamp, person_count, confidence, image_file) "
        "VALUES (?, ?, ?, ?)",
        (timestamp, person_count, confidence, image_path.name),
    )
    conn.commit()
    detection_id = cursor.lastrowid
    conn.close()
    return detection_id


def update_face(detection_id, face_status, face_score, image_path, face_count=0):
    """Bewaart de uitslag van de gezichtsherkenning, de foto waarop die gebaseerd is
    en het aantal personen (het hoogste van de persoonsdetector en het aantal gezichten)."""
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        "UPDATE detections SET face_status = ?, face_score = ?, image_file = ?, "
        "person_count = MAX(person_count, ?) WHERE id = ?",
        (face_status, face_score, image_path.name, face_count, detection_id),
    )
    conn.commit()
    conn.close()


def get_recent(limit=10):
    """Geeft de laatste detecties terug."""
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM detections ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return rows


def mark_synced(detection_id):
    """Markeert een detectie als verstuurd naar IoT Hub."""
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("UPDATE detections SET synced = 1 WHERE id = ?", (detection_id,))
    conn.commit()
    conn.close()

def get_unacknowledged_alarms():
    """Geeft de alarmen terug die nog niet bevestigd zijn, nieuwste eerst."""
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM detections "
        "WHERE face_status = 'onbekend' AND user_feedback IS NULL "
        "ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return rows


def acknowledge_alarms():
    """Markeert alle openstaande alarmen als gezien."""
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute(
        "UPDATE detections SET user_feedback = 'gezien' "
        "WHERE face_status = 'onbekend' AND user_feedback IS NULL"
    )
    conn.commit()
    conn.close()

def get_unsynced(limit=5, max_age_hours=24):
    """Geeft detecties terug die nog niet naar IoT Hub zijn gestuurd (oudste eerst).
    Oudere dan max_age_hours slaan we over, anders loopt de dagelijkse limiet van de hub vol."""
    grens = (datetime.now(timezone.utc) - timedelta(hours=max_age_hours)).isoformat()
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM detections WHERE synced = 0 AND timestamp >= ? ORDER BY id ASC LIMIT ?",
        (grens, limit),
    ).fetchall()
    conn.close()
    return rows