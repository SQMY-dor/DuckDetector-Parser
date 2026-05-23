"""
QR code decoder – detects and decodes Duck Detector QR codes from images.

Uses pyzbar (libzbar wrapper) for detection and decoding.
"""

from __future__ import annotations

import logging
from typing import List, Optional

import cv2
import numpy as np
from pyzbar.pyzbar import decode as zbar_decode

logger = logging.getLogger(__name__)

# Duck Detector ultra-compact format prefix
DD_PREFIX = "DD|"


def decode_qr_codes(
    image_path: str,
    *,
    preprocess: bool = True,
) -> List[str]:
    """
    Detect and decode all QR codes in an image.

    Args:
        image_path: Path to the screenshot.
        preprocess: If True, apply adaptive thresholding to improve
                    detection on low-contrast or gradient-coloured QR codes.

    Returns:
        List of decoded text payloads (only Duck Detector payloads).
    """
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Cannot read image: {image_path}")

    results: List[str] = []

    # Attempt 1: decode original image
    _try_decode(img, results)

    if not results and preprocess:
        # Attempt 2: grayscale + adaptive threshold (handles coloured QR codes)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        thresh = cv2.adaptiveThreshold(
            gray, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31, 10,
        )
        _try_decode(thresh, results)

        if not results:
            # Attempt 3: Otsu binarization
            _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            _try_decode(otsu, results)

    # Filter to Duck Detector payloads
    dd_results = [r for r in results if r.startswith(DD_PREFIX)]
    logger.info("Found %d QR codes, %d Duck Detector payloads", len(results), len(dd_results))
    return dd_results


def _try_decode(image: np.ndarray, results: List[str]) -> None:
    """Decode QR codes from an image (in-place append to results)."""
    try:
        for obj in zbar_decode(image):
            text = obj.data.decode("utf-8", errors="replace").strip()
            if text:
                results.append(text)
    except Exception as exc:
        logger.debug("QR decode attempt failed: %s", exc)
