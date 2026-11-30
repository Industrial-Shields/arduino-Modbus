#!/usr/bin/env bash
# Compile every generated example in examples/<Example>/<Family>/<Model>/ with arduino-cli,
# 4 at a time. Stops at the first failure and exits non-zero. Ardbox Q is skipped.
# Set VENDOR if the boards package uses another name.
#
#   scripts/compile_examples.sh

set -euo pipefail

VENDOR="${VENDOR:-industrialshields}"
JOBS=4
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

fqbn() {  # $1 = family, $2 = model (lowercase)
	case "$1" in
	MDuinoPlus)         echo "$VENDOR:avr:mduino:cpu=mduino${2}plus" ;;
	MDuinoPlusDALI)     echo "$VENDOR:avr:mduinodali:cpu=mduino${2}plusdali" ;;
	MDuinoPlusWiFi)     echo "$VENDOR:avr:mduinowifi:cpu=mduino${2}pluswifi" ;;
	MDuinoPlusGPRS)     echo "$VENDOR:avr:mduinogprs:cpu=mduino${2}plusgprs" ;;
	MDuinoPlusLoRa)     echo "$VENDOR:avr:mduinolora:cpu=mduino${2}pluslora" ;;
	MDuinoPlusWiFiGPRS) echo "$VENDOR:avr:mduinowifigprs:cpu=mduino${2}pluswifigprs" ;;
	ESP32PLC)           echo "$VENDOR:esp32:esp32plc:cpu=esp32plc${2}" ;;
	PLC14IOS)           echo "$VENDOR:esp32:plc14ios:cpu=plc14ios" ;;
	PLC10IOS)           [ "$2" = relay ] && echo "$VENDOR:esp32:plc10ios:cpu=plc10iosr" || echo "$VENDOR:esp32:plc10ios:cpu=plc10ios" ;;
	Ardbox)             echo "$VENDOR:avr:ardbox:cpu=ardbox${2}hfplus485" ;;
	Spartan)            echo "$VENDOR:avr:spartan:cpu=spartan${2}" ;;
	Other)              echo "$VENDOR:avr:mduino:cpu=mduino21plus" ;;
	*)                  echo "error: no FQBN for family $1" >&2; exit 1 ;;
	esac
}

# The board package's own RS485/RS232 libraries are passed with --library (top priority),
# so they win over other libraries that also provide RS485.h/RS232.h (e.g. ArduinoRS485)
DATA_DIR="$(arduino-cli config get directories.data)"
USER_DIR="$(arduino-cli config get directories.user)"
core_libraries() {  # $1 = arch; board manager install (newest version), else sketchbook hardware/
	{ ls -d "$DATA_DIR/packages/$VENDOR/hardware/$1"/*/libraries 2>/dev/null | sort -V | tail -n 1
	  ls -d "$USER_DIR/hardware/$VENDOR/$1/libraries" 2>/dev/null; } | head -n 1 || true
}
serial_libraries() {  # $1 = core libraries/ dir; comma-separated roots of the libraries with RS485.h/RS232.h
	find "$1" -maxdepth 3 \( -name RS485.h -o -name RS232.h \) | while IFS= read -r header; do
		dir="$(dirname "$header")"
		[ "$(basename "$dir")" = src ] && dir="$(dirname "$dir")"
		echo "$dir"
	done | sort -u | paste -sd, -
}

# One "<fqbn>\t<libraries>\t<sketch dir>" line per example
jobs=""
while IFS= read -r ino; do
	rel="${ino#"$ROOT"/examples/}"            # <Example>/<Family>[/<Model>]/<name>.ino
	family="$(echo "$rel" | cut -d/ -f2)"
	[ "$family" = ArdboxQ ] && continue
	model="$(basename "$ino" .ino | tr '[:upper:]' '[:lower:]')"
	board="$(fqbn "$family" "$model")"
	arch="$(echo "$board" | cut -d: -f2)"
	libs="$(core_libraries "$arch")"
	if [ -z "$libs" ]; then
		echo "error: $VENDOR:$arch core not found in $DATA_DIR or $USER_DIR/hardware (needed by $rel)" >&2
		exit 1
	fi
	# Skip boards the installed core doesn't have (e.g. ones that only exist in the old core)
	id="$(echo "$board" | cut -d: -f3)"; cpu="${board##*cpu=}"
	if ! grep -q "^$id\.menu\.cpu\.$cpu=" "$(dirname "$libs")/boards.txt"; then
		echo "SKIP $(dirname "$ino") ($board not in installed core)"
		continue
	fi
	jobs+="$board"$'\t'"$(serial_libraries "$libs")"$'\t'"$(dirname "$ino")"$'\n'
done < <(find "$ROOT/examples" -mindepth 3 -name '*.ino' | sort)

# Each job prints its output in one block when done. A failure exits 255, which makes
# xargs stop starting new jobs and exit non-zero.
printf '%s' "$jobs" | ROOT="$ROOT" xargs -d '\n' -n 1 -P "$JOBS" bash -c '
	IFS=$'"'"'\t'"'"' read -r board libs dir <<< "$0"
	out="$(arduino-cli compile --fqbn "$board" --library "$ROOT${libs:+,$libs}" "$dir" 2>&1)" || {
		printf "FAIL %s (%s)\n%s\n" "$dir" "$board" "$out"
		exit 255
	}
	echo "OK   $dir ($board)"
'
echo "All examples compiled"
