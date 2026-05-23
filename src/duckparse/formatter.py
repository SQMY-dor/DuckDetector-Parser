"""
Device info formatter – parses the Duck Detector ultra-compact format
into structured, human-readable output.

Format:  DD|t=2405241630|av=1.0|br=Xiaomi|mo=Poco|...|fp=...|sk=34|re=14|...
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

# Key → (section, label) mapping for the ultra-compact format
_KEY_MAP: Dict[str, Tuple[str, str]] = {
    # Identity
    "br": ("Identity", "Brand"),
    "mfr": ("Identity", "Manufacturer"),
    "mo": ("Identity", "Model"),
    "de": ("Identity", "Device"),
    "pr": ("Identity", "Product"),
    "bd": ("Identity", "Board"),
    # SOC
    "sm": ("SOC / Chipset", "SOC Manufacturer"),
    "sc": ("SOC / Chipset", "SOC Model"),
    "ch": ("SOC / Chipset", "CPU Hardware"),
    "bp": ("SOC / Chipset", "Board Platform"),
    "cn": ("SOC / Chipset", "Chip Name"),
    "co": ("SOC / Chipset", "CPU Cores"),
    "ca": ("SOC / Chipset", "CPU Architecture"),
    # Build
    "hw": ("Build", "Hardware"),
    "bl": ("Build", "Bootloader"),
    "fp": ("Build", "Fingerprint"),
    "bi": ("Build", "Build ID"),
    "bt": ("Build", "Build type"),
    "in": ("Build", "Incremental"),
    # Android
    "sk": ("Android", "SDK"),
    "re": ("Android", "Release"),
    "sp": ("Android", "Security patch"),
    "tg": ("Android", "Tags"),
    "bu": ("Android", "Build user"),
    "bh": ("Android", "Build host"),
    # Runtime
    "ab": ("Runtime", "Primary ABI"),
    "kn": ("Runtime", "Kernel"),
    "lo": ("Runtime", "Locale"),
    "tz": ("Runtime", "Time zone"),
}


@dataclass
class DeviceInfoEntry:
    label: str
    value: str


@dataclass
class DeviceInfoSection:
    title: str
    entries: List[DeviceInfoEntry] = field(default_factory=list)


@dataclass
class DeviceInfoReport:
    timestamp: str = ""
    app_version: str = ""
    sections: List[DeviceInfoSection] = field(default_factory=list)
    source: str = ""  # "qr" | "watermark" | "qr+watermark"


def parse_ultra_compact(raw: str) -> DeviceInfoReport:
    """
    Parse a Duck Detector ultra-compact QR code payload into structured form.

    Args:
        raw: The raw decoded text (e.g. "DD|t=2405241630|av=1.0|br=Xiaomi|...")

    Returns:
        A structured DeviceInfoReport.
    """
    report = DeviceInfoReport(source="qr")

    # Remove prefix if present
    text = raw.removeprefix("DD|").strip()

    # Parse k=v pairs
    pairs: Dict[str, str] = {}
    for token in text.split("|"):
        token = token.strip()
        if "=" not in token:
            continue
        key, _, value = token.partition("=")
        key = key.strip()
        value = value.strip()
        if key and value:
            pairs[key] = value

    # Extract metadata
    report.timestamp = pairs.pop("t", "")
    report.app_version = pairs.pop("av", "")

    # Group by section
    sections: Dict[str, DeviceInfoSection] = {}
    for key, value in pairs.items():
        section_name, label = _KEY_MAP.get(key, ("Other", key))
        if section_name not in sections:
            sections[section_name] = DeviceInfoSection(title=section_name)
        sections[section_name].entries.append(DeviceInfoEntry(label=label, value=value))

    # Preserve section order
    section_order = [
        "Identity", "SOC / Chipset", "Build", "Android", "Runtime",
    ]
    for name in section_order:
        if name in sections:
            report.sections.append(sections.pop(name))
    # Append any remaining sections
    report.sections.extend(sections.values())

    return report


def merge_watermark_text(
    report: DeviceInfoReport,
    watermark_lines: List[str],
) -> DeviceInfoReport:
    """
    Enrich a QR-code report with blind watermark text.

    Watermark lines are appended as a "Watermark" section.
    """
    if report.source == "qr":
        report.source = "qr+watermark"

    if watermark_lines:
        report.sections.append(
            DeviceInfoSection(
                title="Watermark (OCR)",
                entries=[DeviceInfoEntry(label="Line", value=line) for line in watermark_lines],
            )
        )
    return report


def format_report(report: DeviceInfoReport) -> str:
    """Render a DeviceInfoReport as a human-readable plain-text string."""
    lines: List[str] = []
    lines.append("=" * 40)
    lines.append("  Duck Detector — Device Info (Parsed)")
    lines.append("=" * 40)
    lines.append("")

    if report.source:
        lines.append(f"Source: {report.source}")
    if report.timestamp:
        lines.append(f"Time  : {report.timestamp}")
    if report.app_version:
        lines.append(f"App   : v{report.app_version}")
    lines.append("")

    for section in report.sections:
        lines.append(f"----- {section.title.upper()} -----")
        max_label = max((len(e.label) for e in section.entries), default=0)
        for entry in section.entries:
            lines.append(f"  {entry.label.ljust(max_label)} : {entry.value}")
        lines.append("")

    lines.append("=" * 40)
    return "\n".join(lines)


def format_report_json(report: DeviceInfoReport) -> str:
    """Render a DeviceInfoReport as a JSON string."""
    import json

    data = {
        "source": report.source,
        "timestamp": report.timestamp,
        "app_version": report.app_version,
        "sections": [
            {
                "title": s.title,
                "entries": [{"label": e.label, "value": e.value} for e in s.entries],
            }
            for s in report.sections
        ],
    }
    return json.dumps(data, indent=2, ensure_ascii=False)
