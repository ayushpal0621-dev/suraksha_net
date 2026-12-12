"""Strict inline image validation, EXIF stripping, and safe evidence names."""

import base64
import binascii
import hashlib
import io
import re
import warnings
from dataclasses import dataclass

from PIL import Image, UnidentifiedImageError
from rest_framework.exceptions import ValidationError

MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_IMAGE_PIXELS = 25_000_000
DATA_URL_PATTERN = re.compile(r"^data:image/(png|jpeg);base64,([A-Za-z0-9+/=]+)$")
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS


@dataclass(frozen=True)
class ValidatedPhoto:
    content: bytes
    content_type: str
    original_name: str
    sha256: str


def sanitize_photo_name(value: str) -> str:
    base = value.replace("\\", "/").rsplit("/", 1)[-1]
    clean = "".join(char for char in base if char.isprintable() and char not in '<>:"|?*')
    return clean.strip()[:180] or "evidence"


def validate_image(
    content: bytes, declared_type: str, original_name: str = "evidence"
) -> ValidatedPhoto:
    if not content or len(content) > MAX_IMAGE_BYTES:
        raise ValidationError({"photoDataUrl": "Image size must be between 1 byte and 5 MiB."})
    if declared_type not in {"image/png", "image/jpeg"}:
        raise ValidationError({"photoDataUrl": "Only PNG and JPEG images are accepted."})
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            image_context = Image.open(io.BytesIO(content))
        with image_context as image:
            actual_type = {"PNG": "image/png", "JPEG": "image/jpeg"}.get(image.format)
            if actual_type != declared_type:
                raise ValidationError(
                    {"photoDataUrl": "Image content does not match its declared type."}
                )
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise ValidationError({"photoDataUrl": "Image dimensions exceed the safety limit."})
            image.load()
            clean = Image.new(image.mode, image.size)
            clean.paste(image)
            if actual_type == "image/jpeg" and clean.mode not in {"RGB", "L"}:
                clean = clean.convert("RGB")
            output = io.BytesIO()
            clean.save(
                output, format="PNG" if actual_type == "image/png" else "JPEG", optimize=True
            )
            normalized = output.getvalue()
    except ValidationError:
        raise
    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as exc:
        raise ValidationError({"photoDataUrl": "Image is invalid or unsafe to decode."}) from exc
    if len(normalized) > MAX_IMAGE_BYTES:
        raise ValidationError({"photoDataUrl": "Processed image exceeds the 5 MiB limit."})
    return ValidatedPhoto(
        content=normalized,
        content_type=declared_type,
        original_name=sanitize_photo_name(original_name),
        sha256=hashlib.sha256(normalized).hexdigest(),
    )


def process_data_url(data_url: str, original_name: str = "evidence") -> ValidatedPhoto:
    match = DATA_URL_PATTERN.fullmatch(data_url)
    if not match:
        raise ValidationError({"photoDataUrl": "Expected a base64 PNG or JPEG data URL."})
    content_type = f"image/{match.group(1)}"
    try:
        content = base64.b64decode(match.group(2), validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValidationError({"photoDataUrl": "Image data is not valid base64."}) from exc
    return validate_image(content, content_type, original_name)
