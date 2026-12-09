#!/usr/bin/env python3
"""Turn frames_*.json (base64 JPEGs + projected labels) into a YOLO dataset."""
import base64
import glob
import json
import os
import random
import sys

ROOT = os.path.join(os.path.dirname(__file__), "yolo_data")
YAML_PATH = sys.argv[1] if len(sys.argv) > 1 else "/data"
frames = []
for fn in sorted(glob.glob(os.path.join(os.path.dirname(__file__), "frames_*.json"))):
    frames.extend(json.load(open(fn)))

random.Random(7).shuffle(frames)
n_val = max(1, int(0.15 * len(frames)))
splits = {"train": frames[n_val:], "val": frames[:n_val]}

for split, items in splits.items():
    idir = os.path.join(ROOT, "images", split)
    ldir = os.path.join(ROOT, "labels", split)
    os.makedirs(idir, exist_ok=True)
    os.makedirs(ldir, exist_ok=True)
    for i, f in enumerate(items):
        img = f["img"].split(",", 1)[1]
        name = f"{split}_{i:04d}"
        with open(os.path.join(idir, name + ".jpg"), "wb") as fh:
            fh.write(base64.b64decode(img))
        with open(os.path.join(ldir, name + ".txt"), "w") as fh:
            fh.write("\n".join(f["labels"]))

with open(os.path.join(ROOT, "data.yaml"), "w") as fh:
    fh.write(f"""path: {YAML_PATH}
train: images/train
val: images/val
names:
  0: car
  1: bus
""")
print(f"train={len(splits['train'])} val={len(splits['val'])} -> {ROOT}")
