"""Safe loading of supported image formats into independent RGB images."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError


SUPPORTED_FORMATS = {"JPEG", "PNG"}
MAX_IMAGE_PIXELS = 50_000_000


@dataclass(frozen=True)
class ImageMetadata:
    width: int
    height: int
    format: str
    mode: str
    file_size: int
    camera: str | None = None
    captured_at: str | None = None


def load_image(data: bytes) -> tuple[Image.Image, ImageMetadata]:
    """Decode uploaded bytes and return an EXIF-corrected RGB copy and metadata."""
    if not data:
        raise ValueError("The uploaded file is empty.")

    try:
        with Image.open(BytesIO(data)) as source:
            image_format = (source.format or "").upper()
            if image_format not in SUPPORTED_FORMATS:
                raise ValueError("Only JPEG and PNG images are supported.")
            if source.width * source.height > MAX_IMAGE_PIXELS:
                raise ValueError(
                    f"Image is too large ({source.width} × {source.height} pixels). "
                    "The maximum supported size is 50 megapixels."
                )

            source_mode = source.mode
            exif = source.getexif()
            camera_make = exif.get(271)
            camera_model = exif.get(272)
            camera = " ".join(
                str(part).strip()
                for part in (camera_make, camera_model)
                if part and str(part).strip()
            ) or None
            captured_at = exif.get(36867) or exif.get(306)
            image = ImageOps.exif_transpose(source).convert("RGB")
            image.load()
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("The file could not be decoded as a valid image.") from exc

    metadata = ImageMetadata(
        width=image.width,
        height=image.height,
        format=image_format,
        mode=source_mode,
        file_size=len(data),
        camera=camera,
        captured_at=str(captured_at) if captured_at else None,
    )
    return image, metadata
