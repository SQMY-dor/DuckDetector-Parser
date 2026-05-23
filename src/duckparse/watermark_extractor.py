"""
Blind watermark extractor – recovers low-opacity device-identity text
overlaid on Duck Detector screenshots.

Strategy:
  1. Convert to high-contrast by subtracting background (morphological close).
  2. Amplify faint text using CLAHE + gamma correction.
  3. Run OCR (Tesseract) on the enhanced image.
  4. Filter OCR output for device-identity keywords.
"""

from __future__ import annotations

import logging
import re
from typing import List, Optional

import cv2
import numpy as np

logger = logging.getLogger(__name__)

# Keywords that indicate a watermark line contains device identity
_IDENTITY_KEYWORDS = [
    "Xiaomi", "Samsung", "Google", "OnePlus", "OPPO", "vivo",
    "Huawei", "Honor", "realme", "Motorola", "Nokia", "Sony",
    "Qualcomm", "MediaTek", "SM", "SDM", "MT", "Exynos",
    "Android", "SDK",
]
_IDENTITY_PATTERN = re.compile(
    r"|".join(rf"\b{re.escape(kw)}\b" for kw in _IDENTITY_KEYWORDS),
    re.IGNORECASE,
)


def extract_watermark_text(image_path: str) -> List[str]:
    """
    Extract watermark text lines from a screenshot.

    Args:
        image_path: Path to the screenshot.

    Returns:
        List of extracted text lines containing device identity information.
    """
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Cannot read image: {image_path}")

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # --- Step 1: remove large-scale background ---
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (51, 51))
    background = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, kernel)
    diff = cv2.subtract(background, gray)  # faint text becomes bright

    # --- Step 2: amplify ---
    clahe = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(diff)

    # Gamma correction to brighten mid-tones
    gamma = 0.5
    lut = np.array([((i / 255.0) ** gamma) * 255 for i in range(256)], dtype=np.uint8)
    enhanced = cv2.LUT(enhanced, lut)

    # --- Step 3: binarize ---
    _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # --- Step 4: OCR ---
    try:
        import pytesseract
    except ImportError:
        logger.error("pytesseract not installed. Install with: pip install pytesseract")
        return []

    config = "--psm 6 -c tessedit_char_whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.:/_()-· '"
    raw_text = pytesseract.image_to_string(binary, config=config)
    logger.debug("Raw OCR output:\n%s", raw_text)

    # --- Step 5: filter ---
    lines = [
        line.strip()
        for line in raw_text.splitlines()
        if _looks_like_identity(line)
    ]

    logger.info("Extracted %d watermark lines", len(lines))
    return lines


def _looks_like_identity(text: str) -> bool:
    """Check if text looks like a device-identity watermark line."""
    if len(text) < 6:
        return False
    if _IDENTITY_PATTERN.search(text):
        return True
    # Also match lines with typical device patterns: model numbers, SDK, fingerprint fragments
    if re.search(r"[A-Z]{2,4}\d", text):  # e.g. SM6375, SDM845
        return True
    if re.search(r"SDK\s*\d+", text):
        return True
    if re.search(r"Android\s*\d+", text):
        return True
    return False
