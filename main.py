import os
import shutil

src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "keyframes.jpg")
if not os.path.isfile(src):
    raise SystemExit("keyframes.jpg missing next to main.py")
out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
os.makedirs(out_dir, exist_ok=True)
out = os.path.join(out_dir, "entry.png")
shutil.copyfile(src, out)
size = os.path.getsize(out)
print(f"copied {src} ({os.path.getsize(src)} bytes) -> {out} ({size} bytes)")
print(out)
