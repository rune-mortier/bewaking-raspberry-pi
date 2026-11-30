import io
import math
import struct
import wave

import pandas as pd
import streamlit as st

from app import config, database, twin_api

st.set_page_config(page_title="Bewaking", page_icon="🛡️", layout="wide")

WIE = {
    "eigenaar": "✅ Herkend (eigenaar)",
    "onbekend": "🚨 Onbekende persoon",
    "geen_gezicht": "👤 Persoon, gezicht niet zichtbaar",
    "onduidelijk": "❓ Gezicht onduidelijk",
}


@st.cache_data
def sirene():
    """Maakt een sirene van 2 seconden als WAV-bestand (geen extra bestand nodig)."""
    rate = 22050
    frames = bytearray()
    for i in range(int(2.0 * rate)):
        t = i / rate
        freq = 880 if int(t * 4) % 2 == 0 else 660
        frames += struct.pack("<h", int(12000 * math.sin(2 * math.pi * freq * t)))
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(frames))
    return buffer.getvalue()


def tijd_lokaal(waarde):
    return pd.to_datetime(waarde, utc=True).tz_convert("Europe/Brussels")


st.title("Bewaking thuis")
geluid = st.toggle("Geluid aan bij alarm", value=False,
                   help="Zet dit één keer aan: de browser staat geluid pas toe na een klik.")

def schakelaar():
    st.subheader("Bewaking")
    try:
        eigenschappen = twin_api.get_twin().get("properties", {})
        gewenst = bool(eigenschappen.get("desired", {}).get("monitoring_enabled", True))
        gemeld = eigenschappen.get("reported", {}).get("monitoring_enabled")
    except Exception:
        st.info("De schakelaar is niet beschikbaar (geen verbinding met de cloud).")
        return

    if gemeld is True:
        st.success("De bewaking staat AAN.")
    elif gemeld is False:
        st.warning("De bewaking staat UIT. Er wordt niets gedetecteerd.")
    else:
        st.info("De status van de bewaking is nog niet bekend.")

    if gemeld is not None and gewenst != gemeld:
        st.caption("De wijziging wordt doorgegeven aan het toestel. Klik even op 'Status vernieuwen'.")
        st.button("Status vernieuwen")

    label = "Bewaking uitzetten" if gewenst else "Bewaking aanzetten"
    if st.button(label):
        twin_api.set_monitoring(not gewenst)
        st.rerun()


schakelaar()

@st.fragment(run_every=5)
def live():
    # 1. Grote statusmelding
    alarmen = database.get_unacknowledged_alarms()
    if alarmen:
        laatste = alarmen[0]
        st.error(
            f"ALARM: onbekende persoon gezien om "
            f"{tijd_lokaal(laatste['timestamp']):%H:%M:%S} "
            f"({len(alarmen)} melding{'en' if len(alarmen) > 1 else ''})"
        )
        pad = config.SNAPSHOT_DIR / laatste["image_file"]
        if pad.exists():
            st.image(str(pad), width=500)
        if st.button("Alarm bevestigen (ik heb het gezien)", type="primary"):
            database.acknowledge_alarms()
            st.rerun()
        if geluid:
            st.audio(sirene(), format="audio/wav", autoplay=True)
    else:
        st.success("Alles in orde. Geen onbekende personen gezien.")

    # 2. Overzicht
    rijen = database.get_recent(200)
    if not rijen:
        st.info("Nog geen meldingen.")
        return

    df = pd.DataFrame([dict(r) for r in rijen])
    df["tijd"] = pd.to_datetime(df["timestamp"], utc=True, format="ISO8601").dt.tz_convert("Europe/Brussels")
    df["wie"] = df["face_status"].map(WIE).fillna("Niet gecontroleerd")

    vandaag = df[df["tijd"].dt.date == pd.Timestamp.now(tz="Europe/Brussels").date()]
    k1, k2, k3 = st.columns(3)
    k1.metric("Meldingen vandaag", len(vandaag))
    k2.metric("Herkend (eigenaar)", int((vandaag["face_status"] == "eigenaar").sum()))
    k3.metric("Onbekende personen", int((vandaag["face_status"] == "onbekend").sum()))

    st.subheader("Laatste meldingen")
    tabel = df.head(15)[["tijd", "wie", "person_count"]].copy()
    tabel["tijd"] = tabel["tijd"].dt.strftime("%d/%m %H:%M:%S")
    tabel.columns = ["Tijdstip", "Wie", "Personen"]
    st.dataframe(tabel, hide_index=True)

    onbekenden = df[df["face_status"] == "onbekend"].head(3)
    if not onbekenden.empty:
        st.subheader("Laatste foto's van onbekende personen")
        kolommen = st.columns(len(onbekenden))
        for kolom, (_, rij) in zip(kolommen, onbekenden.iterrows()):
            pad = config.SNAPSHOT_DIR / rij["image_file"]
            if pad.exists():
                kolom.image(str(pad))
            kolom.caption(f"{rij['tijd']:%d/%m %H:%M:%S}")

    with st.expander("Technische details"):
        st.dataframe(df[["tijd", "face_status", "face_score", "person_count", "synced"]])


live()