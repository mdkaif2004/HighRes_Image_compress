# 🖼️ Python Image Compressor

A simple but powerful **Python-based image compressor** that:

- 📉 Compresses large images (≥ **1 MB**) down to **≤ 1 MB**
- 🔻 If smaller than 1 MB, only reduces size by ~**10%**
- 🧹 Removes metadata for smaller files
- 🎯 Maintains as much quality as possible using **binary search**
- 📏 Downscales images only if absolutely necessary
- 🎨 Converts non-JPEGs to JPEG (flattening transparency to white)

---

## 📦 Requirements

- Python 3.7+
- [Pillow](https://python-pillow.org) library

Install Pillow:
```bash
pip install pillow

