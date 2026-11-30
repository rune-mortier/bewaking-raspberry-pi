import time

from app import iothub_client

client = iothub_client.connect_iothub()

print("Gewenste instellingen bij opstarten:", iothub_client.get_desired(client))


def bij_wijziging(patch):
    print("Nieuwe gewenste waarden ontvangen:", patch)
    iothub_client.report(client, {"laatst_ontvangen_versie": patch.get("$version")})


iothub_client.listen_for_changes(client, bij_wijziging)
iothub_client.report(client, {"status": "online"})

print("Wacht op wijzigingen. Stop met Ctrl+C.")
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    iothub_client.disconnect_iothub(client)