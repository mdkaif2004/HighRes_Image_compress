import sys
import os
from io import BytesIO
from typing import Tuple
from PIL import Image

# SETTINGS
TARGET_MIN = 10_000   # 10 KB
TARGET_MAX = 30_000   # 30 KB
MIN_QUALITY = 20
MAX_QUALITY = 95
SUPPORTED_EXTS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tif', '.tiff'}
DPI = (300, 300)  # High DPI for print
DOWNSCALE_STEP = 0.9  # Reduce by 10% each attempt

def is_image_file(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in SUPPORTED_EXTS

def bytes_of_jpeg(img: Image.Image, quality: int) -> bytes:
    buf = BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=quality, dpi=DPI, optimize=True)
    return buf.getvalue()

def binary_search_quality(img: Image.Image) -> Tuple[int, bytes]:
    lo, hi = MIN_QUALITY, MAX_QUALITY
    best_q, best_data = hi, bytes_of_jpeg(img, hi)

    while lo <= hi:
        mid = (lo + hi) // 2
        data = bytes_of_jpeg(img, mid)
        size = len(data)

        if TARGET_MIN <= size <= TARGET_MAX:
            return mid, data
        elif size > TARGET_MAX:
            hi = mid - 1
        else:
            lo = mid + 1
            best_q, best_data = mid, data

    return best_q, best_data

def compress_with_downscale(img: Image.Image) -> Tuple[int, bytes, Tuple[int, int]]:
    while True:
        q, data = binary_search_quality(img)
        size = len(data)

        if TARGET_MIN <= size <= TARGET_MAX:
            return q, data, img.size

        # Downscale if still too big
        if size > TARGET_MAX:
            new_w = int(img.width * DOWNSCALE_STEP)
            new_h = int(img.height * DOWNSCALE_STEP)
            if new_w < 50 or new_h < 50:  # Prevent absurdly tiny images
                return q, data, img.size
            img = img.resize((new_w, new_h), Image.LANCZOS)
        else:
            # If already too small, stop
            return q, data, img.size

def compress_one(in_file: str, out_file: str) -> Tuple[bool, str]:
    try:
        with Image.open(in_file) as im:
            im.load()
            q, data, final_size = compress_with_downscale(im)

        os.makedirs(os.path.dirname(out_file), exist_ok=True)
        with open(out_file, "wb") as f:
            f.write(data)

        return True, f"{os.path.basename(in_file)} -> {len(data)/1024:.1f} KB, Q={q}, Size={final_size}"
    except Exception as e:
        return False, f"Error: {e}"

def compress_path(input_path: str, output_path: str):
    if os.path.isdir(input_path):
        os.makedirs(output_path, exist_ok=True)
        files = [f for f in os.listdir(input_path) if is_image_file(os.path.join(input_path, f))]
        for name in files:
            ok, msg = compress_one(os.path.join(input_path, name),
                                   os.path.join(output_path, os.path.splitext(name)[0] + ".jpg"))
            print(f"[{'OK' if ok else 'ERR'}] {msg}")
    else:
        if os.path.isdir(output_path):
            out_file = os.path.join(output_path, os.path.splitext(os.path.basename(input_path))[0] + ".jpg")
        else:
            out_file = output_path if output_path.lower().endswith(".jpg") else output_path + ".jpg"
        ok, msg = compress_one(input_path, out_file)
        print(f"[{'OK' if ok else 'ERR'}] {msg}")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python image_to_10_30kb.py INPUT_PATH OUTPUT_PATH")
        sys.exit(1)
    compress_path(sys.argv[1], sys.argv[2])
