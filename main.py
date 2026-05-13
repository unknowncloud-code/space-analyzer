import argparse
import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path

from tqdm import tqdm
from openai import OpenAI

from config import (
    INPUT_DIR, OUTPUT_DATA_DIR, OUTPUT_REPORTS_DIR,
    OPENAI_API_KEY, OPENAI_BASE_URL, MODEL_NAME,
    ANALYSIS_INTERVAL_MINUTES, FINDINGS_PROMPT,
)
from analyzer import SpaceAnalyzer
from data_processor import DataProcessor
from visualizer import Visualizer
from report_generator import ReportGenerator
from utils import scan_images, parse_timestamp_from_filename, ensure_dir

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("space_analyzer.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)


def _sort_images_by_timestamp(image_paths: list[Path]) -> list[Path]:
    def sort_key(p: Path) -> str:
        dt = parse_timestamp_from_filename(p.name)
        return dt.isoformat() if dt else p.name
    return sorted(image_paths, key=sort_key)


def _filter_images_by_start(images: list[Path], start_date: str | None) -> list[Path]:
    if not start_date:
        return images
    try:
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
    except ValueError:
        logger.warning(f"起始日期格式无效: {start_date}，应为 YYYY-MM-DD")
        return images
    filtered = []
    for img in images:
        dt = parse_timestamp_from_filename(img.name)
        if dt and dt.date() >= start_dt.date():
            filtered.append(img)
    logger.info(f"起始日期筛选: {len(images)} → {len(filtered)} 张")
    return filtered


def run_analyze(
    input_dir: Path,
    output_dir: Path,
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    start_date: str | None = None,
    interval: int | None = None,
) -> list[dict]:
    images = scan_images(input_dir)
    if not images:
        logger.error(f"在 {input_dir} 中未找到图片文件")
        return []

    images = _sort_images_by_timestamp(images)
    images = _filter_images_by_start(images, start_date)
    if not images:
        logger.error("筛选后无图片可分析")
        return []

    logger.info(f"发现 {len(images)} 张图片（已按时间排序），开始分析...")
    analyzer = SpaceAnalyzer(api_key=api_key, base_url=base_url, model=model)

    output_dir = ensure_dir(output_dir)
    results = []
    cached_count = 0

    pbar = tqdm(images, desc="分析图片", unit="张", ncols=100,
                bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]")

    for image_path in pbar:
        pbar.set_postfix_str(image_path.name)
        result = analyzer.analyze_single_image(image_path)
        if result:
            results.append(result)
            analyzer._save_single_result(result, output_dir)
            if result.get("from_cache"):
                cached_count += 1

        if images.index(image_path) < len(images) - 1:
            time.sleep(1.0)

    pbar.close()

    all_results_path = output_dir / "all_results.json"
    with open(all_results_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    api_count = len(results) - cached_count
    logger.info(f"分析完成: {len(results)}/{len(images)} 成功 (API={api_count}, 缓存={cached_count})")
    return results


def generate_findings(
    statistics: dict,
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
) -> list[str]:
    key = api_key or OPENAI_API_KEY
    url = base_url or OPENAI_BASE_URL
    mdl = model or MODEL_NAME

    if not key:
        logger.warning("未设置接口密钥，跳过核心发现生成")
        return []

    try:
        client = OpenAI(api_key=key, base_url=url)
        prompt = FINDINGS_PROMPT.format(statistics_json=json.dumps(statistics, ensure_ascii=False, indent=1))

        response = client.chat.completions.create(
            model=mdl,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.3,
        )

        content = response.choices[0].message.content
        if not content:
            return []

        findings = [line.strip() for line in content.strip().split("\n") if line.strip()]
        findings = [f.lstrip("0123456789.-、) ") for f in findings]
        logger.info(f"核心发现生成完成: {len(findings)} 条")
        return findings
    except Exception as e:
        logger.error(f"核心发现生成失败: {e}")
        return []


def run_pipeline(
    input_dir: Path,
    output_data_dir: Path,
    output_reports_dir: Path,
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    start_date: str | None = None,
    interval: int | None = None,
):
    pipeline_start = time.time()

    logger.info("=" * 60)
    logger.info("非正式学习空间行为分析系统")
    logger.info("=" * 60)

    # ── 第1步：分析图片 ──
    logger.info("[1/5] 分析图片...")
    step_start = time.time()
    results = run_analyze(
        input_dir, output_data_dir,
        api_key=api_key, base_url=base_url, model=model,
        start_date=start_date, interval=interval,
    )
    if not results:
        logger.error("分析未产生结果，终止流程")
        return
    logger.info(f"[1/5] 完成 ({time.time() - step_start:.1f}s)")

    # ── 第2步：数据统计 ──
    logger.info("[2/5] 数据统计...")
    step_start = time.time()
    processor = DataProcessor()
    processor.load_results(output_data_dir)
    statistics = processor.compute_statistics()
    processor.save_statistics()
    processor.save_raw_excel()
    logger.info(f"[2/5] 完成 ({time.time() - step_start:.1f}s)")

    # ── 第3步：生成图表 ──
    logger.info("[3/5] 生成图表...")
    step_start = time.time()
    visualizer = Visualizer(output_dir=output_reports_dir / "charts")
    chart_paths = visualizer.generate_all_charts(processor)
    logger.info(f"[3/5] 完成 ({time.time() - step_start:.1f}s)")

    # ── 第4步：生成核心发现 ──
    logger.info("[4/5] 生成核心发现...")
    step_start = time.time()
    findings = generate_findings(statistics, api_key=api_key, base_url=base_url, model=model)
    logger.info(f"[4/5] 完成 ({time.time() - step_start:.1f}s)")

    # ── 第5步：生成HTML报告 ──
    logger.info("[5/5] 生成HTML报告...")
    step_start = time.time()

    detail_rows = []
    if processor.df is not None and not processor.df.empty:
        for _, row in processor.df.iterrows():
            behaviors = row.get("behaviors", [])
            furniture = row.get("furniture_usage", [])
            detail_rows.append({
                "timestamp": str(row["timestamp"]),
                "people_count": int(row["people_count"]),
                "density_level": row.get("density_level", ""),
                "behaviors": "、".join(behaviors) if isinstance(behaviors, list) else str(behaviors),
                "spatial_distribution": row.get("spatial_distribution", ""),
                "furniture_usage": "、".join(furniture) if isinstance(furniture, list) else str(furniture),
                "interaction_level": row.get("interaction_level", ""),
                "notes": row.get("notes", ""),
            })

    total_seconds = int(time.time() - pipeline_start)
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    analysis_duration = f"{hours}h{minutes:02d}m{seconds:02d}s" if hours > 0 else f"{minutes}m{seconds:02d}s"

    report_gen = ReportGenerator(output_dir=output_reports_dir)
    html_path = report_gen.generate_html_report(
        statistics=statistics,
        chart_paths=chart_paths,
        detail_rows=detail_rows,
        findings=findings,
        analysis_duration=analysis_duration,
    )
    excel_path = report_gen.generate_excel_report(processor)
    logger.info(f"[5/5] 完成 ({time.time() - step_start:.1f}s)")

    # ── 完成 ──
    logger.info("=" * 60)
    logger.info("全部流程完成！")
    logger.info(f"  HTML报告: {html_path}")
    logger.info(f"  Excel数据: {excel_path}")
    logger.info(f"  统计数据: {output_data_dir / 'statistics.json'}")
    logger.info(f"  图表目录: {output_reports_dir / 'charts'}")
    logger.info(f"  总耗时: {analysis_duration}")
    logger.info("=" * 60)


def main():
    parser = argparse.ArgumentParser(
        description="非正式学习空间行为分析系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument("--input", type=str, default=str(INPUT_DIR),
                        help="输入图片目录 (默认: input_images/)")
    parser.add_argument("--output-data", type=str, default=str(OUTPUT_DATA_DIR),
                        help="分析数据输出目录 (默认: output_data/)")
    parser.add_argument("--output-reports", type=str, default=str(OUTPUT_REPORTS_DIR),
                        help="报告输出目录 (默认: output_reports/)")
    parser.add_argument("--interval", type=int, default=ANALYSIS_INTERVAL_MINUTES,
                        help=f"延时摄影间隔分钟数 (默认: {ANALYSIS_INTERVAL_MINUTES})")
    parser.add_argument("--start", type=str, default=None,
                        help="起始日期，格式 YYYY-MM-DD (默认: 不筛选)")
    parser.add_argument("--api-key", type=str, default=None,
                        help="接口密钥 (默认: 从.env读取)")
    parser.add_argument("--base-url", type=str, default=None,
                        help="接口地址 (默认: 从.env读取)")
    parser.add_argument("--model", type=str, default=None,
                        help="模型名称 (默认: qwen-vl-max)")
    parser.add_argument("--skip-analysis", action="store_true",
                        help="跳过图片分析，直接用已有数据生成报告")

    args = parser.parse_args()

    if args.skip_analysis:
        logger.info("跳过分析，使用已有数据生成报告...")
        processor = DataProcessor()
        processor.load_results(Path(args.output_data))
        statistics = processor.compute_statistics()
        processor.save_statistics()
        processor.save_raw_excel()

        visualizer = Visualizer(output_dir=Path(args.output_reports) / "charts")
        chart_paths = visualizer.generate_all_charts(processor)

        findings = generate_findings(
            statistics,
            api_key=args.api_key, base_url=args.base_url, model=args.model,
        )

        detail_rows = []
        if processor.df is not None and not processor.df.empty:
            for _, row in processor.df.iterrows():
                behaviors = row.get("behaviors", [])
                furniture = row.get("furniture_usage", [])
                detail_rows.append({
                    "timestamp": str(row["timestamp"]),
                    "people_count": int(row["people_count"]),
                    "density_level": row.get("density_level", ""),
                    "behaviors": "、".join(behaviors) if isinstance(behaviors, list) else str(behaviors),
                    "spatial_distribution": row.get("spatial_distribution", ""),
                    "furniture_usage": "、".join(furniture) if isinstance(furniture, list) else str(furniture),
                    "interaction_level": row.get("interaction_level", ""),
                    "notes": row.get("notes", ""),
                })

        report_gen = ReportGenerator(output_dir=Path(args.output_reports))
        html_path = report_gen.generate_html_report(
            statistics=statistics,
            chart_paths=chart_paths,
            detail_rows=detail_rows,
            findings=findings,
            analysis_duration="使用已有数据",
        )
        logger.info(f"报告已生成: {html_path}")
    else:
        run_pipeline(
            input_dir=Path(args.input),
            output_data_dir=Path(args.output_data),
            output_reports_dir=Path(args.output_reports),
            api_key=args.api_key,
            base_url=args.base_url,
            model=args.model,
            start_date=args.start,
            interval=args.interval,
        )


if __name__ == "__main__":
    main()
