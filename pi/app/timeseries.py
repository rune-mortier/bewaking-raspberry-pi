from questdb.ingress import Sender, TimestampNanos

from app import config


def write_measurement(person_count, confidence, inference_ms):
    """Schrijft één meetpunt naar QuestDB. Bij een fout loopt de bewaking gewoon door."""
    try:
        with Sender.from_conf(config.QUESTDB_CONF) as sender:
            sender.row(
                "detecties",
                symbols={"device_id": config.DEVICE_ID},
                columns={
                    "person_count": person_count,
                    "confidence": confidence,
                    "inference_ms": inference_ms,
                },
                at=TimestampNanos.now(),
            )
            sender.flush()
    except Exception as error:
        print(f"QuestDB-fout: {error}")