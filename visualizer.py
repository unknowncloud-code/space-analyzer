import logging
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import matplotlib.ticker as ticker
import seaborn as sns
import pandas as pd
import numpy as np

from config import CHART_STYLE, CHARTS_DIR, ACADEMIC_COLORS, BEHAVIOR_CATEGORIES_COLORED

logger = logging.getLogger(__name__)


class Visualizer:
    def __init__(self, output_dir: Path | None = None):
        self.output_dir = Path(output_dir) if output_dir else CHARTS_DIR
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self._setup_style()

    def _setup_style(self):
        font_family = CHART_STYLE["font_family"]
        available_fonts = [f.name for f in fm.fontManager.ttflist]

        font_candidates = [font_family, "Microsoft YaHei", "Arial Unicode MS", "SimSun", "KaiTi"]
        for font in font_candidates:
            if font in available_fonts:
                plt.rcParams["font.sans-serif"] = [font]
                break

        plt.rcParams["axes.unicode_minus"] = False
        plt.rcParams["font.size"] = 11
        plt.rcParams["axes.titlesize"] = 14
        plt.rcParams["axes.labelsize"] = 12
        plt.rcParams["figure.facecolor"] = ACADEMIC_COLORS["bg"]
        plt.rcParams["axes.facecolor"] = "white"
        plt.rcParams["axes.edgecolor"] = ACADEMIC_COLORS["grid"]
        plt.rcParams["grid.color"] = ACADEMIC_COLORS["grid"]
        plt.rcParams["grid.alpha"] = 0.6
        plt.rcParams["grid.linestyle"] = "--"
        plt.rcParams["text.color"] = ACADEMIC_COLORS["text"]
        plt.rcParams["axes.labelcolor"] = ACADEMIC_COLORS["text"]
        plt.rcParams["xtick.color"] = ACADEMIC_COLORS["text"]
        plt.rcParams["ytick.color"] = ACADEMIC_COLORS["text"]

        sns.set_style("whitegrid", {
            "grid.linestyle": "--",
            "grid.color": ACADEMIC_COLORS["grid"],
        })

    def _save_fig(self, fig: plt.Figure, name: str) -> dict[str, Path]:
        paths = {}
        for fmt in ("png", "svg"):
            filepath = self.output_dir / f"{name}.{fmt}"
            fig.savefig(
                filepath,
                dpi=CHART_STYLE["dpi"],
                format=fmt,
                bbox_inches="tight",
                facecolor=fig.get_facecolor(),
                edgecolor="none",
            )
            paths[fmt] = filepath
        plt.close(fig)
        logger.info(f"图表已保存: {paths['png'].name} / {paths['svg'].name}")
        return paths

    # ──────────────────────────────────────────────
    # 1. 人数时间折线图
    # ──────────────────────────────────────────────

    def plot_people_count_timeline(self, df: pd.DataFrame, peak_hours: list[dict] | None = None) -> dict[str, Path]:
        fig, ax = plt.subplots(figsize=(10, 5.5))

        dates = df["date"].unique() if "date" in df.columns else []
        has_multi_day = len(dates) > 1

        if has_multi_day:
            day_cmap = sns.light_palette(ACADEMIC_COLORS["primary"], n_colors=len(dates) + 2)[1:-1]
            for i, date in enumerate(sorted(dates)):
                day_df = df[df["date"] == date]
                color = day_cmap[min(i, len(day_cmap) - 1)]
                ax.plot(
                    day_df["hour"], day_df["people_count"],
                    marker="o", markersize=2.5, linewidth=1.0,
                    alpha=0.35, color=color, label=str(date),
                )

            avg_curve = df.groupby("hour")["people_count"].mean()
            ax.plot(
                avg_curve.index, avg_curve.values,
                linewidth=2.8, color=ACADEMIC_COLORS["primary"],
                marker="o", markersize=4, label="多日均值",
                zorder=10,
            )
        else:
            ax.plot(
                df["hour"], df["people_count"],
                marker="o", markersize=4, linewidth=2.0,
                color=ACADEMIC_COLORS["primary"], label="人数",
            )

        if peak_hours:
            for pk in peak_hours:
                h = pk["hour"]
                avg_p = pk["avg_people"]
                ax.axvline(x=h, color=ACADEMIC_COLORS["highlight"], linestyle="--",
                           linewidth=1.2, alpha=0.7)
                ax.annotate(
                    f"高峰 {h}:00\n均{avg_p:.0f}人",
                    xy=(h, avg_p), xytext=(h + 0.6, avg_p + 0.8),
                    fontsize=9, color=ACADEMIC_COLORS["highlight"],
                    arrowprops=dict(arrowstyle="->", color=ACADEMIC_COLORS["highlight"], lw=1),
                    fontweight="bold",
                )

        ax.set_xlabel("时间（小时）")
        ax.set_ylabel("人数")
        ax.set_title("空间人数随时间变化趋势")
        ax.xaxis.set_major_locator(ticker.MaxNLocator(integer=True))
        ax.grid(True, alpha=0.4)
        ax.legend(fontsize=9, framealpha=0.8)
        plt.tight_layout()
        return self._save_fig(fig, "people_count_timeline")

    # ──────────────────────────────────────────────
    # 2. 行为类型条形图（颜色区分学习/社交/休息）
    # ──────────────────────────────────────────────

    def plot_behavior_frequency(self, behavior_freq: dict) -> dict[str, Path]:
        if not behavior_freq:
            logger.warning("无行为数据")
            return {}

        label_color_map = {}
        for cat, info in BEHAVIOR_CATEGORIES_COLORED.items():
            for lbl in info["labels"]:
                label_color_map[lbl] = info["color"]

        sorted_behaviors = sorted(behavior_freq.items(), key=lambda x: x[1], reverse=True)
        behaviors = [b[0] for b in sorted_behaviors]
        counts = [b[1] for b in sorted_behaviors]
        colors = [label_color_map.get(b, ACADEMIC_COLORS["muted"]) for b in behaviors]

        fig, ax = plt.subplots(figsize=(10, 5.5))
        bars = ax.barh(behaviors, counts, color=colors, edgecolor="white", linewidth=0.5, height=0.65)

        for bar, count in zip(bars, counts):
            ax.text(bar.get_width() + max(counts) * 0.02, bar.get_y() + bar.get_height() / 2,
                    str(count), va="center", fontsize=10, color=ACADEMIC_COLORS["text"])

        from matplotlib.patches import Patch
        legend_elements = [
            Patch(facecolor=BEHAVIOR_CATEGORIES_COLORED["study"]["color"], label="学习类"),
            Patch(facecolor=BEHAVIOR_CATEGORIES_COLORED["social"]["color"], label="社交类"),
            Patch(facecolor=BEHAVIOR_CATEGORIES_COLORED["rest"]["color"], label="休息类"),
        ]
        ax.legend(handles=legend_elements, loc="lower right", fontsize=10, framealpha=0.9)

        ax.set_xlabel("出现次数")
        ax.set_title("行为类型频率统计")
        ax.invert_yaxis()
        ax.grid(True, alpha=0.3, axis="x")
        plt.tight_layout()
        return self._save_fig(fig, "behavior_frequency")

    # ──────────────────────────────────────────────
    # 3. 空间使用热力图
    # ──────────────────────────────────────────────

    def plot_space_usage_heatmap(self, df: pd.DataFrame) -> dict[str, Path]:
        if df.empty or "hour" not in df.columns:
            logger.warning("数据不足，无法生成空间使用热力图")
            return {}

        density_order = ["低", "中", "高"]
        hours = sorted(df["hour"].unique())

        heatmap_data = pd.DataFrame(0, index=density_order, columns=hours)
        for (hour, density), group in df.groupby(["hour", "density_level"]):
            if density in density_order:
                heatmap_data.loc[density, hour] = len(group)

        fig, ax = plt.subplots(figsize=(12, 3.5))

        cmap = sns.color_palette("Blues", as_cmap=True)
        sns.heatmap(
            heatmap_data, annot=True, fmt=".0f", cmap=cmap,
            linewidths=1, linecolor="white", ax=ax,
            cbar_kws={"label": "帧数", "shrink": 0.8},
            square=False,
        )

        ax.set_xlabel("时间段（小时）")
        ax.set_ylabel("密度等级")
        ax.set_title("空间使用强度热力图")
        ax.set_yticklabels(ax.get_yticklabels(), rotation=0)
        plt.tight_layout()
        return self._save_fig(fig, "space_usage_heatmap")

    # ──────────────────────────────────────────────
    # 4. 互动程度分布堆叠图
    # ──────────────────────────────────────────────

    def plot_interaction_stacked(self, df: pd.DataFrame) -> dict[str, Path]:
        if df.empty or "hour" not in df.columns:
            logger.warning("数据不足，无法生成互动程度堆叠图")
            return {}

        interaction_order = ["无互动", "低互动", "高互动"]
        interaction_colors = {
            "无互动": ACADEMIC_COLORS["muted"],
            "低互动": ACADEMIC_COLORS["accent"],
            "高互动": ACADEMIC_COLORS["highlight"],
        }

        hours = sorted(df["hour"].unique())
        pivot = df.groupby(["hour", "interaction_level"]).size().unstack(fill_value=0)

        for level in interaction_order:
            if level not in pivot.columns:
                pivot[level] = 0
        pivot = pivot[interaction_order]

        pivot_pct = pivot.div(pivot.sum(axis=1), axis=0) * 100

        fig, ax = plt.subplots(figsize=(10, 5.5))

        bottom = np.zeros(len(pivot_pct))
        for level in interaction_order:
            values = pivot_pct[level].values
            ax.bar(
                pivot_pct.index, values, bottom=bottom,
                color=interaction_colors[level], label=level,
                edgecolor="white", linewidth=0.5, width=0.8,
            )
            for i, (v, b) in enumerate(zip(values, bottom)):
                if v > 8:
                    ax.text(pivot_pct.index[i], b + v / 2, f"{v:.0f}%",
                            ha="center", va="center", fontsize=8, color="white", fontweight="bold")
            bottom += values

        ax.set_xlabel("时间段（小时）")
        ax.set_ylabel("比例（%）")
        ax.set_title("各时段互动程度分布")
        ax.set_ylim(0, 105)
        ax.xaxis.set_major_locator(ticker.MaxNLocator(integer=True))
        ax.legend(loc="upper right", fontsize=10, framealpha=0.9)
        ax.grid(True, alpha=0.3, axis="y")
        plt.tight_layout()
        return self._save_fig(fig, "interaction_stacked")

    # ──────────────────────────────────────────────
    # 5. 小组规模分布图
    # ──────────────────────────────────────────────

    def plot_group_size_distribution(self, df: pd.DataFrame) -> dict[str, Path]:
        if df.empty:
            logger.warning("数据不足，无法生成小组规模分布图")
            return {}

        group_cols = {
            "solo_count": ("独自一人", ACADEMIC_COLORS["primary"]),
            "pair_count": ("两人组", ACADEMIC_COLORS["secondary"]),
            "small_group_count": ("3-5人小组", ACADEMIC_COLORS["accent"]),
            "large_group_count": ("5人以上组", ACADEMIC_COLORS["highlight"]),
        }

        has_group_data = any(col in df.columns for col in group_cols)
        if not has_group_data:
            logger.warning("无 group_sizes 数据，跳过小组规模分布图")
            return {}

        hours = sorted(df["hour"].unique())
        fig, ax = plt.subplots(figsize=(10, 5.5))

        x = np.arange(len(hours))
        width = 0.18

        for i, (col, (label, color)) in enumerate(group_cols.items()):
            if col not in df.columns:
                continue
            hourly_avg = df.groupby("hour")[col].mean()
            values = [hourly_avg.get(h, 0) for h in hours]
            bars = ax.bar(x + i * width, values, width, label=label, color=color,
                          edgecolor="white", linewidth=0.5)

        ax.set_xlabel("时间段（小时）")
        ax.set_ylabel("平均组数")
        ax.set_title("小组规模时间分布")
        ax.set_xticks(x + width * 1.5)
        ax.set_xticklabels(hours)
        ax.legend(fontsize=10, framealpha=0.9)
        ax.grid(True, alpha=0.3, axis="y")
        plt.tight_layout()
        return self._save_fig(fig, "group_size_distribution")

    # ──────────────────────────────────────────────
    # 批量生成
    # ──────────────────────────────────────────────

    def generate_all_charts(self, processor) -> dict[str, dict[str, Path]]:
        if processor.df is None or processor.df.empty:
            logger.warning("无数据，跳过图表生成")
            return {}

        all_chart_paths = {}

        try:
            stats = processor.compute_statistics()
            peak_hours = stats.get("peak_hours")
            all_chart_paths["people_count_timeline"] = self.plot_people_count_timeline(
                processor.df, peak_hours=peak_hours
            )
        except Exception as e:
            logger.error(f"生成人数趋势图失败: {e}")

        try:
            behavior_freq = processor._count_list_column("behaviors")
            if behavior_freq:
                all_chart_paths["behavior_frequency"] = self.plot_behavior_frequency(behavior_freq)
        except Exception as e:
            logger.error(f"生成行为频率图失败: {e}")

        try:
            all_chart_paths["space_usage_heatmap"] = self.plot_space_usage_heatmap(processor.df)
        except Exception as e:
            logger.error(f"生成空间使用热力图失败: {e}")

        try:
            all_chart_paths["interaction_stacked"] = self.plot_interaction_stacked(processor.df)
        except Exception as e:
            logger.error(f"生成互动程度堆叠图失败: {e}")

        try:
            all_chart_paths["group_size_distribution"] = self.plot_group_size_distribution(processor.df)
        except Exception as e:
            logger.error(f"生成小组规模分布图失败: {e}")

        logger.info(f"共生成 {len(all_chart_paths)} 组图表（每组含PNG+SVG）")
        return all_chart_paths

    # ──────────────────────────────────────────────
    # 兼容旧接口
    # ──────────────────────────────────────────────

    def plot_hourly_heatmap(self, df: pd.DataFrame) -> Path:
        result = self.plot_space_usage_heatmap(df)
        return result.get("png", Path())

    def plot_density_distribution(self, df: pd.DataFrame) -> Path:
        result = self.plot_interaction_stacked(df)
        return result.get("png", Path())

    def plot_furniture_usage(self, furniture_freq: dict) -> Path:
        if not furniture_freq:
            return Path()
        sorted_furniture = sorted(furniture_freq.items(), key=lambda x: x[1], reverse=True)
        labels = [f[0] for f in sorted_furniture]
        sizes = [f[1] for f in sorted_furniture]
        fig, ax = plt.subplots(figsize=(8, 8))
        colors = sns.color_palette("Blues_r", len(labels))
        wedges, texts, autotexts = ax.pie(
            sizes, labels=labels, autopct="%1.1f%%",
            colors=colors, startangle=140, pctdistance=0.85,
        )
        centre_circle = plt.Circle((0, 0), 0.55, fc="white")
        ax.add_artist(centre_circle)
        ax.set_title("家具/区域使用分布")
        plt.tight_layout()
        result = self._save_fig(fig, "furniture_usage")
        return result.get("png", Path())

    def plot_hourly_avg_people(self, hourly_stats: pd.DataFrame) -> Path:
        if hourly_stats.empty:
            return Path()
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.bar(hourly_stats["hour"], hourly_stats["avg_people"],
               color=ACADEMIC_COLORS["secondary"], alpha=0.8, label="平均人数")
        if "max_people" in hourly_stats.columns:
            ax.plot(hourly_stats["hour"], hourly_stats["max_people"],
                    marker="s", color=ACADEMIC_COLORS["highlight"], linewidth=1.5,
                    label="最大人数", alpha=0.8)
        ax.set_xlabel("小时")
        ax.set_ylabel("人数")
        ax.set_title("各时段平均/最大人数对比")
        ax.set_xticks(hourly_stats["hour"])
        ax.legend()
        ax.grid(True, alpha=0.3, axis="y")
        plt.tight_layout()
        result = self._save_fig(fig, "hourly_avg_people")
        return result.get("png", Path())

    def plot_time_period_comparison(self, period_stats: pd.DataFrame) -> Path:
        if period_stats.empty:
            return Path()
        fig, ax = plt.subplots(figsize=(10, 6))
        x = range(len(period_stats))
        bars = ax.bar(x, period_stats["avg_people"],
                      color=ACADEMIC_COLORS["secondary"], edgecolor="white")
        for bar, val in zip(bars, period_stats["avg_people"]):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.2,
                    f"{val:.1f}", ha="center", va="bottom", fontsize=11, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(period_stats["time_period"])
        ax.set_ylabel("平均人数")
        ax.set_title("各时间段平均人数对比")
        ax.grid(True, alpha=0.3, axis="y")
        plt.tight_layout()
        result = self._save_fig(fig, "time_period_comparison")
        return result.get("png", Path())

    def plot_behavior_timeline(self, behavior_timeline: pd.DataFrame) -> Path:
        if behavior_timeline.empty:
            return Path()
        fig, ax = plt.subplots(figsize=(14, 7))
        behaviors = behavior_timeline["behavior"].unique()
        for behavior in behaviors:
            data = behavior_timeline[behavior_timeline["behavior"] == behavior]
            ax.plot(data["hour"], data["count"], marker="o", markersize=4,
                    label=behavior, linewidth=1.5)
        ax.set_xlabel("小时")
        ax.set_ylabel("出现次数")
        ax.set_title("各行为类型随时间变化")
        ax.legend(bbox_to_anchor=(1.05, 1), loc="upper left", fontsize=9)
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        result = self._save_fig(fig, "behavior_timeline")
        return result.get("png", Path())
