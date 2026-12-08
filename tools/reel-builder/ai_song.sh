#!/bin/bash
# Make a song with ACE-Step 1.5 (free, MIT license) running on the CPU via acestep.cpp.
# Usage: ./ai_song.sh WORK_DIR "caption" DURATION_SECONDS [BPM] [KEY]
# Output: WORK_DIR/acestep.cpp/examples/song00.mp3 (about 3-4 min per song on 4 CPU cores).
# Needs network access to github.com (public clone), huggingface.co and us.aws.cdn.hf.co.
set -eu
WORK="$1"; CAPTION="$2"; DUR="$3"; BPM="${4:-80}"; KEY="${5:-D major}"
mkdir -p "$WORK" && cd "$WORK"
if [ ! -d acestep.cpp ]; then
  git clone -q --depth 1 --recurse-submodules --shallow-submodules https://github.com/ServeurpersoCom/acestep.cpp
fi
cd acestep.cpp
if [ ! -x build/ace-synth ]; then
  apt-get install -y -q libopenblas-dev cmake build-essential >/dev/null
  mkdir -p build && (cd build && cmake .. -DGGML_BLAS=ON -DGGML_BLAS_VENDOR=OpenBLAS >/dev/null && cmake --build . --config Release -j"$(nproc)" >/dev/null)
fi
pip install -q -U huggingface_hub >/dev/null 2>&1 || true
HF_HUB_DISABLE_XET=1 ./models.sh --lm 1.7B >/dev/null   # ~5.3 GB, skipped if present
cd examples
python3 - "$CAPTION" "$DUR" "$BPM" "$KEY" <<'PY'
import json, sys
cap, dur, bpm, key = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
json.dump({"lm_model": "acestep-5Hz-lm-1.7B-Q8_0.gguf", "synth_model": "acestep-v15-turbo-Q8_0.gguf",
           "caption": cap, "lyrics": "[Instrumental]", "duration": dur, "bpm": bpm, "keyscale": key,
           "timesignature": "4", "inference_steps": 8, "guidance_scale": 1.0, "shift": 3.0},
          open("song.json", "w"), indent=2)
PY
../build/ace-lm --models ../models --request song.json >/dev/null 2>&1
../build/ace-synth --models ../models --request song0.json >/dev/null 2>&1
echo "wrote $PWD/song00.mp3"
