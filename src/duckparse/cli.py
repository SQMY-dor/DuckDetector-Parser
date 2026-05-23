"""
CLI entry point for DuckDetector Parser.

Usage:
    python -m duckparse screenshot.png
    python -m duckparse screenshot.png -o device_info.txt
    python -m duckparse screenshot.png --json
    python -m duckparse screenshot.png --qr-only
    python -m duckparse screenshot.png --watermark-only
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from duckparse.formatter import (
    DeviceInfoReport,
    format_report,
    format_report_json,
    merge_watermark_text,
    parse_ultra_compact,
)
from duckparse.qr_decoder import decode_qr_codes
from duckparse.watermark_extractor import extract_watermark_text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="duckparse",
        description="Parse blind watermarks and QR codes from Duck Detector screenshots.",
    )
    parser.add_argument("image", type=str, help="Path to the screenshot image")
    parser.add_argument("-o", "--output", type=str, default=None, help="Output file path")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    parser.add_argument("--qr-only", action="store_true", help="Only decode QR codes")
    parser.add_argument("--watermark-only", action="store_true", help="Only extract watermark text")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")

    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(levelname)s: %(message)s",
    )

    image_path = args.image
    if not Path(image_path).exists():
        print(f"Error: file not found: {image_path}", file=sys.stderr)
        return 1

    report = DeviceInfoReport()

    # --- QR code decoding ---
    if not args.watermark_only:
        print(f"Scanning QR codes in: {image_path}")
        try:
            qr_texts = decode_qr_codes(image_path)
            if qr_texts:
                report = parse_ultra_compact(qr_texts[0])
                print(f"  ✓ Decoded QR code ({len(qr_texts[0])} chars)")
            else:
                print("  ✗ No Duck Detector QR code found")
        except Exception as exc:
            print(f"  ✗ QR decode error: {exc}", file=sys.stderr)

    # --- Watermark extraction ---
    if not args.qr_only:
        print(f"Extracting watermarks in: {image_path}")
        try:
            watermark_lines = extract_watermark_text(image_path)
            if watermark_lines:
                if report.source:
                    report = merge_watermark_text(report, watermark_lines)
                print(f"  ✓ Extracted {len(watermark_lines)} watermark lines")
            else:
                print("  ✗ No watermark text detected")
        except Exception as exc:
            print(f"  ✗ Watermark error: {exc}", file=sys.stderr)

    # --- Output ---
    if not report.sections and not report.source:
        print("\nNo device information found in the image.", file=sys.stderr)
        return 2

    if args.json:
        output_text = format_report_json(report)
    else:
        output_text = format_report(report)

    if args.output:
        Path(args.output).write_text(output_text, encoding="utf-8")
        print(f"\nSaved to: {args.output}")
    else:
        print(f"\n{output_text}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
