import base64
import logging
from datetime import datetime
from pathlib import Path

from jinja2 import Template

from config import REPORT_TITLE, OUTPUT_REPORTS_DIR, ACADEMIC_COLORS

logger = logging.getLogger(__name__)

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }}</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: "Microsoft YaHei", "SimHei", "Arial Unicode MS", sans-serif;
            background: """ + ACADEMIC_COLORS["bg"] + """;
            color: """ + ACADEMIC_COLORS["text"] + """;
            line-height: 1.7;
        }
        .container { max-width: 1200px; margin: 0 auto; padding: 24px; }
        .header {
            background: linear-gradient(135deg, """ + ACADEMIC_COLORS["primary"] + """, """ + ACADEMIC_COLORS["secondary"] + """);
            color: white;
            padding: 40px;
            border-radius: 12px;
            margin-bottom: 28px;
            text-align: center;
        }
        .header h1 { font-size: 26px; margin-bottom: 8px; letter-spacing: 1px; }
        .header .meta { font-size: 14px; opacity: 0.85; }
        .section {
            background: white;
            border-radius: 10px;
            padding: 28px;
            margin-bottom: 22px;
            box-shadow: 0 2px 12px rgba(0,0,0,0.05);
        }
        .section h2 {
            font-size: 19px;
            color: """ + ACADEMIC_COLORS["primary"] + """;
            border-left: 4px solid """ + ACADEMIC_COLORS["secondary"] + """;
            padding-left: 12px;
            margin-bottom: 18px;
        }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
            gap: 14px;
            margin-bottom: 16px;
        }
        .stat-card {
            background: #f8f9fc;
            border-radius: 8px;
            padding: 14px;
            text-align: center;
            border: 1px solid """ + ACADEMIC_COLORS["muted"] + """;
        }
        .stat-card .value {
            font-size: 26px;
            font-weight: bold;
            color: """ + ACADEMIC_COLORS["primary"] + """;
        }
        .stat-card .label {
            font-size: 12px;
            color: #666;
            margin-top: 4px;
        }
        .findings-list {
            list-style: none;
            padding: 0;
        }
        .findings-list li {
            padding: 10px 16px;
            margin-bottom: 8px;
            background: #f8f9fc;
            border-left: 3px solid """ + ACADEMIC_COLORS["secondary"] + """;
            border-radius: 0 6px 6px 0;
            font-size: 14px;
            line-height: 1.6;
        }
        .chart-container {
            text-align: center;
            margin: 18px 0;
        }
        .chart-container img {
            max-width: 100%;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        }
        .chart-row {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 18px;
            margin: 18px 0;
        }
        .chart-row .chart-container img { max-width: 100%; }
        @media (max-width: 800px) {
            .chart-row { grid-template-columns: 1fr; }
        }
        .table-wrapper {
            overflow-x: auto;
            margin: 16px 0;
        }
        .data-table {
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
        }
        .data-table th {
            background: """ + ACADEMIC_COLORS["primary"] + """;
            color: white;
            padding: 10px 12px;
            text-align: left;
            cursor: pointer;
            user-select: none;
            white-space: nowrap;
        }
        .data-table th:hover { background: """ + ACADEMIC_COLORS["secondary"] + """; }
        .data-table th::after { content: " \\25B4\\25BE"; font-size: 10px; opacity: 0.5; }
        .data-table th.sort-asc::after { content: " \\25B2"; opacity: 1; }
        .data-table th.sort-desc::after { content: " \\25BC"; opacity: 1; }
        .data-table td {
            padding: 8px 12px;
            border-bottom: 1px solid #eee;
        }
        .data-table tr:nth-child(even) { background: #f8f9fc; }
        .data-table tr:hover { background: #e8ecf4; }
        .tag {
            display: inline-block;
            padding: 2px 10px;
            border-radius: 12px;
            font-size: 11px;
            margin: 1px;
        }
        .tag-low { background: #e8f5e9; color: #2e7d32; }
        .tag-mid { background: #fff3e0; color: #e65100; }
        .tag-high { background: #ffebee; color: #c62828; }
        .footer {
            text-align: center;
            padding: 20px;
            color: #999;
            font-size: 12px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{{ title }}</h1>
            <div class="meta">
                观测时间：{{ date_range }} | 分析图片：{{ overview.total_images }} 张 | 总分析时长：{{ analysis_duration }}
            </div>
            <div class="meta" style="margin-top:4px;">报告生成时间：{{ generated_at }}</div>
        </div>

        <div class="section">
            <h2>研究概述</h2>
            <div class="stats-grid">
                <div class="stat-card">
                    <div class="value">{{ overview.total_images }}</div>
                    <div class="label">分析图片数</div>
                </div>
                <div class="stat-card">
                    <div class="value">{{ overview.total_people_observed }}</div>
                    <div class="label">累计观测人次</div>
                </div>
                <div class="stat-card">
                    <div class="value">{{ overview.avg_people }}</div>
                    <div class="label">平均人数</div>
                </div>
                <div class="stat-card">
                    <div class="value">{{ overview.max_people }}</div>
                    <div class="label">最大人数</div>
                </div>
                <div class="stat-card">
                    <div class="value">{{ space_utilization.utilization_rate }}%</div>
                    <div class="label">空间利用率</div>
                </div>
                <div class="stat-card">
                    <div class="value">{{ analysis_duration }}</div>
                    <div class="label">总分析时长</div>
                </div>
            </div>
        </div>

        {% if findings %}
        <div class="section">
            <h2>核心发现</h2>
            <ul class="findings-list">
                {% for finding in findings %}
                <li>{{ finding }}</li>
                {% endfor %}
            </ul>
        </div>
        {% endif %}

        {% if chart_data.people_count_timeline %}
        <div class="section">
            <h2>人数变化趋势</h2>
            <div class="chart-container">
                <img src="{{ chart_data.people_count_timeline }}" alt="人数趋势图">
            </div>
        </div>
        {% endif %}

        {% if chart_data.behavior_frequency %}
        <div class="section">
            <h2>行为类型分析</h2>
            <div class="chart-container">
                <img src="{{ chart_data.behavior_frequency }}" alt="行为频率图">
            </div>
        </div>
        {% endif %}

        <div class="chart-row">
            {% if chart_data.space_usage_heatmap %}
            <div class="chart-container">
                <img src="{{ chart_data.space_usage_heatmap }}" alt="空间使用热力图">
            </div>
            {% endif %}
            {% if chart_data.interaction_stacked %}
            <div class="chart-container">
                <img src="{{ chart_data.interaction_stacked }}" alt="互动程度分布">
            </div>
            {% endif %}
        </div>

        {% if chart_data.group_size_distribution %}
        <div class="section">
            <h2>小组规模分布</h2>
            <div class="chart-container">
                <img src="{{ chart_data.group_size_distribution }}" alt="小组规模分布图">
            </div>
        </div>
        {% endif %}

        <div class="section">
            <h2>原始数据记录</h2>
            <div class="table-wrapper">
                <table class="data-table" id="dataTable">
                    <thead>
                        <tr>
                            <th data-col="0">时间</th>
                            <th data-col="1">人数</th>
                            <th data-col="2">密度</th>
                            <th data-col="3">行为</th>
                            <th data-col="4">空间分布</th>
                            <th data-col="5">家具使用</th>
                            <th data-col="6">互动程度</th>
                            <th data-col="7">备注</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for row in detail_rows %}
                        <tr>
                            <td>{{ row.timestamp }}</td>
                            <td>{{ row.people_count }}</td>
                            <td>
                                {% if row.density_level == '高' %}
                                <span class="tag tag-high">{{ row.density_level }}</span>
                                {% elif row.density_level == '中' %}
                                <span class="tag tag-mid">{{ row.density_level }}</span>
                                {% else %}
                                <span class="tag tag-low">{{ row.density_level }}</span>
                                {% endif %}
                            </td>
                            <td>{{ row.behaviors }}</td>
                            <td>{{ row.spatial_distribution }}</td>
                            <td>{{ row.furniture_usage }}</td>
                            <td>{{ row.interaction_level }}</td>
                            <td>{{ row.notes }}</td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>

        <div class="footer">
            非正式学习空间行为分析系统 | 自动生成报告
        </div>
    </div>
    <script>
    (function() {
        var table = document.getElementById('dataTable');
        if (!table) return;
        var headers = table.querySelectorAll('th');
        headers.forEach(function(th, idx) {
            th.addEventListener('click', function() {
                var tbody = table.querySelector('tbody');
                var rows = Array.from(tbody.querySelectorAll('tr'));
                var asc = th.classList.contains('sort-asc');
                headers.forEach(function(h) { h.classList.remove('sort-asc','sort-desc'); });
                th.classList.add(asc ? 'sort-desc' : 'sort-asc');
                rows.sort(function(a, b) {
                    var aVal = a.cells[idx].textContent.trim();
                    var bVal = b.cells[idx].textContent.trim();
                    var aNum = parseFloat(aVal);
                    var bNum = parseFloat(bVal);
                    if (!isNaN(aNum) && !isNaN(bNum)) {
                        return asc ? bNum - aNum : aNum - bNum;
                    }
                    return asc ? bVal.localeCompare(aVal, 'zh') : aVal.localeCompare(bVal, 'zh');
                });
                rows.forEach(function(r) { tbody.appendChild(r); });
            });
        });
    })();
    </script>
</body>
</html>"""


class ReportGenerator:
    def __init__(self, output_dir: Path | None = None):
        self.output_dir = Path(output_dir) if output_dir else OUTPUT_REPORTS_DIR
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_html_report(
        self,
        statistics: dict,
        chart_paths: dict[str, dict[str, Path]],
        detail_rows: list[dict],
        findings: list[str] | None = None,
        analysis_duration: str = "",
    ) -> Path:
        chart_data = {}
        for name, paths in chart_paths.items():
            png_path = paths.get("png") if isinstance(paths, dict) else paths
            if png_path and Path(png_path).exists():
                chart_data[name] = self._image_to_base64(png_path)

        overview = statistics.get("overview", {})
        space_utilization = statistics.get("space_utilization", {})
        date_range = overview.get("date_range", "未知")

        template = Template(HTML_TEMPLATE)
        html_content = template.render(
            title=REPORT_TITLE,
            generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            date_range=date_range,
            overview=overview,
            space_utilization=space_utilization,
            chart_data=chart_data,
            detail_rows=detail_rows,
            findings=findings or [],
            analysis_duration=analysis_duration,
        )

        output_path = self.output_dir / "report.html"
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_content)

        logger.info(f"HTML报告已生成: {output_path}")
        return output_path

    @staticmethod
    def _image_to_base64(image_path: Path) -> str:
        with open(image_path, "rb") as f:
            return f"data:image/png;base64,{base64.b64encode(f.read()).decode('utf-8')}"

    def generate_excel_report(self, processor) -> Path:
        return processor.save_raw_excel(self.output_dir / "raw_data.xlsx")
