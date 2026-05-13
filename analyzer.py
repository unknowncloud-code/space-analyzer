import json
import time
import logging
from pathlib import Path

from openai import OpenAI

from config import (
    OPENAI_API_KEY, OPENAI_BASE_URL, MODEL_NAME,
    API_REQUEST_DELAY, API_MAX_RETRIES, API_RETRY_DELAY,
    SYSTEM_PROMPT, USER_PROMPT, OUTPUT_DATA_DIR, CACHE_FILE,
    DENSITY_LEVELS, SPATIAL_DISTRIBUTIONS, INTERACTION_LEVELS,
    ANALYSIS_INTERVAL_MINUTES,
)
from utils import (
    encode_image_base64, parse_timestamp_from_filename, format_timestamp,
    safe_json_parse, ensure_dir, compute_file_md5, load_cache, save_cache,
)

logger = logging.getLogger(__name__)


class SpaceAnalyzer:
    def __init__(self, api_key: str | None = None, base_url: str | None = None,
                 model: str | None = None):
        self.api_key = api_key or OPENAI_API_KEY
        self.base_url = base_url or OPENAI_BASE_URL
        self.model = model or MODEL_NAME

        if not self.api_key:
            raise ValueError("未设置接口密钥，请在设置中配置")

        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        self.cache: dict = load_cache(CACHE_FILE)
        self._cache_dirty = False
        logger.info(f"SpaceAnalyzer初始化完成, model={self.model}, base_url={self.base_url}, 缓存={len(self.cache)}条")

    def analyze_single_image(self, image_path: Path) -> dict | None:
        logger.info(f"开始分析: {image_path.name}")

        file_md5 = compute_file_md5(image_path)
        if file_md5 in self.cache:
            logger.info(f"命中缓存，跳过API调用: {image_path.name} (md5={file_md5[:8]}...)")
            cached = dict(self.cache[file_md5])
            cached["from_cache"] = True
            return cached

        for attempt in range(1, API_MAX_RETRIES + 1):
            try:
                result = self._call_api(image_path)
                if result:
                    validated = self._validate_result(result, image_path)
                    if validated:
                        self._update_cache(file_md5, validated)
                        logger.info(f"分析完成: {image_path.name}, 人数={validated.get('people_count', '?')}")
                        return validated
                    else:
                        logger.warning(f"结果校验失败(第{attempt}次): {image_path.name}")
                else:
                    logger.warning(f"API返回空结果(第{attempt}次): {image_path.name}")
            except Exception as e:
                logger.error(f"分析出错(第{attempt}次): {image_path.name}, 错误={e}")

            if attempt < API_MAX_RETRIES:
                wait = API_RETRY_DELAY * attempt
                logger.info(f"等待 {wait}s 后重试...")
                time.sleep(wait)

        logger.error(f"分析失败，已达最大重试次数: {image_path.name}")
        return None

    def _call_api(self, image_path: Path) -> dict | None:
        base64_image = encode_image_base64(image_path)

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}",
                            },
                        },
                        {
                            "type": "text",
                            "text": USER_PROMPT,
                        },
                    ],
                },
            ],
            max_tokens=1000,
            temperature=0.1,
        )

        content = response.choices[0].message.content
        if not content:
            return None

        return safe_json_parse(content)

    def _validate_result(self, result: dict, image_path: Path) -> dict | None:
        try:
            dt = parse_timestamp_from_filename(image_path.name)
            if dt:
                result["timestamp"] = format_timestamp(dt)
            elif "timestamp" not in result or not result["timestamp"]:
                result["timestamp"] = ""

            people_count = result.get("people_count")
            if people_count is None:
                result["people_count"] = 0
            result["people_count"] = max(0, int(people_count))

            density = result.get("density_level", "")
            if density not in DENSITY_LEVELS:
                count = result["people_count"]
                if count == 0:
                    result["density_level"] = "低"
                elif count <= 3:
                    result["density_level"] = "低"
                elif count <= 8:
                    result["density_level"] = "中"
                else:
                    result["density_level"] = "高"

            distribution = result.get("spatial_distribution", "")
            if distribution not in SPATIAL_DISTRIBUTIONS:
                result["spatial_distribution"] = "混合"

            interaction = result.get("interaction_level", "")
            if interaction not in INTERACTION_LEVELS:
                result["interaction_level"] = "低互动"

            behaviors = result.get("behaviors", [])
            if not isinstance(behaviors, list):
                behaviors = [str(behaviors)]
            result["behaviors"] = [b for b in behaviors if b]

            furniture = result.get("furniture_usage", [])
            if not isinstance(furniture, list):
                furniture = [str(furniture)]
            result["furniture_usage"] = [f for f in furniture if f]

            group_sizes = result.get("group_sizes", {})
            if not isinstance(group_sizes, dict):
                group_sizes = {}
            result["group_sizes"] = {
                "solo": max(0, int(group_sizes.get("solo", 0))),
                "pair": max(0, int(group_sizes.get("pair", 0))),
                "small_group": max(0, int(group_sizes.get("small_group", 0))),
                "large_group": max(0, int(group_sizes.get("large_group", 0))),
            }

            space_zones = result.get("space_zones_used", [])
            if not isinstance(space_zones, list):
                space_zones = [str(space_zones)]
            result["space_zones_used"] = [z for z in space_zones if z]

            result.setdefault("notes", "")
            result["source_file"] = image_path.name
            result["from_cache"] = False

            return result
        except Exception as e:
            logger.error(f"校验结果时出错: {e}")
            return None

    def _update_cache(self, md5_key: str, result: dict):
        cache_entry = {k: v for k, v in result.items() if k != "from_cache"}
        self.cache[md5_key] = cache_entry
        self._cache_dirty = True
        save_cache(self.cache, CACHE_FILE)
        logger.debug(f"缓存已更新: md5={md5_key[:8]}...")

    def batch_analyze(self, image_paths: list[Path], output_dir: Path | None = None) -> list[dict]:
        output_dir = ensure_dir(output_dir or OUTPUT_DATA_DIR)
        results = []
        total = len(image_paths)
        cached_count = 0

        for i, image_path in enumerate(image_paths, 1):
            logger.info(f"进度: [{i}/{total}] {image_path.name}")

            result = self.analyze_single_image(image_path)
            if result:
                results.append(result)
                self._save_single_result(result, output_dir)
                if result.get("from_cache"):
                    cached_count += 1

            if i < total:
                time.sleep(API_REQUEST_DELAY)

        all_results_path = output_dir / "all_results.json"
        with open(all_results_path, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        api_count = len(results) - cached_count
        logger.info(f"批量分析完成: 共 {len(results)}/{total} 张成功 (API调用={api_count}, 缓存命中={cached_count})")
        logger.info(f"结果保存至 {all_results_path}")

        return results

    def _save_single_result(self, result: dict, output_dir: Path):
        filename = Path(result["source_file"]).stem + ".json"
        filepath = output_dir / filename
        save_data = {k: v for k, v in result.items() if k != "from_cache"}
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(save_data, f, ensure_ascii=False, indent=2)

    def clear_cache(self):
        self.cache.clear()
        self._cache_dirty = False
        if CACHE_FILE.exists():
            CACHE_FILE.unlink()
        logger.info("缓存已清空")
