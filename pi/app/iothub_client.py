import json

from azure.iot.device import IoTHubDeviceClient, Message, MethodResponse

from app import config


def connect_iothub():
    """Verbindt met Azure IoT Hub via de connection string uit .env."""
    client = IoTHubDeviceClient.create_from_connection_string(
        config.IOTHUB_CONNECTION_STRING
    )
    client.connect()
    return client


def send_event(client, event):
    """Verstuurt een detectie als JSON. Geeft True terug als het gelukt is."""
    try:
        message = Message(json.dumps(event))
        message.content_type = "application/json"
        message.content_encoding = "utf-8"
        client.send_message(message)
        return True
    except Exception:
        return False


def disconnect_iothub(client):
    """Sluit de verbinding netjes af."""
    try:
        client.shutdown()
    except Exception:
        pass

def get_desired(client):
    """Haalt de gewenste instellingen op uit de Device Twin."""
    try:
        return client.get_twin().get("desired", {})
    except Exception:
        return {}


def report(client, properties):
    """Meldt de huidige toestand van de Pi terug aan de Device Twin."""
    try:
        client.patch_twin_reported_properties(properties)
    except Exception:
        pass


def listen_for_changes(client, callback):
    """Roept callback aan als iemand de gewenste instellingen wijzigt."""
    client.on_twin_desired_properties_patch_received = callback

def listen_for_methods(client, handler):
    """Koppelt een functie die Direct Methods afhandelt.
    handler(naam, payload) moet (statuscode, antwoord_dict) teruggeven."""

    def on_method(request):
        try:
            status, antwoord = handler(request.name, request.payload or {})
        except Exception as error:
            status, antwoord = 500, {"fout": str(error)}
        response = MethodResponse.create_from_method_request(request, status, antwoord)
        client.send_method_response(response)

    client.on_method_request_received = on_method