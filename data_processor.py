import json
import logging
from pathlib import Path

import pandas as pd
import numpy as np

from config import OUTPUT_DATA_DIR, ANALYSIS_INTERVAL_MINUTES

logger = logging.getLogger(__name__)


class DataProcessor:
    def __init__(self):
        self.df: pd.DataFrame | None = None
        self._statistics: dict | None = None

    def load_results(self, source: Path | str | list[dict]) -> pd.DataFrame:
        if isinstance(source, list):
            records = source
        elif isinstance(source, (Path, str)):
            source = Path(source)
            if source.is_dir():
                all_results = source / "all_results.json"
                if all_results.exists():
                    with open(all_results, "r", encoding="utf-8") as f:
                        records = json.load(f)
                else:
                    records = []
                    for json_file in sorted(source.glob("*.json")):
                        if json_file.name in ("all_results.json", "cache.json", "statistics.json"):
                            continue
                        with open(json_file, "r", encoding="utf-8") as f:
                            try:
                                data = json.load(f)
                                records.append(data)
                            except json.JSONDecodeError:
                                logger.warning(f"跳过无效JSON: {json_file.name}")
            elif source.is_file():
                with open(source, "r", encoding="utf-8") as f:
                    records = json.load(f)
            else:
                logger.error(f"数据源不存在: {source}")
                records = []
        else:
            records = []

        if not records:
            logger.warning("没有加载到任何数据")
            self.df = pd.DataFrame()
            return self.df

        self.df = pd.DataFrame(records)
        self._clean_data()
        self._statistics = None
        logger.info(f"加载 {len(self.df)} 条记录")
        return self.df

    def _clean_data(self):
        if self.df is None or self.df.empty:
            return

        drop_cols = [c for c in ["from_cache"] if c in self.df.columns]
        if drop_cols:
            self.df = self.df.drop(columns=drop_cols)

        self.df["timestamp"] = pd.to_datetime(self.df["timestamp"], errors="coerce")

        null_ts = self.df["timestamp"].isna()
        if null_ts.all():
            self.df["timestamp"] = pd.date_range("2024-01-01", periods=len(self.df), freq="5min")
        elif null_ts.any():
            self.df.loc[null_ts, "timestamp"] = pd.NaT
            self.df["timestamp"] = self.df["timestamp"].ffill().bfill()

        self.df = self.df.sort_values("timestamp").reset_index(drop=True)

        self.df["people_count"] = pd.to_numeric(self.df["people_count"], errors="coerce").fillna(0).astype(int)

        self.df["hour"] = self.df["timestamp"].dt.hour
        self.df["date"] = self.df["timestamp"].dt.date
        weekday_map = {
            "Monday": "周一", "Tuesday": "周二", "Wednesday": "周三",
            "Thursday": "周四", "Friday": "周五", "Saturday": "周六", "Sunday": "周日",
        }
        self.df["weekday"] = self.df["timestamp"].dt.day_name().map(weekday_map)
        self.df["is_weekend"] = self.df["timestamp"].dt.dayofweek >= 5
        self.df["day_type"] = self.df["is_weekend"].map({True: "周末", False: "工作日"})
        self.df["time_period"] = self.df["hour"].apply(self._get_time_period)

        for col in ["behaviors", "furniture_usage", "space_zones_used"]:
            if col in self.df.columns:
                self.df[col] = self.df[col].apply(
                    lambda x: x if isinstance(x, list) else [x] if pd.notna(x) else []
                )

        if "group_sizes" in self.df.columns:
            self.df["group_sizes"] = self.df["group_sizes"].apply(
                lambda x: x if isinstance(x, dict) else {}
            )
            self.df["solo_count"] = self.df["group_sizes"].apply(
                lambda x: max(0, int(x.get("solo", 0)))
            )
            self.df["pair_count"] = self.df["group_sizes"].apply(
                lambda x: max(0, int(x.get("pair", 0)))
            )
            self.df["small_group_count"] = self.df["group_sizes"].apply(
                lambda x: max(0, int(x.get("small_group", 0)))
            )
            self.df["large_group_count"] = self.df["group_sizes"].apply(
                lambda x: max(0, int(x.get("large_group", 0)))
            )

    @staticmethod
    def _get_time_period(hour: int) -> str:
        if 6 <= hour < 9:
            return "早晨"
        elif 9 <= hour < 12:
            return "上午"
        elif 12 <= hour < 14:
            return "午间"
        elif 14 <= hour < 17:
            return "下午"
        elif 17 <= hour < 20:
            return "傍晚"
        else:
            return "夜间"

    def _count_list_column(self, column: str) -> dict:
        if column not in self.df.columns:
            return {}
        all_items = self.df[column].explode()
        return all_items.value_counts().to_dict()

    # ──────────────────────────────────────────────
    # 统计指标
    # ──────────────────────────────────────────────

    def get_hourly_avg_people(self) -> dict:
        if self.df is None or self.df.empty:
            return {}
        return self.df.groupby("hour")["people_count"].mean().round(1).to_dict()

    def get_daily_curve(self) -> dict:
        if self.df is None or self.df.empty:
            return {}
        curve = self.df.groupby("hour")["people_count"].mean().round(1)
        return {int(k): v for k, v in curve.items()}

    def get_peak_hours(self, top_n: int = 3) -> list[dict]:
        if self.df is None or self.df.empty:
            return []
        hourly_avg = self.df.groupby("hour")["people_count"].mean().round(1)
        peaks = hourly_avg.nlargest(top_n)
        return [
            {"hour": int(h), "avg_people": v}
            for h, v in peaks.items()
        ]

    def get_behavior_stats(self) -> dict:
        if self.df is None or self.df.empty:
            return {}
        freq = self._count_list_column("behaviors")
        total_mentions = sum(freq.values())
        if total_mentions == 0:
            return {"frequency": freq, "proportion": {}}
        proportion = {k: round(v / total_mentions * 100, 1) for k, v in freq.items()}
        return {"frequency": freq, "proportion": proportion}

    def get_space_utilization(self) -> dict:
        if self.df is None or self.df.empty:
            return {}
        total = len(self.df)
        occupied = int((self.df["people_count"] > 0).sum())
        empty = total - occupied
        return {
            "total_frames": total,
            "occupied_frames": occupied,
            "empty_frames": empty,
            "utilization_rate": round(occupied / total * 100, 1) if total > 0 else 0,
        }

    def get_weekday_weekend_comparison(self) -> dict:
        if self.df is None or self.df.empty:
            return {}
        if "is_weekend" not in self.df.columns:
            return {}

        has_weekend = self.df["is_weekend"].any()
        has_weekday = ~self.df["is_weekend"].any() is False and (~self.df["is_weekend"]).any()
        if not (has_weekend and has_weekday):
            return {"available": False, "reason": "数据仅包含工作日或仅包含周末"}

        weekday_df = self.df[~self.df["is_weekend"]]
        weekend_df = self.df[self.df["is_weekend"]]

        return {
            "available": True,
            "weekday": {
                "avg_people": round(weekday_df["people_count"].mean(), 1),
                "max_people": int(weekday_df["people_count"].max()),
                "total_frames": len(weekday_df),
                "utilization_rate": round((weekday_df["people_count"] > 0).sum() / len(weekday_df) * 100, 1),
            },
            "weekend": {
                "avg_people": round(weekend_df["people_count"].mean(), 1),
                "max_people": int(weekend_df["people_count"].max()),
                "total_frames": len(weekend_df),
                "utilization_rate": round((weekend_df["people_count"] > 0).sum() / len(weekend_df) * 100, 1),
            },
        }

    def get_solo_vs_social(self) -> dict:
        if self.df is None or self.df.empty:
            return {}

        if "solo_count" not in self.df.columns:
            solo_behaviors = {"独立学习", "阅读", "使用电脑", "使用手机", "书写记录"}
            social_behaviors = {"小组讨论", "交谈", "站立交流"}

            all_behaviors = self.df["behaviors"].explode()
            total = len(all_behaviors)
            if total == 0:
                return {"solo_ratio": 0, "social_ratio": 0}

            solo_count = sum(1 for b in all_behaviors if b in solo_behaviors)
            social_count = sum(1 for b in all_behaviors if b in social_behaviors)
            denom = solo_count + social_count if (solo_count + social_count) > 0 else 1
            return {
                "solo_count": solo_count,
                "social_count": social_count,
                "solo_ratio": round(solo_count / denom * 100, 1),
                "social_ratio": round(social_count / denom * 100, 1),
            }

        total_solo = int(self.df["solo_count"].sum())
        total_social_people = (
            int(self.df["pair_count"].sum()) * 2
            + int(self.df["small_group_count"].sum()) * 4
            + int(self.df["large_group_count"].sum()) * 6
        )
        total = total_solo + total_social_people
        if total == 0:
            return {"solo_ratio": 0, "social_ratio": 0}

        return {
            "solo_count": total_solo,
            "social_count": total_social_people,
            "solo_ratio": round(total_solo / total * 100, 1),
            "social_ratio": round(total_social_people / total * 100, 1),
        }

    # ──────────────────────────────────────────────
    # 停留时间估算
    # ──────────────────────────────────────────────

    def estimate_dwell_time(self) -> dict:
        if self.df is None or self.df.empty:
            return {}

        interval = ANALYSIS_INTERVAL_MINUTES
        df = self.df.copy()

        df["density_group"] = (df["density_level"] != df["density_level"].shift()).cumsum()

        segments = []
        for _, group in df.groupby("density_group"):
            density = group["density_level"].iloc[0]
            frame_count = len(group)
            duration_minutes = frame_count * interval
            start_time = group["timestamp"].iloc[0]
            end_time = group["timestamp"].iloc[-1]
            avg_people = round(group["people_count"].mean(), 1)
            segments.append({
                "density_level": density,
                "start_time": str(start_time),
                "end_time": str(end_time),
                "frame_count": frame_count,
                "duration_minutes": duration_minutes,
                "avg_people": avg_people,
            })

        density_dwell = {}
        for seg in segments:
            level = seg["density_level"]
            if level not in density_dwell:
                density_dwell[level] = {"total_minutes": 0, "segment_count": 0, "total_frames": 0}
            density_dwell[level]["total_minutes"] += seg["duration_minutes"]
            density_dwell[level]["segment_count"] += 1
            density_dwell[level]["total_frames"] += seg["frame_count"]

        for level in density_dwell:
            sc = density_dwell[level]["segment_count"]
            density_dwell[level]["avg_duration_minutes"] = round(
                density_dwell[level]["total_minutes"] / sc, 1
            ) if sc > 0 else 0

        return {
            "interval_minutes": interval,
            "segments": segments,
            "density_dwell_summary": density_dwell,
        }

    # ──────────────────────────────────────────────
    # 综合统计
    # ──────────────────────────────────────────────

    def compute_statistics(self) -> dict:
        if self.df is None or self.df.empty:
            return {}

        if self._statistics is not None:
            return self._statistics

        self._statistics = {
            "overview": {
                "total_images": len(self.df),
                "date_range": f"{self.df['timestamp'].min()} ~ {self.df['timestamp'].max()}",
                "total_people_observed": int(self.df["people_count"].sum()),
                "avg_people": round(self.df["people_count"].mean(), 1),
                "max_people": int(self.df["people_count"].max()),
                "min_people": int(self.df["people_count"].min()),
                "density_distribution": self.df["density_level"].value_counts().to_dict(),
                "spatial_distribution": self.df["spatial_distribution"].value_counts().to_dict(),
                "interaction_distribution": self.df["interaction_level"].value_counts().to_dict(),
            },
            "hourly_avg_people": self.get_hourly_avg_people(),
            "daily_curve": self.get_daily_curve(),
            "peak_hours": self.get_peak_hours(),
            "behavior_stats": self.get_behavior_stats(),
            "space_utilization": self.get_space_utilization(),
            "weekday_weekend_comparison": self.get_weekday_weekend_comparison(),
            "solo_vs_social": self.get_solo_vs_social(),
            "dwell_time_estimation": self.estimate_dwell_time(),
            "furniture_frequency": self._count_list_column("furniture_usage"),
            "space_zones_frequency": self._count_list_column("space_zones_used"),
            "time_period_avg_people": self.df.groupby("time_period")["people_count"]
                .mean().round(1).to_dict(),
        }

        return self._statistics

    # ──────────────────────────────────────────────
    # 保存
    # ──────────────────────────────────────────────

    def save_statistics(self, output_path: Path | None = None) -> Path:
        stats = self.compute_statistics()
        if not stats:
            raise ValueError("没有统计数据可保存")

        output_path = output_path or OUTPUT_DATA_DIR / "statistics.json"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        def _make_serializable(obj):
            if isinstance(obj, dict):
                return {str(k): _make_serializable(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [_make_serializable(v) for v in obj]
            elif isinstance(obj, (np.integer,)):
                return int(obj)
            elif isinstance(obj, (np.floating,)):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, pd.Timestamp):
                return str(obj)
            return obj

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(_make_serializable(stats), f, ensure_ascii=False, indent=2)

        logger.info(f"统计数据已保存: {output_path}")
        return output_path

    def save_raw_excel(self, output_path: Path | None = None) -> Path:
        if self.df is None or self.df.empty:
            raise ValueError("没有数据可导出")

        output_path = output_path or OUTPUT_DATA_DIR / "raw_data.xlsx"
        output_path.parent.mkdir(parents=True, exist_ok=True)

        export_df = self.df.copy()

        list_cols = [c for c in ["behaviors", "furniture_usage", "space_zones_used"] if c in export_df.columns]
        for col in list_cols:
            export_df[col] = export_df[col].apply(lambda x: "、".join(x) if isinstance(x, list) else str(x))

        if "group_sizes" in export_df.columns:
            export_df["group_sizes"] = export_df["group_sizes"].apply(
                lambda x: json.dumps(x, ensure_ascii=False) if isinstance(x, dict) else str(x)
            )

        str_cols = [c for c in ["date"] if c in export_df.columns]
        for col in str_cols:
            export_df[col] = export_df[col].astype(str)

        with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
            export_df.to_excel(writer, sheet_name="原始明细", index=False)

            hourly = self.df.groupby("hour").agg(
                avg_people=("people_count", "mean"),
                max_people=("people_count", "max"),
                min_people=("people_count", "min"),
                frame_count=("people_count", "count"),
            ).round(1).reset_index()
            hourly.to_excel(writer, sheet_name="时段统计", index=False)

            period_order = ["早晨", "上午", "午间", "下午", "傍晚", "夜间"]
            period_stats = self.df.groupby("time_period").agg(
                avg_people=("people_count", "mean"),
                max_people=("people_count", "max"),
                frame_count=("people_count", "count"),
            ).round(1).reset_index()
            period_stats["time_period"] = pd.Categorical(
                period_stats["time_period"], categories=period_order, ordered=True
            )
            period_stats = period_stats.sort_values("time_period").reset_index(drop=True)
            period_stats.to_excel(writer, sheet_name="时间段统计", index=False)

            if "is_weekend" in self.df.columns:
                day_comparison = self.df.groupby("day_type").agg(
                    avg_people=("people_count", "mean"),
                    max_people=("people_count", "max"),
                    frame_count=("people_count", "count"),
                ).round(1).reset_index()
                day_comparison.to_excel(writer, sheet_name="工作日vs周末", index=False)

        logger.info(f"Excel已导出: {output_path}")
        return output_path

    def save_all(self, output_dir: Path | None = None) -> dict[str, Path]:
        output_dir = output_dir or OUTPUT_DATA_DIR
        output_dir.mkdir(parents=True, exist_ok=True)

        paths = {}
        paths["statistics"] = self.save_statistics(output_dir / "statistics.json")
        paths["raw_data"] = self.save_raw_excel(output_dir / "raw_data.xlsx")

        logger.info(f"全部数据已保存: {list(paths.keys())}")
        return paths

    # ──────────────────────────────────────────────
    # 兼容旧接口
    # ──────────────────────────────────────────────

    def get_summary(self) -> dict:
        return self.compute_statistics().get("overview", {})

    def get_hourly_stats(self) -> pd.DataFrame:
        if self.df is None or self.df.empty:
            return pd.DataFrame()
        return self.df.groupby("hour").agg(
            avg_people=("people_count", "mean"),
            max_people=("people_count", "max"),
            min_people=("people_count", "min"),
            count=("people_count", "count"),
        ).round(1).reset_index()

    def get_time_period_stats(self) -> pd.DataFrame:
        if self.df is None or self.df.empty:
            return pd.DataFrame()
        period_order = ["早晨", "上午", "午间", "下午", "傍晚", "夜间"]
        period_stats = self.df.groupby("time_period").agg(
            avg_people=("people_count", "mean"),
            max_people=("people_count", "max"),
            total_observations=("people_count", "count"),
        ).round(1).reset_index()
        period_stats["time_period"] = pd.Categorical(
            period_stats["time_period"], categories=period_order, ordered=True
        )
        return period_stats.sort_values("time_period").reset_index(drop=True)

    def get_behavior_timeline(self) -> pd.DataFrame:
        if self.df is None or self.df.empty:
            return pd.DataFrame()
        records = []
        for _, row in self.df.iterrows():
            for behavior in row.get("behaviors", []):
                records.append({
                    "timestamp": row["timestamp"],
                    "hour": row["hour"],
                    "behavior": behavior,
                })
        if not records:
            return pd.DataFrame()
        behavior_df = pd.DataFrame(records)
        return behavior_df.groupby(["hour", "behavior"]).size().reset_index(name="count")

    def get_density_timeline(self) -> pd.DataFrame:
        if self.df is None or self.df.empty:
            return pd.DataFrame()
        density_map = {"低": 1, "中": 2, "高": 3}
        df_copy = self.df.copy()
        df_copy["density_score"] = df_copy["density_level"].map(density_map).fillna(1).astype(int)
        return df_copy[["timestamp", "hour", "density_level", "density_score"]].copy()

    def export_to_excel(self, output_path: Path | None = None) -> Path:
        return self.save_raw_excel(output_path)
