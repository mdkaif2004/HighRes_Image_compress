import sys
import os
from io import BytesIO
from typing import Tuple
from PIL import Image, ImageOps

# Settings
TARGET_MAX_BYTES = 1_000_000  # 1 MB target
SMALL_SHRINK_RATIO = 0.90     # 10% reduction if < 1 MB
MIN_QUALITY = 25
MAX_QUALITY = 95
DOWNSCALE_STEP = 0.90
BACKGROUND = (255, 255, 255)  # white background for transparency
SUPPORTED_EXTS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tif', '.tiff'}

def is_image_file(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in SUPPORTED_EXTS

def has_alpha(img: Image.Image) -> bool:
    return img.mode in ("LA", "RGBA", "PA") or (img.mode == "P" and "transparency" in img.info)

def flatten_if_transparent(img: Image.Image) -> Image.Image:
    if not has_alpha(img):
        return img.convert("RGB")
    if img.mode in ("RGBA", "LA"):
        bg = Image.new("RGB", img.size, BACKGROUND)
        bg.paste(img.convert("RGBA"), mask=img.getchannel("A"))
        return bg
    return ImageOps.alpha_composite(Image.new("RGBA", img.size, BACKGROUND + (255,)), img.convert("RGBA")).convert("RGB")

def bytes_of_jpeg(img: Image.Image, quality: int) -> bytes:
    buf = BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=quality, optimize=True, subsampling="4:2:0")
    return buf.getvalue()

def binary_search_quality(img: Image.Image, target_bytes: int) -> Tuple[int, bytes]:
    lo, hi = MIN_QUALITY, MAX_QUALITY
    best_q, best_data = lo, bytes_of_jpeg(img, lo)
    if len(best_data) > target_bytes:
        return best_q, best_data
    if len(bytes_of_jpeg(img, hi)) <= target_bytes:
        return hi, bytes_of_jpeg(img, hi)
    while lo <= hi:
        mid = (lo + hi) // 2
        data = bytes_of_jpeg(img, mid)
        if len(data) <= target_bytes:
            best_q, best_data = mid, data
            lo = mid + 1
        else:
            hi = mid - 1
    return best_q, best_data

def downscale(img: Image.Image, factor: float) -> Image.Image:
    new_w = max(1, int(img.width * factor))
    new_h = max(1, int(img.height * factor))
    return img.resize((new_w, new_h), Image.LANCZOS)

def target_bytes_for_file(filesize: int) -> int:
    return TARGET_MAX_BYTES if filesize >= TARGET_MAX_BYTES else max(1, int(filesize * SMALL_SHRINK_RATIO))

def compress_one(in_file: str, out_file: str) -> Tuple[bool, str]:
    try:
        orig_bytes = os.path.getsize(in_file)
        with Image.open(in_file) as im:
            im.load()
            work = flatten_if_transparent(im)
    except Exception as e:
        return False, f"Error opening image: {e}"

    target_bytes = target_bytes_for_file(orig_bytes)
    q, data = binary_search_quality(work, target_bytes)

    attempt = 0
    while len(data) > target_bytes and attempt < 12:
        work = downscale(work, DOWNSCALE_STEP)
        q, data = binary_search_quality(work, target_bytes)
        attempt += 1

    if orig_bytes < TARGET_MAX_BYTES and len(data) >= orig_bytes:
        try:
            with open(in_file, "rb") as rf, open(out_file, "wb") as wf:
                wf.write(rf.read())
            return True, f"Kept original: {orig_bytes/1024:.1f} KB"
        except Exception as e:
            return False, f"Failed to copy original: {e}"

    try:
        os.makedirs(os.path.dirname(out_file), exist_ok=True)
        with open(out_file, "wb") as f:
            f.write(data)
        return True, f"{orig_bytes/1024:.1f} KB -> {len(data)/1024:.1f} KB at quality ~{q}"
    except Exception as e:
        return False, f"Error saving: {e}"

def compress_path(input_path: str, output_path: str) -> None:
    if os.path.isdir(input_path):
        os.makedirs(output_path, exist_ok=True)
        files = [f for f in os.listdir(input_path) if is_image_file(os.path.join(input_path, f))]
        if not files:
            print("No images found.")
            return
        for name in files:
            ok, msg = compress_one(os.path.join(input_path, name), os.path.join(output_path, os.path.splitext(name)[0] + ".jpg"))
            print(f"[{'OK' if ok else 'ERR'}] {name}: {msg}")
    else:
        if os.path.isdir(output_path):
            out_file = os.path.join(output_path, os.path.splitext(os.path.basename(input_path))[0] + ".jpg")
        else:
            out_file = output_path if output_path.lower().endswith(".jpg") else output_path + ".jpg"
        ok, msg = compress_one(input_path, out_file)
        print(f"[{'OK' if ok else 'ERR'}] {os.path.basename(input_path)}: {msg}\nSaved -> {out_file}")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python image_compressor.py INPUT_PATH OUTPUT_PATH")
        sys.exit(1)
    compress_path(sys.argv[1], sys.argv[2])
