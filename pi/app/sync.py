from app import config, database, iothub_client
from app.image_utils import image_to_base64


def row_to_event(row):
    """Bouwt het IoT Hub-bericht opnieuw op uit een rij in de lokale database."""
    event = {
        "id": row["id"],
        "device_id": config.DEVICE_ID,
        "timestamp": row["timestamp"],
        "person_count": row["person_count"],
        "confidence": row["confidence"],
        "image_file": row["image_file"],
        "face_status": row["face_status"],
        "face_score": row["face_score"],
    }
    pad = config.SNAPSHOT_DIR / row["image_file"]
    if pad.exists():
        event["image"] = image_to_base64(pad)
    return event


def resend_unsynced(client, limit=5):
    """Stuurt openstaande detecties door. Stopt bij de eerste mislukking."""
    verstuurd = 0
    for row in database.get_unsynced(limit):
        if iothub_client.send_event(client, row_to_event(row)):
            database.mark_synced(row["id"])
            verstuurd += 1
        else:
            break  # verbinding is nog weg, volgende ronde opnieuw
    return verstuurd