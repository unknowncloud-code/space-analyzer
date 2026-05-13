import base64
import io
import json
import time
import logging
from pathlib import Path
from datetime import datetime, timedelta

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from PIL import Image

from config import (
    OPENAI_API_KEY, OPENAI_BASE_URL, MODEL_NAME,
    INPUT_DIR, OUTPUT_DATA_DIR, OUTPUT_REPORTS_DIR,
    ANALYSIS_INTERVAL_MINUTES, IMAGE_EXTENSIONS,
    BEHAVIOR_CATEGORIES_COLORED,
)
from analyzer import SpaceAnalyzer
from data_processor import DataProcessor
from visualizer import Visualizer
from report_generator import ReportGenerator
from utils import scan_images, parse_timestamp_from_filename, ensure_dir

logger = logging.getLogger(__name__)

BLACK = "#1D1D1F"
GRAY_DARK = "#424245"
GRAY_MID = "#86868B"
GRAY_LIGHT = "#D2D2D7"
GRAY_BG = "#F5F5F7"
WHITE = "#FFFFFF"

MODEL_OPTIONS = {
    "通义千问VL (qwen-vl-max)": {
        "model": "qwen-vl-max",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
    },
    "智谱GLM-4V": {
        "model": "glm-4v",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
    },
    "自定义": {
        "model": "",
        "base_url": "",
    },
}

CHART_COLORS = {
    "primary": BLACK,
    "secondary": GRAY_DARK,
    "accent": GRAY_MID,
    "highlight": "#E8927C",
    "muted": GRAY_LIGHT,
}


def init_session_state():
    defaults = {
        "uploaded_files": [],
        "analysis_results": [],
        "analysis_done": False,
        "api_key": OPENAI_API_KEY,
        "base_url": OPENAI_BASE_URL,
        "model_name": MODEL_NAME,
        "interval_seconds": 300,
        "start_time": "08:00",
        "space_name": "",
        "use_cache": True,
        "compress_images": True,
        "statistics": {},
        "settings_open": False,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def render_sidebar():
    with st.sidebar:
        if st.button("设置", use_container_width=True):
            st.session_state.settings_open = not st.session_state.settings_open

        if st.session_state.settings_open:
            st.divider()
            st.markdown("**接口配置**")

            model_choice = st.selectbox(
                "模型", list(MODEL_OPTIONS.keys()),
                index=0, key="model_choice", label_visibility="collapsed",
            )
            selected = MODEL_OPTIONS[model_choice]

            api_key = st.text_input(
                "接口密钥", value=st.session_state.api_key,
                type="password", key="sb_api_key",
            )
            default_url = selected["base_url"] or st.session_state.base_url
            base_url = st.text_input(
                "接口地址", value=default_url, key="sb_base_url",
            )
            default_model = selected["model"] or st.session_state.model_name
            model_name = st.text_input(
                "模型名称", value=default_model, key="sb_model_name",
            )

            if st.button("保存配置", use_container_width=True):
                st.session_state.api_key = api_key
                st.session_state.base_url = base_url
                st.session_state.model_name = model_name
                st.session_state.settings_open = False
                st.rerun()

        st.divider()
        st.caption("v1.0")


def _auto_rename_images(start_time_str: str, interval_seconds: int) -> int:
    if not start_time_str:
        return 0

    try:
        start_dt = datetime.strptime(start_time_str, "%H:%M")
    except ValueError:
        return 0

    images = scan_images(INPUT_DIR)
    if not images:
        return 0

    images.sort(key=lambda p: p.name)

    base_date = datetime.now().replace(
        hour=start_dt.hour, minute=start_dt.minute, second=0, microsecond=0
    )

    rename_plan = []
    for i, img_path in enumerate(images):
        ts = base_date + timedelta(seconds=interval_seconds * i)
        new_name = ts.strftime("%Y%m%d_%H%M") + img_path.suffix.lower()
        new_path = img_path.parent / new_name
        rename_plan.append((img_path, new_path))

    temp_paths = []
    for old_path, new_path in rename_plan:
        if old_path.resolve() == new_path.resolve():
            temp_paths.append((None, new_path))
            continue
        temp_path = old_path.parent / f"__temp_{old_path.name}"
        old_path.rename(temp_path)
        temp_paths.append((temp_path, new_path))

    renamed = 0
    for temp_path, final_path in temp_paths:
        if temp_path is not None:
            temp_path.rename(final_path)
            renamed += 1

    return renamed


def _img_to_data_url(img_path: Path, size: int = 120) -> str:
    try:
        img = Image.open(img_path)
        img.thumbnail((size, size))
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=75)
        b64 = base64.b64encode(buf.getvalue()).decode()
        return f"data:image/jpeg;base64,{b64}"
    except Exception:
        return ""


@st.dialog("设置拍摄时间参数")
def _show_upload_dialog(new_count: int):
    st.markdown(f"已上传 **{new_count}** 张图片，请设置时间参数以自动编号：")

    dlg_start = st.text_input(
        "起始时间点", value=st.session_state.start_time,
        placeholder="08:00", key="dlg_start_time",
    )
    dlg_interval = st.number_input(
        "拍摄间隔（秒）", min_value=1, max_value=86400,
        value=st.session_state.interval_seconds, key="dlg_interval",
    )
    dlg_space = st.text_input(
        "空间名称", value=st.session_state.space_name,
        placeholder="图书馆一楼阅读区", key="dlg_space_name",
    )

    if st.button("确认编号", type="primary", use_container_width=True):
        st.session_state.start_time = dlg_start
        st.session_state.interval_seconds = dlg_interval
        st.session_state.space_name = dlg_space

        renamed = _auto_rename_images(dlg_start, dlg_interval)
        if renamed > 0:
            st.success(f"已自动编号 {renamed} 张图片")
        else:
            st.warning("未能完成编号，请检查时间格式")
        st.rerun()


def render_tab_upload():
    st.markdown("#### 上传与管理")

    uploaded_files = st.file_uploader(
        "上传延时摄影图片",
        type=["jpg", "jpeg", "png"],
        accept_multiple_files=True,
        key="file_uploader",
        label_visibility="collapsed",
    )

    if uploaded_files:
        input_dir = ensure_dir(INPUT_DIR)
        new_count = 0
        for uploaded in uploaded_files:
            save_path = input_dir / uploaded.name
            if not save_path.exists():
                with open(save_path, "wb") as f:
                    f.write(uploaded.getbuffer())
                new_count += 1
        if new_count > 0:
            _show_upload_dialog(new_count)

    images = scan_images(INPUT_DIR)
    if not images:
        st.info("拖拽图片到上方区域上传，或放入 input_images/ 目录")
        return

    st.markdown(f"**{len(images)} 张图片**")

    if "selected_images" not in st.session_state:
        st.session_state.selected_images = set()

    timestamps = []
    for img in images:
        dt = parse_timestamp_from_filename(img.name)
        if dt:
            timestamps.append(dt)

    if timestamps:
        ts_min = min(timestamps)
        ts_max = max(timestamps)
        st.caption(f"{ts_min.strftime('%Y-%m-%d %H:%M')} — {ts_max.strftime('%H:%M')}")

    toolbar_col1, toolbar_col2, toolbar_col3, toolbar_col4 = st.columns([1, 1, 1, 1])
    with toolbar_col1:
        if st.button("全选", use_container_width=True):
            st.session_state.selected_images = {img.name for img in images}
            st.rerun()
    with toolbar_col2:
        if st.button("取消全选", use_container_width=True):
            st.session_state.selected_images = set()
            st.rerun()
    with toolbar_col3:
        if st.button("删除选中", use_container_width=True,
                     disabled=len(st.session_state.selected_images) == 0):
            deleted = 0
            for fname in list(st.session_state.selected_images):
                fpath = INPUT_DIR / fname
                if fpath.exists():
                    fpath.unlink()
                    deleted += 1
            st.session_state.selected_images = set()
            if deleted > 0:
                st.success(f"已删除 {deleted} 张")
                st.rerun()
    with toolbar_col4:
        if st.button("清空全部", use_container_width=True):
            for img in images:
                if img.exists():
                    img.unlink()
            st.session_state.selected_images = set()
            st.success(f"已清空 {len(images)} 张")
            st.rerun()

    if len(timestamps) >= 2:
        ts_min = min(timestamps)
        ts_max = max(timestamps)
        range_col1, range_col2, range_col3 = st.columns([2, 2, 1])
        with range_col1:
            range_start = st.text_input(
                "起始时间", value=ts_min.strftime("%H:%M"),
                key="range_start", label_visibility="collapsed",
                placeholder="起始时间",
            )
        with range_col2:
            range_end = st.text_input(
                "结束时间", value=ts_max.strftime("%H:%M"),
                key="range_end", label_visibility="collapsed",
                placeholder="结束时间",
            )
        with range_col3:
            if st.button("选中时段", use_container_width=True):
                try:
                    start_dt = datetime.strptime(range_start, "%H:%M")
                    end_dt = datetime.strptime(range_end, "%H:%M")
                    selected = set()
                    for img in images:
                        dt = parse_timestamp_from_filename(img.name)
                        if dt and start_dt.time() <= dt.time() <= end_dt.time():
                            selected.add(img.name)
                    st.session_state.selected_images = selected
                    st.rerun()
                except ValueError:
                    st.warning("时间格式应为 HH:MM")

    selected = st.session_state.selected_images

    cols_per_row = 6
    for row_start in range(0, len(images), cols_per_row):
        row_images = images[row_start:row_start + cols_per_row]
        cols = st.columns(cols_per_row)
        for i, img_path in enumerate(row_images):
            with cols[i]:
                is_selected = img_path.name in selected

                dt = parse_timestamp_from_filename(img_path.name)
                time_str = dt.strftime("%H:%M") if dt else img_path.stem[:10]

                border_color = "#1D1D1F" if is_selected else "#E0E0E0"
                bg_color = "#F0F0F0" if is_selected else "#FFFFFF"

                img_html = _build_thumbnail_html(
                    img_path, time_str, is_selected, border_color, bg_color
                )
                st.markdown(img_html, unsafe_allow_html=True)

                if is_selected:
                    if st.button("✕", key=f"del_{img_path.name}",
                                 help="取消选中"):
                        st.session_state.selected_images.discard(img_path.name)
                        st.rerun()
                else:
                    if st.button("〇", key=f"sel_{img_path.name}",
                                 help="选中"):
                        st.session_state.selected_images.add(img_path.name)
                        st.rerun()

    if len(st.session_state.selected_images) > 0:
        st.info(f"已选中 {len(st.session_state.selected_images)} 张")


def _build_thumbnail_html(img_path: Path, time_str: str,
                          is_selected: bool, border_color: str, bg_color: str) -> str:
    data_url = _img_to_data_url(img_path, size=150)
    if not data_url:
        return f'<div style="border:2px solid {border_color};border-radius:8px;padding:8px;background:{bg_color};text-align:center"><span style="font-size:11px;color:#86868B">无法预览</span><br><span style="font-size:10px">{time_str}</span></div>'

    check_mark = '<span style="position:absolute;top:2px;right:6px;font-size:16px;color:#1D1D1F;font-weight:bold">✓</span>' if is_selected else ''

    return f"""
    <div style="position:relative;border:2px solid {border_color};border-radius:8px;
                overflow:hidden;background:{bg_color};text-align:center;
                transition:all 0.15s ease">
        {check_mark}
        <img src="{data_url}" style="width:100%;display:block;border-radius:6px" />
        <div style="font-size:10px;color:#86868B;padding:2px 0">{time_str}</div>
    </div>
    """


def render_tab_analysis():
    st.markdown("#### 开始分析")

    left, right = st.columns([1, 2])

    with left:
        st.markdown(f"**模型**: `{st.session_state.model_name}`")
        st.markdown(f"**间隔**: {st.session_state.interval_seconds} 秒")

        st.session_state.use_cache = st.checkbox("启用本地缓存", value=st.session_state.use_cache)
        st.session_state.compress_images = st.checkbox("图片预处理（压缩到5MB以内）", value=st.session_state.compress_images)

        images = scan_images(INPUT_DIR)
        can_start = len(images) > 0

        if st.button("开始分析", type="primary", use_container_width=True,
                     disabled=not can_start):
            if not st.session_state.api_key:
                st.error("请先在左侧设置中配置接口密钥")
                return

            try:
                analyzer = SpaceAnalyzer(
                    api_key=st.session_state.api_key,
                    base_url=st.session_state.base_url,
                    model=st.session_state.model_name,
                )
            except ValueError as e:
                st.error(str(e))
                return

            output_dir = ensure_dir(OUTPUT_DATA_DIR)
            total = len(images)
            results = []
            cached_count = 0
            log_lines = []

            progress_bar = right.progress(0, text="准备开始...")
            status_text = right.empty()
            preview_placeholder = right.empty()
            log_placeholder = right.empty()

            for i, image_path in enumerate(images):
                pct = (i + 1) / total
                progress_bar.progress(pct, text=f"正在分析第 {i + 1} / {total} 张")

                with status_text.container():
                    st.markdown(f"当前：`{image_path.name}`")

                try:
                    img = Image.open(image_path)
                    img.thumbnail((200, 200))
                    with preview_placeholder.container():
                        st.image(img, width=200)
                except Exception:
                    preview_placeholder.empty()

                result = analyzer.analyze_single_image(image_path)
                if result:
                    results.append(result)
                    analyzer._save_single_result(result, output_dir)
                    if result.get("from_cache"):
                        cached_count += 1

                    log_line = f"[{datetime.now().strftime('%H:%M')}] {image_path.name} -> {result.get('people_count', '?')}人"
                    behaviors = result.get("behaviors", [])
                    if behaviors:
                        log_line += f"，{'、'.join(behaviors[:2])}为主"
                    log_line += f"，{result.get('interaction_level', '')}"
                    log_lines.append(log_line)
                else:
                    log_lines.append(f"[{datetime.now().strftime('%H:%M')}] {image_path.name} -> 分析失败")

                with log_placeholder.container():
                    st.text_area("分析日志", value="\n".join(log_lines), height=200, disabled=True)

                if i < total - 1:
                    time.sleep(1.0)

            all_path = output_dir / "all_results.json"
            with open(all_path, "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2)

            st.session_state.analysis_results = results
            st.session_state.analysis_done = True

            progress_bar.empty()
            status_text.empty()
            preview_placeholder.empty()

            st.success(
                f"分析完成 | 共 {total} 张，成功 {len(results)} 张，跳过 {cached_count} 张（缓存）"
            )
            st.info("切换到「数据图表」查看结果")

    with right:
        if not st.session_state.analysis_done and not st.session_state.analysis_results:
            st.info("点击「开始分析」处理图片")

        if st.session_state.analysis_done and st.session_state.analysis_results:
            st.info(f"已完成 {len(st.session_state.analysis_results)} 张分析，切换到「数据图表」查看")


def render_tab_charts():
    st.markdown("#### 数据图表")

    processor = DataProcessor()
    logging.getLogger("data_processor").setLevel(logging.ERROR)
    df = processor.load_results(OUTPUT_DATA_DIR)
    logging.getLogger("data_processor").setLevel(logging.WARNING)

    if df.empty:
        st.warning("暂无分析数据，请先完成图片分析")
        return

    statistics = processor.compute_statistics()
    st.session_state.statistics = statistics

    overview = statistics.get("overview", {})
    utilization = statistics.get("space_utilization", {})
    peak_hours = statistics.get("peak_hours", [])

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("分析图片总数", overview.get("total_images", 0))
    with c2:
        st.metric("平均在场人数", overview.get("avg_people", 0))
    with c3:
        peak_str = "--"
        if peak_hours:
            p = peak_hours[0]
            peak_str = f"{p['hour']}:00 ({p['avg_people']}人)"
        st.metric("高峰时段", peak_str)
    with c4:
        st.metric("空间利用率", f"{utilization.get('utilization_rate', 0)}%")

    st.divider()

    fig_timeline = create_timeline_chart(df, peak_hours)
    st.plotly_chart(fig_timeline, width="stretch")

    col1, col2 = st.columns(2)
    with col1:
        behavior_freq = processor._count_list_column("behaviors")
        if behavior_freq:
            fig_behavior = create_behavior_chart(behavior_freq)
            st.plotly_chart(fig_behavior, width="stretch")

    with col2:
        fig_interaction = create_interaction_chart(df)
        st.plotly_chart(fig_interaction, width="stretch")

    col3, col4 = st.columns(2)
    with col3:
        fig_group = create_group_pie_chart(df)
        if fig_group:
            st.plotly_chart(fig_group, width="stretch")

    with col4:
        furniture_freq = processor._count_list_column("furniture_usage")
        if furniture_freq:
            fig_furniture = create_furniture_chart(furniture_freq)
            st.plotly_chart(fig_furniture, width="stretch")


def create_timeline_chart(df: pd.DataFrame, peak_hours: list) -> go.Figure:
    fig = go.Figure()
    dates = df["date"].unique() if "date" in df.columns else []

    if len(dates) > 1:
        for date in sorted(dates):
            day_df = df[df["date"] == date]
            fig.add_trace(go.Scatter(
                x=day_df["hour"], y=day_df["people_count"],
                mode="lines+markers", name=str(date),
                line=dict(width=1.2, color=GRAY_MID), marker=dict(size=3),
                opacity=0.3,
            ))
        avg = df.groupby("hour")["people_count"].mean()
        fig.add_trace(go.Scatter(
            x=avg.index, y=avg.values,
            mode="lines+markers", name="均值",
            line=dict(width=3, color=BLACK), marker=dict(size=5),
        ))
    else:
        fig.add_trace(go.Scatter(
            x=df["hour"], y=df["people_count"],
            mode="lines+markers", name="人数",
            line=dict(width=2.5, color=BLACK), marker=dict(size=5),
        ))

    if peak_hours:
        for pk in peak_hours[:3]:
            fig.add_vline(
                x=pk["hour"], line_dash="dash", line_color="#E8927C",
                annotation_text=f"高峰 {pk['hour']}:00",
                annotation_position="top right",
            )

    fig.update_layout(
        xaxis_title="时间（小时）", yaxis_title="人数",
        plot_bgcolor=WHITE, paper_bgcolor=WHITE,
        font=dict(family="-apple-system, Microsoft YaHei, SimHei, sans-serif", size=12, color=GRAY_DARK),
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        margin=dict(l=50, r=30, t=40, b=50),
    )
    fig.update_xaxes(dtick=1, gridcolor=GRAY_LIGHT)
    fig.update_yaxes(gridcolor=GRAY_LIGHT)
    return fig


def create_behavior_chart(behavior_freq: dict) -> go.Figure:
    label_color_map = {}
    for cat, info in BEHAVIOR_CATEGORIES_COLORED.items():
        for lbl in info["labels"]:
            label_color_map[lbl] = info["color"]

    sorted_items = sorted(behavior_freq.items(), key=lambda x: x[1], reverse=True)
    labels = [b[0] for b in sorted_items]
    counts = [b[1] for b in sorted_items]
    colors = [label_color_map.get(b, GRAY_MID) for b in labels]

    fig = go.Figure(go.Bar(
        x=counts, y=labels, orientation="h",
        marker_color=colors,
        text=counts, textposition="outside",
    ))
    fig.update_layout(
        xaxis_title="出现次数", yaxis_title="",
        yaxis=dict(autorange="reversed"),
        plot_bgcolor=WHITE, paper_bgcolor=WHITE,
        font=dict(family="-apple-system, Microsoft YaHei, SimHei, sans-serif", size=12, color=GRAY_DARK),
        margin=dict(l=100, r=40, t=30, b=50),
        height=400,
    )
    return fig


def create_interaction_chart(df: pd.DataFrame) -> go.Figure:
    if df.empty or "hour" not in df.columns:
        return go.Figure()

    interaction_order = ["无互动", "低互动", "高互动"]
    interaction_colors = {"无互动": GRAY_LIGHT, "低互动": GRAY_DARK, "高互动": "#E8927C"}

    pivot = df.groupby(["hour", "interaction_level"]).size().unstack(fill_value=0)
    for level in interaction_order:
        if level not in pivot.columns:
            pivot[level] = 0
    pivot = pivot[interaction_order]
    pivot_pct = pivot.div(pivot.sum(axis=1), axis=0) * 100

    fig = go.Figure()
    for level in reversed(interaction_order):
        fig.add_trace(go.Scatter(
            x=pivot_pct.index, y=pivot_pct[level], name=level,
            mode="lines", stackgroup="one",
            fillcolor=interaction_colors[level],
            line=dict(width=0.5, color=interaction_colors[level]),
        ))

    fig.update_layout(
        xaxis_title="时间（小时）", yaxis_title="比例（%）",
        plot_bgcolor=WHITE, paper_bgcolor=WHITE,
        font=dict(family="-apple-system, Microsoft YaHei, SimHei, sans-serif", size=12, color=GRAY_DARK),
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        margin=dict(l=50, r=30, t=40, b=50),
    )
    fig.update_xaxes(dtick=1, gridcolor=GRAY_LIGHT)
    return fig


def create_group_pie_chart(df: pd.DataFrame) -> go.Figure | None:
    group_cols = {
        "solo_count": ("独自一人", BLACK),
        "pair_count": ("两人组", GRAY_DARK),
        "small_group_count": ("3-5人小组", GRAY_MID),
        "large_group_count": ("5人以上组", "#E8927C"),
    }

    has_data = any(col in df.columns for col in group_cols)
    if not has_data:
        return None

    labels, values, colors = [], [], []
    for col, (label, color) in group_cols.items():
        if col in df.columns:
            total = int(df[col].sum())
            labels.append(label)
            values.append(total)
            colors.append(color)

    if sum(values) == 0:
        return None

    fig = go.Figure(go.Pie(
        labels=labels, values=values,
        marker=dict(colors=colors),
        textinfo="label+percent",
        hole=0.45,
    ))
    fig.update_layout(
        plot_bgcolor=WHITE, paper_bgcolor=WHITE,
        font=dict(family="-apple-system, Microsoft YaHei, SimHei, sans-serif", size=12, color=GRAY_DARK),
        margin=dict(l=30, r=30, t=30, b=30),
        height=400,
        showlegend=True,
    )
    return fig


def create_furniture_chart(furniture_freq: dict) -> go.Figure:
    sorted_items = sorted(furniture_freq.items(), key=lambda x: x[1], reverse=True)
    labels = [f[0] for f in sorted_items]
    counts = [f[1] for f in sorted_items]

    fig = go.Figure(go.Bar(
        x=labels, y=counts,
        marker_color=GRAY_DARK,
        text=counts, textposition="outside",
    ))
    fig.update_layout(
        xaxis_title="", yaxis_title="使用频次",
        plot_bgcolor=WHITE, paper_bgcolor=WHITE,
        font=dict(family="-apple-system, Microsoft YaHei, SimHei, sans-serif", size=12, color=GRAY_DARK),
        margin=dict(l=50, r=30, t=30, b=80),
        height=400,
    )
    return fig


def render_tab_report():
    st.markdown("#### 导出报告")

    left, right = st.columns([1, 2])

    with left:
        st.markdown("**报告设置**")
        report_title = st.text_input("标题", value="非正式学习空间行为分析报告")
        researcher = st.text_input("研究者", value="")
        institution = st.text_input("机构", value="")
        abstract = st.text_area("摘要（留空则AI自动生成）", value="", height=100)

        export_html = st.checkbox("HTML报告", value=True)
        export_excel = st.checkbox("Excel数据表", value=True)
        export_charts = st.checkbox("图表PNG合集", value=False)

    with right:
        st.markdown("**预览**")
        preview = f"**{report_title}**\n\n"
        if researcher:
            preview += f"研究者：{researcher}\n\n"
        if institution:
            preview += f"机构：{institution}\n\n"
        preview += "---\n\n"
        preview += "1. 研究概述\n2. 核心发现\n3. 数据图表\n4. 原始数据表格\n"
        st.markdown(preview)

    st.divider()

    if st.button("生成报告", type="primary", use_container_width=True):
        processor = DataProcessor()
        df = processor.load_results(OUTPUT_DATA_DIR)
        if df.empty:
            st.error("暂无数据，请先完成分析")
            return

        statistics = processor.compute_statistics()

        with st.spinner("正在生成图表..."):
            visualizer = Visualizer(output_dir=OUTPUT_REPORTS_DIR / "charts")
            chart_paths = visualizer.generate_all_charts(processor)

        findings = []
        with st.spinner("正在生成核心发现..."):
            try:
                from main import generate_findings
                findings = generate_findings(
                    statistics,
                    api_key=st.session_state.api_key,
                    base_url=st.session_state.base_url,
                    model=st.session_state.model_name,
                )
            except Exception as e:
                logger.error(f"核心发现生成失败: {e}")

        detail_rows = []
        for _, row in df.iterrows():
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

        with st.spinner("正在生成HTML报告..."):
            report_gen = ReportGenerator(output_dir=OUTPUT_REPORTS_DIR)
            html_path = report_gen.generate_html_report(
                statistics=statistics,
                chart_paths=chart_paths,
                detail_rows=detail_rows,
                findings=findings,
                analysis_duration="",
            )

        if export_excel:
            with st.spinner("正在导出Excel..."):
                processor.save_raw_excel()

        st.success("报告生成完成")

        if export_html and html_path.exists():
            with open(html_path, "r", encoding="utf-8") as f:
                html_content = f.read()
            st.download_button(
                "下载 HTML 报告", data=html_content,
                file_name="report.html", mime="text/html",
                use_container_width=True,
            )

        if export_excel:
            excel_path = OUTPUT_DATA_DIR / "raw_data.xlsx"
            if excel_path.exists():
                with open(excel_path, "rb") as f:
                    excel_data = f.read()
                st.download_button(
                    "下载 Excel 数据", data=excel_data,
                    file_name="raw_data.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )


def main():
    st.set_page_config(
        page_title="空间行为分析",
        layout="wide",
    )

    hide_streamlit_elements = """
    <style>
    #stDeployButton {display: none !important;}
    button[kind="header"] {display: none !important;}
    .stAppDeployButton {display: none !important;}
    [data-testid="stStatusWidget"] {display: none !important;}
    header[data-testid="stHeader"] button[title="Stop"] {display: none !important;}
    [data-testid="collapsedControl"] {display: none !important;}
    #MainMenu {display: none !important;}
    footer {display: none !important;}
    </style>
    """
    st.markdown(hide_streamlit_elements, unsafe_allow_html=True)

    init_session_state()
    render_sidebar()

    tab1, tab2, tab3, tab4 = st.tabs([
        "上传与管理", "开始分析", "数据图表", "导出报告",
    ])

    with tab1:
        render_tab_upload()
    with tab2:
        render_tab_analysis()
    with tab3:
        render_tab_charts()
    with tab4:
        render_tab_report()


if __name__ == "__main__":
    main()
