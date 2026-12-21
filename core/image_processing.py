"""Non-destructive image operations used by the Phase 1 editor."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import cv2
import numpy as np
from PIL import Image


GrayMode = Literal["Luminance", "Average", "Custom"]


@dataclass(frozen=True)
class ProcessingSettings:
    brightness: float = 0.0
    contrast: float = 1.0
    gamma: float = 1.0
    exposure: float = 0.0
    sharpness: float = 0.0
    blur: float = 0.0
    noise_reduction: float = 0.0
    grayscale_mode: GrayMode = "Luminance"
    custom_weights: tuple[float, float, float] = (0.299, 0.587, 0.114)
    negative: bool = False


def crop_to_aspect(
    image: Image.Image,
    aspect_ratio: float,
    width_fraction: float = 1.0,
    horizontal_position: float = 0.5,
    vertical_position: float = 0.5,
) -> Image.Image:
    """Crop a copy to an aspect ratio and user-selected relative position."""
    if aspect_ratio <= 0:
        raise ValueError("Aspect ratio must be greater than zero.")
    if not 0 < width_fraction <= 1:
        raise ValueError("Crop width must be greater than zero and at most 100%.")
    if not 0 <= horizontal_position <= 1 or not 0 <= vertical_position <= 1:
        raise ValueError("Crop position values must be between zero and one.")

    image_ratio = image.width / image.height
    if image_ratio > aspect_ratio:
        crop_height = image.height
        crop_width = round(crop_height * aspect_ratio)
    else:
        crop_width = image.width
        crop_height = round(crop_width / aspect_ratio)

    crop_width = max(1, round(crop_width * width_fraction))
    crop_height = max(1, round(crop_width / aspect_ratio))
    if crop_height > image.height:
        crop_height = image.height
        crop_width = max(1, round(crop_height * aspect_ratio))

    left = round((image.width - crop_width) * horizontal_position)
    top = round((image.height - crop_height) * vertical_position)
    return image.crop((left, top, left + crop_width, top + crop_height))


def process_image(
    image: Image.Image,
    settings: ProcessingSettings,
    *,
    flip_horizontal: bool = False,
    flip_vertical: bool = False,
) -> Image.Image:
    """Apply edits to a new image; the provided source image is never modified."""
    if settings.gamma <= 0:
        raise ValueError("Gamma must be greater than zero.")
    if settings.contrast < 0:
        raise ValueError("Contrast cannot be negative.")
    if settings.blur < 0 or settings.noise_reduction < 0 or settings.sharpness < 0:
        raise ValueError("Blur, noise reduction, and sharpness cannot be negative.")
    if settings.grayscale_mode not in ("Luminance", "Average", "Custom"):
        raise ValueError("Unsupported grayscale conversion mode.")

    pixels = np.asarray(image.convert("RGB"), dtype=np.uint8).copy()
    if flip_horizontal:
        pixels = cv2.flip(pixels, 1)
    if flip_vertical:
        pixels = cv2.flip(pixels, 0)

    working = pixels.astype(np.float32)
    working = (working - 127.5) * settings.contrast + 127.5 + settings.brightness
    working *= 2.0 ** settings.exposure
    working = np.clip(working, 0, 255).astype(np.uint8)

    if settings.gamma != 1.0:
        lookup = np.clip(
            np.round(((np.arange(256, dtype=np.float32) / 255.0) ** (1.0 / settings.gamma)) * 255),
            0,
            255,
        ).astype(np.uint8)
        working = cv2.LUT(working, lookup)

    if settings.noise_reduction > 0:
        strength = min(30.0, settings.noise_reduction)
        working = cv2.fastNlMeansDenoisingColored(
            working, None, strength, strength, 7, 21
        )

    if settings.blur > 0:
        sigma = min(20.0, settings.blur)
        kernel_size = max(3, int(round(sigma * 6)) | 1)
        working = cv2.GaussianBlur(working, (kernel_size, kernel_size), sigma)

    if settings.sharpness > 0:
        amount = min(3.0, settings.sharpness)
        softened = cv2.GaussianBlur(working, (0, 0), 1.0)
        working = cv2.addWeighted(working, 1.0 + amount, softened, -amount, 0)

    if settings.grayscale_mode == "Luminance":
        gray = cv2.cvtColor(working, cv2.COLOR_RGB2GRAY)
    elif settings.grayscale_mode == "Average":
        gray = np.mean(working, axis=2).astype(np.uint8)
    else:
        weights = np.asarray(settings.custom_weights, dtype=np.float32)
        if weights.shape != (3,) or np.any(weights < 0) or weights.sum() <= 0:
            raise ValueError("Custom grayscale weights must be non-negative and not all zero.")
        weights /= weights.sum()
        gray = np.clip(np.round(working @ weights), 0, 255).astype(np.uint8)

    if settings.negative:
        gray = 255 - gray
    return Image.fromarray(gray, mode="L")
