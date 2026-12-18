# 1-2.py
import os
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio

# ===== 1. 路径配置 =====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(SCRIPT_DIR, "..", "data_source", "restaurant.xlsx")
OUT_FILE = os.path.join(SCRIPT_DIR, "..", "page", "1-2.html")

df = pd.read_excel(FILE, sheet_name=0)

# ===== 2. 数据提取 =====
score_data = pd.to_numeric(df["SCORE"], errors="coerce").dropna()

mean_val = score_data.mean()
median_val = score_data.median()
skew_val = score_data.skew()
count_val = len(score_data)

# 计算四分位数 Q1 和 Q3
q1_val = score_data.quantile(0.25)
q3_val = score_data.quantile(0.75)

BG = "#FFFBEB"

# ===== 3. 绘制图表 =====
fig = go.Figure()

# 背景色带分层
fig.add_shape(type="rect", x0=-0.5, x1=1.5, y0=0, y1=13, 
              fillcolor="rgba(134, 239, 172, 0.15)", line_width=0, layer="below")
fig.add_shape(type="rect", x0=-0.5, x1=1.5, y0=13, y1=27, 
              fillcolor="rgba(253, 230, 138, 0.15)", line_width=0, layer="below")
fig.add_shape(type="rect", x0=-0.5, x1=1.5, y0=27, y1=60, 
              fillcolor="rgba(253, 164, 175, 0.15)", line_width=0, layer="below")

# --- 绘制小提琴（隐藏内部箱线图） ---
fig.add_trace(go.Violin(
    y=score_data,
    name="整体得分",
    box_visible=False,       # 隐藏杂乱的内部线框
    meanline_visible=False,  
    points=False,           
    fillcolor="rgba(134, 239, 172, 0.7)",    
    line_color="#4B5563",   
    line_width=1.5,
    # 仅保留纯正的中文悬停得分
    hovertemplate="<b>得分：%{y}</b><extra></extra>",
    hoveron="violins"
))

# --- 用红色虚线标出 Q1 和 Q3 的辅助线 ---
# Q3 辅助线
fig.add_shape(type="line", x0=-0.1, x1=0.8, y0=q3_val, y1=q3_val,
              line=dict(color="#EF4444", width=1.5, dash="dash"))
# Q1 辅助线
fig.add_shape(type="line", x0=-0.1, x1=0.8, y0=q1_val, y1=q1_val,
              line=dict(color="#EF4444", width=1.5, dash="dash"))

# --- 添加标注 ---
annotations = [
    # 右侧评级标签
    dict(x=1.3, y=6.5, xref="x", yref="y", text="A级 (0-13分)", showarrow=False, font=dict(size=12, color="#6B7280"), xanchor="right"),
    dict(x=1.3, y=20, xref="x", yref="y", text="B级 (14-27分)", showarrow=False, font=dict(size=12, color="#6B7280"), xanchor="right"),
    dict(x=1.3, y=38, xref="x", yref="y", text="C级 (28分+)", showarrow=False, font=dict(size=12, color="#6B7280"), xanchor="right"),
    
    # Q1 和 Q3 标签
    dict(x=0.85, y=q3_val, xref="x", yref="y", text=f"Q3: {q3_val}", showarrow=False, font=dict(size=12, color="#EF4444"), xanchor="left"),
    dict(x=0.85, y=q1_val, xref="x", yref="y", text=f"Q1: {q1_val}", showarrow=False, font=dict(size=12, color="#EF4444"), xanchor="left")
]

fig.update_layout(
    title=dict(
        text="整体卫生得分分布特征",
        font=dict(family="Playfair Display, serif", size=24, color="#1F2937"),
        x=0.5, xanchor="center", y=0.95
    ),
    annotations=annotations,
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    yaxis=dict(
        title="卫生得分 (扣分；上限60，另有3.9%更高分记录未显示)",
        showgrid=True,
        gridcolor="#E5E7EB",
        zeroline=False,
        range=[-2, 60] 
    ),
    xaxis=dict(showticklabels=False, range=[-0.5, 1.5]), # 给右侧标签留出空间
    margin=dict(l=60, r=40, t=80, b=60),
    height=550,
    showlegend=False,
    # 设定极简白框悬停
    hoverlabel=dict(bgcolor="white", bordercolor="#E5E7EB", font=dict(family="Inter", size=14, color="#1F2937"))
)

# ===== 4. 生成 HTML =====
html_content = pio.to_html(
    fig, 
    include_plotlyjs="../assets/plotly.min.js", 
    full_html=False, 
    config={"displayModeBar": False, "responsive": True}
)

final_html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>1-2 卫生得分统计特征</title>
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
            max-width: 900px;
            border-radius: 24px;
            padding: 20px 20px 10px 20px;
            box-shadow: 0 12px 40px rgba(0, 0, 0, 0.04), 0 1px 5px rgba(0, 0, 0, 0.02);
            border: 1px solid rgba(255, 255, 255, 0.8);
        }}
        .kpi-container {{
            display: flex;
            justify-content: space-around;
            background: #F8FAFC;
            border-radius: 16px;
            padding: 20px;
            margin: 0 20px 20px 20px;
            border: 1px solid #F1F5F9;
        }}
        .kpi-item {{
            text-align: center;
        }}
        .kpi-value {{
            font-size: 28px;
            font-weight: bold;
            color: #1F2937;
            font-family: 'Playfair Display', serif;
        }}
        .kpi-label {{
            font-size: 13px;
            color: #6B7280;
            margin-top: 5px;
        }}
    </style>
</head>
<body>
    <div class="dashboard-card">
        {html_content}
        
        <div class="kpi-container">
            <div class="kpi-item">
                <div class="kpi-value">{mean_val:.1f}</div>
                <div class="kpi-label">均值 (Mean)</div>
            </div>
            <div class="kpi-item">
                <div class="kpi-value">{median_val:.1f}</div>
                <div class="kpi-label">中位数 (Median)</div>
            </div>
            <div class="kpi-item">
                <div class="kpi-value">{skew_val:.2f}</div>
                <div class="kpi-label">偏度 (Skewness)</div>
            </div>
            <div class="kpi-item">
                <div class="kpi-value">{count_val:,}</div>
                <div class="kpi-label">违规记录数 (N)</div>
            </div>
        </div>
    </div>
</body>
</html>
"""

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write(final_html)

print(f"✅ 1-2 最终版生成完毕: {OUT_FILE}")