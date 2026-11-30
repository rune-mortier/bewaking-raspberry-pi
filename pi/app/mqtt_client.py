import json

import paho.mqtt.client as mqtt

from app import config

TOPIC_STATUS = f"bewaking/{config.DEVICE_ID}/status"
TOPIC_EVENTS = f"bewaking/{config.DEVICE_ID}/events"


def connect_mqtt():
    """Verbindt met de broker en meldt dat de Pi online is."""
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=config.DEVICE_ID)
    client.username_pw_set(config.MQTT_USER, config.MQTT_PASSWORD)
    # Last Will: valt de Pi plots weg, dan zet de broker de status zelf op "offline"
    client.will_set(TOPIC_STATUS, "offline", qos=2, retain=True)
    client.connect(config.MQTT_HOST, config.MQTT_PORT, keepalive=30)
    client.loop_start()  # netwerkverkeer draait op de achtergrond
    client.publish(TOPIC_STATUS, "online", qos=2, retain=True)
    return client


def send_event(client, event):
    """Verstuurt een detectie als JSON. Geeft True terug als de broker het ontving."""
    try:
        info = client.publish(TOPIC_EVENTS, json.dumps(event), qos=2)
        info.wait_for_publish(timeout=5)
        return info.is_published()
    except Exception:
        return False


def disconnect_mqtt(client):
    """Meldt dat de Pi offline gaat en sluit de verbinding."""
    try:
        client.publish(TOPIC_STATUS, "offline", qos=2, retain=True).wait_for_publish(timeout=5)
    except Exception:
        pass  # broker is al weg, dan is er niets af te melden
    client.loop_stop()
    client.disconnect()