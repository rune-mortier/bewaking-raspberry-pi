from datetime import datetime
from zoneinfo import ZoneInfo

from app import database

for row in database.get_recent(10):
    utc_time = datetime.fromisoformat(row["timestamp"])
    local_time = utc_time.astimezone(ZoneInfo("Europe/Brussels"))
    score = row["face_score"]
    print(
        local_time.strftime("%d/%m/%Y %H:%M:%S"),
        "| personen:", row["person_count"],
        "| gezicht:", row["face_status"] or "-",
        "| score:", round(score, 2) if score is not None else "-",
        "| synced:", row["synced"],
    )