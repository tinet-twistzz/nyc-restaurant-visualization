# 1-1.py
import os
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio

# ===== 1. 路径配置 =====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(SCRIPT_DIR, "..", "data_source", "restaurant.xlsx")
OUT_FILE = os.path.join(SCRIPT_DIR, "..", "page", "1-1.html")

df = pd.read_excel(FILE, sheet_name=0)

# ===== 2. 数据提取 =====
df["INSPECTION DATE"] = pd.to_datetime(df["INSPECTION DATE"], errors="coerce")
df["YEAR"] = df["INSPECTION DATE"].dt.year
df["GRADE"] = df["GRADE"].astype(str) 

df_valid = df.dropna(subset=["YEAR"]).copy()
df_valid["YEAR"] = df_valid["YEAR"].astype(int)

year_grade = df_valid.groupby(["YEAR", "GRADE"]).size().reset_index(name="COUNT")
years = sorted(year_grade["YEAR"].unique())

# ===== 3. 配色 =====
color_map = {
    "A":      "#86EFAC",
    "B":      "#FDE68A",
    "C":      "#FDA4AF",
    "Closed": "#94A3B8",
    "N":      "#E2E8F0", 
    "P":      "#E2E8F0",
    "Z":      "#E2E8F0"
}
def pick_color(g):
    return color_map.get(str(g), "#CBD5E1")

def pick_text_color(g):
    if g in ["B", "A", "N", "P", "Z"]: return "#374151" 
    return "white"

BG = "#FFFBEB"

# ==========================================
# 图 1：左侧历年同心嵌套环（独立图表，绝对固定）
# ==========================================
fig_left = go.Figure()

start_radius = 0.05
step_radius = 0.9 / len(years) 

for i, y in enumerate(years):
    y_data = year_grade[year_grade["YEAR"] == y]
    inner = start_radius + i * step_radius
    outer = inner + step_radius * 0.8 
    
    fig_left.add_trace(go.Pie(
        labels=y_data["GRADE"], 
        values=y_data["COUNT"], 
        hole=inner, 
        marker=dict(colors=[pick_color(g) for g in y_data["GRADE"]], line=dict(color=BG, width=1.5)),
        textinfo="none", # 干净无文字
        hovertemplate=f"<b>{y}年</b> - %{{label}}<br>数量：%{{value}}<br>占比：%{{percent}}<extra></extra>",
        sort=False,
        showlegend=False
    ))

fig_left.add_annotation(
    text="<span style='font-size:12px;color:#9CA3AF'>2016-2023</span>",
    x=0.5, y=0.5, showarrow=False
)

fig_left.update_layout(
    title=dict(
        text="历年评级", 
        font=dict(size=16, color="#4B5563", family="Inter"), 
        x=0.5, xanchor="center"
    ),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=20, r=20, t=50, b=20),
    height=500
)

# ==========================================
# 图 2：右侧单年环形图（带滑块交互）
# ==========================================
fig_right = go.Figure()

latest_year = years[-1]
latest_data = year_grade[year_grade["YEAR"] == latest_year]
latest_count = latest_data["COUNT"].sum()

fig_right.add_trace(go.Pie(
    labels=latest_data["GRADE"], 
    values=latest_data["COUNT"], 
    hole=0.6, 
    # 把右侧饼图占用的垂直空间缩小，给底部的字留出位置
    domain=dict(y=[0.25, 1.0]), 
    marker=dict(colors=[pick_color(g) for g in latest_data["GRADE"]], line=dict(color=BG, width=2)),
    texttemplate="<b>%{label}</b><br>%{value}",
    textposition="inside", 
    insidetextorientation="horizontal",
    textfont=dict(size=14, family="Inter"),
    hovertemplate="<b>%{label}</b><br>数量：%{value}<br>占比：%{percent}<extra></extra>",
    sort=False,
    showlegend=False
))

# 底部 KPI 文字（下移到 y=0.1）
fig_right.add_annotation(
    text=f"<b style='font-size:36px;color:#1F2937'>{latest_count:,}</b> <span style='font-size:14px;color:#6B7280'>{latest_year}年记录总数</span>",
    x=0.5, y=0.1, xref="paper", yref="paper", showarrow=False, align="center",
    name="kpi_text"
)

# 滑块配置
steps = []
for y in years:
    y_data = year_grade[year_grade["YEAR"] == y]
    y_count = y_data["COUNT"].sum()
    
    step = dict(
        method="update",
        args=[
            {"labels": [y_data["GRADE"]], 
             "values": [y_data["COUNT"]], 
             "marker.colors": [[pick_color(g) for g in y_data["GRADE"]]],
             "textfont.color": [[pick_text_color(g) for g in y_data["GRADE"]]]},
            {"annotations[0].text": f"<b style='font-size:36px;color:#1F2937'>{y_count:,}</b> <span style='font-size:14px;color:#6B7280'>{y}年记录总数</span>"}
        ],
        label=str(y)
    )
    steps.append(step)

sliders = [dict(
    active=len(years)-1,
    currentvalue={"prefix": "<b>年份: </b>", "font": {"size": 14, "color": "#1F2937"}},
    pad={"t": 10, "b": 10}, # 减少滑块上方的多余留白
    len=0.9, x=0.5, xanchor="center",
    steps=steps,
    bgcolor="#E5E7EB", bordercolor="#D1D5DB", borderwidth=1,
    tickcolor="#9CA3AF", font={"size": 13, "color": "#4B5563"}
)]

fig_right.update_layout(
    title=dict(
        text="年度评级", 
        font=dict(size=16, color="#4B5563", family="Inter"), 
        x=0.5, xanchor="center"
    ),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=20, r=20, t=50, b=110), # 加大底部边距，容纳 KPI 和滑块
    height=500,
    sliders=sliders
)

# ==========================================
# 生成 HTML 与极简 CSS 布局
# ==========================================
div_left = pio.to_html(fig_left, include_plotlyjs="../assets/plotly.min.js", full_html=False, config={"displayModeBar": False})
div_right = pio.to_html(fig_right, include_plotlyjs=False, full_html=False, config={"displayModeBar": False})

final_html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>1-1 卫生评级宏观分布</title>
    <style>
        body {{
            background-color: {BG};
            margin: 0;
            padding: 40px;
            display: flex;
            justify-content: center;
            font-family: 'Inter', -apple-system, sans-serif;
        }}
        .dashboard-card {{
            background: #FFFFFF;
            width: 100%;
            max-width: 1200px;
            border-radius: 24px;
            padding: 20px 40px;
            box-shadow: 0 12px 40px rgba(0, 0, 0, 0.04), 0 1px 5px rgba(0, 0, 0, 0.02);
            border: 1px solid rgba(255, 255, 255, 0.8);
        }}
        .main-title {{
            text-align: center;
            font-family: 'Playfair Display', serif;
            font-size: 24px;
            color: #1F2937;
            margin-top: 10px;
            margin-bottom: 20px;
            font-weight: bold;
        }}
        /* 图例居中 */
        .custom-legend {{
            display: flex;
            justify-content: center;
            gap: 20px;
            margin-bottom: 12px;
            font-size: 14px;
            color: #4B5563;
        }}
        .legend-item {{
            display: flex;
            align-items: center;
            gap: 6px;
        }}
        .legend-color {{
            width: 14px;
            height: 14px;
            border-radius: 4px;
        }}
        /* 绝对相等的双列网格 */
        .grid-container {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
        }}
    </style>
</head>
<body>
    <div class="dashboard-card">
        <div class="main-title">历年评级分布与变化</div>
        
        <!-- 顶部公共图例 -->
        <div class="custom-legend">
            <div class="legend-item"><div class="legend-color" style="background:#86EFAC;"></div>A</div>
            <div class="legend-item"><div class="legend-color" style="background:#FDE68A;"></div>B</div>
            <div class="legend-item"><div class="legend-color" style="background:#FDA4AF;"></div>C</div>
            <div class="legend-item"><div class="legend-color" style="background:#94A3B8;"></div>Closed</div>
            <div class="legend-item"><div class="legend-color" style="background:#E2E8F0;"></div>待评级 N/P/Z（非卫生等级）</div>
        </div>
        <div class="grid-container">
            <!-- 左侧容器 -->
            <div>{div_left}</div>
            <!-- 右侧容器 -->
            <div>{div_right}</div>
        </div>
    </div>
</body>
</html>
"""

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write(final_html)

print(f"✅ 终极版图表已生成: {OUT_FILE}")