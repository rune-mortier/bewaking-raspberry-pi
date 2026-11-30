import subprocess
import time
from datetime import datetime, timedelta, timezone

from app import config, database, face, iothub_client, sync, timeseries
from app.camera import start_camera, take_frame, save_snapshot
from app.detector import load_model, find_persons
from app.image_utils import image_to_base64

database.init_db()
model = load_model()
owner = face.load_owner()
if owner is None:
    print("Waarschuwing: geen eigenaar ingeleerd. Draai eerst scripts.enroll_owner.")
camera = start_camera()

# Instellingen die vanuit de cloud (Device Twin) gewijzigd kunnen worden
settings = {"monitoring_enabled": True}
client = None


def on_twin_patch(patch):
    """Wordt aangeroepen als iemand de 'desired' waarden in Azure wijzigt."""
    if "monitoring_enabled" in patch:
        settings["monitoring_enabled"] = bool(patch["monitoring_enabled"])
        iothub_client.report(client, {"monitoring_enabled": settings["monitoring_enabled"]})
        print(f"Bewaking {'aan' if settings['monitoring_enabled'] else 'uit'} (via Device Twin)")


def on_method(naam, payload):
    """Handelt commando's uit de cloud af (Direct Methods)."""
    if naam == "get_status":
        return 200, {
            "device_id": config.DEVICE_ID,
            "monitoring_enabled": settings["monitoring_enabled"],
            "tijd": datetime.now(timezone.utc).isoformat(),
        }

    if naam == "shutdown_device":
        minuten = max(1, int(payload.get("minutes", 1)))
        uitzetten_om = datetime.now(timezone.utc) + timedelta(minutes=minuten)
        subprocess.run(["sudo", "-n", "shutdown", "-h", f"+{minuten}"], check=True)
        print(f"Pi gaat uit om {uitzetten_om.isoformat()}")
        return 200, {"shutdown_at": uitzetten_om.isoformat()}

    if naam == "cancel_shutdown":
        subprocess.run(["sudo", "-n", "shutdown", "-c"], check=True)
        return 200, {"geannuleerd": True}

    return 404, {"fout": f"Onbekende methode: {naam}"}


def connect_cloud():
    """Verbindt met IoT Hub en koppelt de Device Twin en Direct Methods."""
    cloud = iothub_client.connect_iothub()
    desired = iothub_client.get_desired(cloud)
    if "monitoring_enabled" in desired:
        settings["monitoring_enabled"] = bool(desired["monitoring_enabled"])
    iothub_client.report(cloud, {"monitoring_enabled": settings["monitoring_enabled"]})
    iothub_client.listen_for_changes(cloud, on_twin_patch)
    iothub_client.listen_for_methods(cloud, on_method)
    return cloud


# Verbinden met IoT Hub. Lukt dat niet, dan draait de bewaking lokaal gewoon verder
# en proberen we het later opnieuw.
try:
    client = connect_cloud()
except Exception as error:
    print(f"IoT Hub niet bereikbaar: {error}. We proberen het later opnieuw.")
    client = None

last_saved = 0       # tijdstip van de laatste opgeslagen foto
last_sync = 0        # tijdstip van de laatste synchronisatieronde
was_present = False  # was er in de vorige ronde iemand in beeld?

print("Bewaking gestart. Stop met Ctrl+C.")
try:
    while True:
        # Om de SYNC_INTERVAL seconden: opnieuw verbinden en openstaande detecties doorsturen
        if time.time() - last_sync >= config.SYNC_INTERVAL:
            last_sync = time.time()
            if client is None:
                try:
                    client = connect_cloud()
                    print("Verbinding met IoT Hub hersteld.")
                except Exception:
                    client = None
            if client is not None:
                aantal = sync.resend_unsynced(client)
                if aantal:
                    print(f"{aantal} eerder niet verstuurde detectie(s) alsnog doorgestuurd")

        # Staat de bewaking uit via de Device Twin, dan doen we niets
        if not settings["monitoring_enabled"]:
            time.sleep(config.DETECT_INTERVAL)
            continue

        frame = take_frame(camera)

        # Personen zoeken en de tijd meten
        start = time.perf_counter()
        scores = find_persons(model, frame)
        inference_ms = (time.perf_counter() - start) * 1000

        person_count = len(scores)
        best_score = max(scores, default=0.0)

        # Elke ronde een meetpunt naar QuestDB
        timeseries.write_measurement(person_count, best_score, inference_ms)

        # Melding bij binnenkomen en weggaan
        is_present = person_count > 0
        if is_present != was_present:
            print("Persoon in beeld" if is_present else "Niemand meer in beeld")
            was_present = is_present

        # Bij een persoon: foto en detectie bewaren (met cooldown) en versturen
        cooldown_over = time.time() - last_saved >= config.COOLDOWN_SECONDS
        if person_count > 0 and cooldown_over:
            path = save_snapshot(frame, "persoon")
            detection_id = database.save_detection(person_count, best_score, path)
            last_saved = time.time()
            print(f"Detectie #{detection_id}: {person_count} persoon, score {best_score:.2f}")

            # Gezichtscontrole: bij een onduidelijk gezicht nemen we opnieuw een foto
            face_status, face_score = "niet_ingesteld", None
            if owner is not None:
                for poging in range(config.FACE_TRIES):
                    if poging > 0:
                        time.sleep(0.4)
                        path = save_snapshot(take_frame(camera), "persoon")
                    face_status, face_score = face.identify(path, owner)
                    if face_status != "onduidelijk":
                        break
            face_count = face.count_faces(path) if owner is not None else 0
            person_count = max(person_count, face_count)
            database.update_face(detection_id, face_status, face_score, path, face_count)
            score_tekst = f" (score {face_score:.2f})" if face_score is not None else ""
            print(f"  -> gezichtscontrole: {face_status}{score_tekst}")
            print(f"  -> personen: {person_count}")
            if face_status == "onbekend":
                print("  !! ALARM: onbekende persoon")

            if client is not None:
                event = {
                    "id": detection_id,
                    "device_id": config.DEVICE_ID,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "person_count": person_count,
                    "confidence": best_score,
                    "image_file": path.name,
                    "image": image_to_base64(path),
                    "face_status": face_status,
                    "face_score": face_score,
                }
                print(f"  -> afbeelding in bericht: {len(event['image']) // 1024} KB")
                if iothub_client.send_event(client, event):
                    database.mark_synced(detection_id)
                    print("  -> verstuurd naar IoT Hub")
                else:
                    print("  -> verzending mislukt (wordt later opnieuw geprobeerd)")
            else:
                print("  -> geen verbinding (wordt later opnieuw geprobeerd)")

        time.sleep(config.DETECT_INTERVAL)
except KeyboardInterrupt:
    print("Gestopt.")
finally:
    camera.stop()
    if client is not None:
        iothub_client.disconnect_iothub(client)