#!/bin/bash

# Whisper Transkription Script
# Usage: ./whisper-transcribe.sh <audio_file_path> <model>

AUDIO_FILE="$1"
MODEL="${2:-large-v3}"
OUTPUT_DIR="/data/shared/berichte"

/Users/steffenkraft/Library/Python/3.9/bin/whisper \
  "$AUDIO_FILE" \
  --model "$MODEL" \
  --model_dir /Users/steffenkraft/.cache/whisper \
  --language de \
  --output_format txt \
  --output_dir "$OUTPUT_DIR" \
  --device cpu

# Ausgabe: Pfad zur erstellten Datei
BASENAME=$(basename "$AUDIO_FILE" | sed 's/\.[^.]*$//')
echo "$OUTPUT_DIR/${BASENAME}.txt"
