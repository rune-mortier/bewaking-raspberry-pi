import base64
import hashlib
import hmac
import time
import urllib.parse

import requests

from app import config

API_VERSION = "2021-04-12"


def _verbinding():
    """Leest host, sleutelnaam en sleutel uit de verbindingsreeks van het dashboard."""
    delen = dict(
        deel.split("=", 1)
        for deel in config.IOTHUB_SERVICE_CONNECTION_STRING.split(";")
        if deel
    )
    hubnaam = delen["HostName"].split(".")[0]
    host = f"{hubnaam}.azure-devices.net"
    return host, delen["SharedAccessKeyName"], delen["SharedAccessKey"]


def _sas_token(host, sleutel_naam, sleutel, geldig=3600):
    """Maakt een tijdelijk toegangstoken (SAS) dat een uur geldig is."""
    uri = urllib.parse.quote_plus(host)
    verloopt = int(time.time()) + geldig
    te_ondertekenen = f"{uri}\n{verloopt}".encode("utf-8")
    handtekening = base64.b64encode(
        hmac.new(base64.b64decode(sleutel), te_ondertekenen, hashlib.sha256).digest()
    )
    handtekening = urllib.parse.quote_plus(handtekening)
    return f"SharedAccessSignature sr={uri}&sig={handtekening}&se={verloopt}&skn={sleutel_naam}"


def _url_en_headers():
    host, sleutel_naam, sleutel = _verbinding()
    url = f"https://{host}/twins/{config.IOTHUB_DEVICE_ID}?api-version={API_VERSION}"
    headers = {
        "Authorization": _sas_token(host, sleutel_naam, sleutel),
        "Content-Type": "application/json",
    }
    return url, headers


def get_twin():
    """Haalt de Device Twin op (met 'desired' en 'reported')."""
    url, headers = _url_en_headers()
    antwoord = requests.get(url, headers=headers, timeout=10)
    if not antwoord.ok:
        raise RuntimeError(f"{antwoord.status_code}: {antwoord.text}")
    return antwoord.json()


def set_monitoring(aan):
    """Zet de gewenste waarde 'monitoring_enabled' in de Device Twin."""
    url, headers = _url_en_headers()
    headers["If-Match"] = '"*"'
    body = {"properties": {"desired": {"monitoring_enabled": bool(aan)}}}
    antwoord = requests.patch(url, headers=headers, json=body, timeout=10)
    if not antwoord.ok:
        raise RuntimeError(f"{antwoord.status_code}: {antwoord.text}")