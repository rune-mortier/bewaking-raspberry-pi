import base64
import io

from PIL import Image

from app import config


def image_to_base64(path):
    """Leest een foto, verkleint ze en geeft ze terug als base64-tekst."""
    with Image.open(path) as img:
        img = img.convert("RGB")
        if img.width > config.IMAGE_MAX_WIDTH:
            hoogte = int(img.height * config.IMAGE_MAX_WIDTH / img.width)
            img = img.resize((config.IMAGE_MAX_WIDTH, hoogte))
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=config.IMAGE_QUALITY)
    return base64.b64encode(buffer.getvalue()).decode("utf-8")