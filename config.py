import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "qwen-vl-max")

INPUT_DIR = BASE_DIR / "input_images"
OUTPUT_DATA_DIR = BASE_DIR / "output_data"
OUTPUT_REPORTS_DIR = BASE_DIR / "output_reports"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".webp"}

MAX_IMAGE_SIZE_KB = 5120
MAX_IMAGE_DIMENSION = 2048

ANALYSIS_INTERVAL_MINUTES = 5

API_REQUEST_DELAY = 1.0
API_MAX_RETRIES = 3
API_RETRY_DELAY = 5.0

DENSITY_LEVELS = ["低", "中", "高"]
SPATIAL_DISTRIBUTIONS = ["分散", "聚集", "混合"]
INTERACTION_LEVELS = ["无互动", "低互动", "高互动"]

BEHAVIOR_CATEGORIES = [
    "独立学习", "小组讨论", "使用电脑", "阅读", "休息放松",
    "饮食", "走动", "交谈", "使用手机", "书写记录",
]

FURNITURE_CATEGORIES = [
    "桌椅区", "沙发区", "站立区", "地面区", "吧台区", "阶梯区",
]

SYSTEM_PROMPT = """你是一位专业的空间行为研究助手，专门分析高校非正式学习空间的使用情况。
你需要客观、准确地描述图片中人员的行为模式，用于学术研究。
所有分析只关注群体行为规律，不识别任何个人身份信息。"""

USER_PROMPT = """这是一张高校非正式学习空间的延时摄影截图。
请严格按照以下JSON格式分析并返回，不要输出任何JSON以外的内容：

{
  "people_count": <整数，图中可见人数>,
  "density_level": "<低|中|高>",
  "behaviors": [<字符串列表，例如："独立学习","小组讨论","使用电脑","休息","站立交流">],
  "spatial_distribution": "<分散|聚集|混合>",
  "furniture_usage": [<正在被使用的家具区域列表>],
  "interaction_level": "<无互动|低互动|高互动>",
  "group_sizes": {
    "solo": <独自一人的人数>,
    "pair": <两人组数量>,
    "small_group": <3-5人小组数量>,
    "large_group": <5人以上组数量>
  },
  "space_zones_used": [<使用中的空间区域，如"角落区","中央区","窗边区">],
  "notes": "<30字以内的补充观察>"
}"""

CACHE_FILE = OUTPUT_DATA_DIR / "cache.json"

CHART_STYLE = {
    "font_family": "SimHei",
    "figure_size": (12, 7),
    "dpi": 150,
    "color_palette": "academic_blue",
}

CHARTS_DIR = OUTPUT_REPORTS_DIR / "charts"

ACADEMIC_COLORS = {
    "primary": "#2C3E6B",
    "secondary": "#5B7DB1",
    "accent": "#8FAABE",
    "light": "#B8C9D9",
    "muted": "#D4DEE8",
    "highlight": "#E8927C",
    "bg": "#F5F7FA",
    "grid": "#E0E5EC",
    "text": "#2C3E50",
}

BEHAVIOR_CATEGORIES_COLORED = {
    "study": {
        "labels": ["独立学习", "阅读", "使用电脑", "书写记录", "使用手机"],
        "color": "#2C3E6B",
    },
    "social": {
        "labels": ["小组讨论", "交谈", "站立交流"],
        "color": "#E8927C",
    },
    "rest": {
        "labels": ["休息放松", "饮食", "走动"],
        "color": "#8FAABE",
    },
}

REPORT_TITLE = "非正式学习空间行为分析报告"

FINDINGS_PROMPT = "以下是一个高校非正式学习空间的行为观测统计数据：{statistics_json}\n请用学术语言总结3-5条核心发现，每条不超过60字，关注空间使用规律、高峰时段、主要行为模式。只输出发现条目，每条一行，不要编号或其他格式。"

WEEKDAY_NAMES = {
    "Monday": "周一", "Tuesday": "周二", "Wednesday": "周三",
    "Thursday": "周四", "Friday": "周五", "Saturday": "周六", "Sunday": "周日",
}
