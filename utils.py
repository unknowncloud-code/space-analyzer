import re
import io
import json
import base64
import hashlib
import logging
from datetime import datetime
from pathlib import Path

from PIL import Image

from config import MAX_IMAGE_SIZE_KB, MAX_IMAGE_DIMENSION, IMAGE_EXTENSIONS

logger = logging.getLogger(__name__)


def parse_timestamp_from_filename(filename: str) -> datetime | None:
    match = re.search(r"(\d{8})_(\d{4})", filename)
    if match:
        date_str = match.group(1)
        time_str = match.group(2)
        try:
            return datetime.strptime(f"{date_str}_{time_str}", "%Y%m%d_%H%M")
        except ValueError:
            pass

    match2 = re.search(r"(\d{4})-(\d{2})-(\d{2})", filename)
    if match2:
        date_part = f"{match2.group(1)}-{match2.group(2)}-{match2.group(3)}"
        time_match = re.search(r"(\d{2})[：:](\d{2})", filename)
        time_part = f" {time_match.group(1)}:{time_match.group(2)}" if time_match else ""
        try:
            return datetime.strptime(f"{date_part}{time_part}", "%Y-%m-%d %H:%M" if time_part else "%Y-%m-%d")
        except ValueError:
            pass

    match3 = re.search(r"(\d{4})(\d{2})(\d{2})", filename)
    if match3 and not match:
        try:
            return datetime.strptime(f"{match3.group(1)}{match3.group(2)}{match3.group(3)}", "%Y%m%d")
        except ValueError:
            pass

    return None


def compress_image(image_path: Path, max_size_kb: int = MAX_IMAGE_SIZE_KB,
                   max_dimension: int = MAX_IMAGE_DIMENSION) -> bytes:
    img = Image.open(image_path)

    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")

    if max(img.size) > max_dimension:
        ratio = max_dimension / max(img.size)
        new_size = (int(img.width * ratio), int(img.height * ratio))
        img = img.resize(new_size, Image.Resampling.LANCZOS)

    buffer = io.BytesIO()
    quality = 85
    img.save(buffer, format="JPEG", quality=quality)

    while buffer.tell() > max_size_kb * 1024 and quality > 30:
        buffer = io.BytesIO()
        quality -= 10
        img.save(buffer, format="JPEG", quality=quality)

    logger.debug(f"图片压缩完成: {image_path.name}, 质量={quality}, 大小={buffer.tell() / 1024:.1f}KB")
    return buffer.getvalue()


def encode_image_base64(image_path: Path) -> str:
    image_bytes = compress_image(image_path)
    return base64.b64encode(image_bytes).decode("utf-8")


def compute_file_md5(file_path: Path) -> str:
    md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            md5.update(chunk)
    return md5.hexdigest()


def scan_images(directory: Path) -> list[Path]:
    if not directory.exists():
        logger.error(f"图片目录不存在: {directory}")
        return []

    images = []
    for file_path in sorted(directory.iterdir()):
        if file_path.suffix.lower() in IMAGE_EXTENSIONS:
            images.append(file_path)

    logger.info(f"扫描到 {len(images)} 张图片")
    return images


def format_timestamp(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M")


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def safe_json_parse(text: str) -> dict | None:
    json_match = re.search(r"\{[\s\S]*\}", text)
    if not json_match:
        logger.warning("未在响应中找到JSON结构")
        return None

    try:
        return json.loads(json_match.group())
    except json.JSONDecodeError as e:
        logger.warning(f"JSON解析失败: {e}")
        return None


def load_cache(cache_path: Path) -> dict:
    if cache_path.exists():
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            logger.warning(f"缓存文件读取失败，将使用空缓存: {e}")
    return {}


def save_cache(cache: dict, cache_path: Path):
    ensure_dir(cache_path.parent)
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)
    logger.debug(f"缓存已保存: {cache_path} ({len(cache)} 条)")
