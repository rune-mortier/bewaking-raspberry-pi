from app import mqtt_client

client = mqtt_client.connect_mqtt()
ok = mqtt_client.send_event(client, {"test": "hallo vanaf de Pi"})
print("Verstuurd:", ok)
mqtt_client.disconnect_mqtt(client)