#!/usr/bin/env python3
"""
Generate the PLC-specific examples from the source-example templates.

For every template source-examples/<Example>/<Example>.ino and every pin file
combinations-examples/<path>/<name>.json, writes:

    examples/<Example>/<path>/<name>/<name>.ino

e.g. combinations-examples/MDuinoPlus/21.json -> examples/ModbusRTUSlave/MDuinoPlus/21/21.ino

The template must contain the placeholder line:

    // MODBUS_REGISTERS_MAPPING

which is replaced by the pin arrays the example expects:

    <pinSizeType> digitalOutputsPins[] = { ... };
    <pinSizeType> digitalInputsPins[] = { ... };
    <pinSizeType> analogOutputsPins[] = { ... };
    <pinSizeType> analogInputsPins[] = { ... };

Every PIN_SIZE_TYPE in the template is replaced by <pinSizeType>.

JSON format:

    {
      "name": "M-Duino 21+",
      "pinSizeType": "uint8_t",
      "digitalOutputs": ["Q0_0", "Q0_1"],
      "digitalInputs":  ["I0_0", "I0_1"],
      "analogOutputs":  ["A0_5"],
      "analogInputs":   ["I0_7", "I0_8"],
      "relays":         ["R0_1", "R0_2"],
      "ethernet":       true
    }

"relays" are written inside digitalOutputsPins as commented-out entries, so
users can uncomment them to expose the relays as coils.

Templates that include <Ethernet.h> are skipped for boards with "ethernet": false.

Usage:
    scripts/generate_example.py
"""

import json
import re
import sys
from pathlib import Path

PLACEHOLDER = "MODBUS_REGISTERS_MAPPING"
PLACEHOLDER_RE = re.compile(r"^([ \t]*)//[ \t]*" + PLACEHOLDER + r"[ \t]*$", re.MULTILINE)

# JSON key -> C array name used by the examples, in output order
ARRAYS = {
    "digitalOutputs": "digitalOutputsPins",
    "digitalInputs": "digitalInputsPins",
    "analogOutputs": "analogOutputsPins",
    "analogInputs": "analogInputsPins",
}
RELAYS = "relays"
PIN_LISTS = list(ARRAYS) + [RELAYS]
KNOWN_KEYS = set(PIN_LISTS) | {"name", "pinSizeType", "ethernet"}

PIN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$|^[0-9]+$")
PINS_PER_LINE = 8


def load_pins(path: Path) -> dict:
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        sys.exit(f"error: {path}: invalid JSON: {e}")
    if not isinstance(data, dict):
        sys.exit(f"error: {path}: top level must be an object")

    missing = KNOWN_KEYS - set(data)
    if missing:
        sys.exit(f"error: {path}: missing key(s): {', '.join(sorted(missing))}")
    unknown = set(data) - KNOWN_KEYS
    if unknown:
        sys.exit(f"error: {path}: unknown key(s): {', '.join(sorted(unknown))} "
                 f"(expected: {', '.join(sorted(KNOWN_KEYS))})")
    if not isinstance(data["name"], str) or not data["name"].strip():
        sys.exit(f"error: {path}: 'name' must be a non-empty string")
    if not isinstance(data["ethernet"], bool):
        sys.exit(f"error: {path}: 'ethernet' must be true or false")

    seen = {}
    for key in PIN_LISTS:
        pins = data[key]
        if not isinstance(pins, list):
            sys.exit(f"error: {path}: '{key}' must be a list")
        for pin in pins:
            if isinstance(pin, int):
                pin = str(pin)
            if not isinstance(pin, str) or not PIN_RE.match(pin):
                sys.exit(f"error: {path}: '{key}' has invalid pin {pin!r}")
            if pin in seen:
                sys.exit(f"error: {path}: pin {pin} used in both '{seen[pin]}' and '{key}'")
            seen[pin] = key
        data[key] = [str(p) for p in pins]
    return data


def pin_lines(pins: list, prefix: str, trailing_comma: bool) -> list:
    lines = [prefix + ", ".join(pins[i:i + PINS_PER_LINE]) + ","
             for i in range(0, len(pins), PINS_PER_LINE)]
    if lines and not trailing_comma:
        lines[-1] = lines[-1].rstrip(",")
    return lines


def render_mapping(data: dict, indent: str) -> str:
    lines = [f"{indent}// Pin mapping for {data['name']}"]
    for key, array in ARRAYS.items():
        pins = data[key]
        relays = data[RELAYS] if key == "digitalOutputs" else []
        if not pins and not relays:
            lines.append(f"{indent}{data['pinSizeType']} {array}[] = {{}};")
            continue
        lines.append(f"{indent}{data['pinSizeType']} {array}[] = {{")
        # Keep the trailing comma when relays follow, so uncommenting them is enough
        lines += pin_lines(pins, f"{indent}  ", trailing_comma=bool(relays))
        if relays:
            lines.append(f"{indent}  // Relays (uncomment to enable)")
            lines += pin_lines(relays, f"{indent}  // ", trailing_comma=False)
        lines.append(f"{indent}}};")
    return "\n".join(lines)


def generate(template: str, data: dict, template_name: str) -> str:
    matches = list(PLACEHOLDER_RE.finditer(template))
    if not matches:
        sys.exit(f"error: {template_name}: placeholder '// {PLACEHOLDER}' not found")
    if len(matches) > 1:
        sys.exit(f"error: {template_name}: placeholder '// {PLACEHOLDER}' found {len(matches)} times")

    missing = [a for a in ARRAYS.values() if a not in template]
    if missing:
        print(f"warning: {template_name} never references: {', '.join(missing)}", file=sys.stderr)

    m = matches[0]
    result = template[:m.start()] + render_mapping(data, m.group(1)) + template[m.end():]
    return result.replace("PIN_SIZE_TYPE", data["pinSizeType"])


ROOT = Path(__file__).resolve().parent.parent
SOURCES_DIR = ROOT / "source-examples"
COMBINATIONS_DIR = ROOT / "combinations-examples"
EXAMPLES_DIR = ROOT / "examples"


def main() -> None:
    if len(sys.argv) > 1:
        sys.exit(f"usage: {sys.argv[0]} (takes no arguments)")

    templates = sorted(p / f"{p.name}.ino" for p in SOURCES_DIR.iterdir()
                       if (p / f"{p.name}.ino").is_file())
    combinations = sorted(COMBINATIONS_DIR.rglob("*.json"))
    if not templates:
        sys.exit(f"error: no templates found in {SOURCES_DIR.relative_to(ROOT)}/")
    if not combinations:
        sys.exit(f"error: no .json files found in {COMBINATIONS_DIR.relative_to(ROOT)}/")

    for template_path in templates:
        template = template_path.read_text()
        example = template_path.stem
        needs_ethernet = "#include <Ethernet.h>" in template
        for pins_path in combinations:
            data = load_pins(pins_path)
            if needs_ethernet and not data["ethernet"]:
                continue
            result = generate(template, data, str(template_path.relative_to(ROOT)))
            rel = pins_path.relative_to(COMBINATIONS_DIR).with_suffix("")
            out = EXAMPLES_DIR / example / rel / f"{rel.name}.ino"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(result)
            print(out.relative_to(ROOT))


if __name__ == "__main__":
    main()
