# 3-1.py
import os
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio

# ===== 1. 路径配置 =====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(SCRIPT_DIR, "..", "data_source", "restaurant.xlsx")
OUT_FILE = os.path.join(SCRIPT_DIR, "..", "page", "3-1.html")

df = pd.read_excel(FILE, sheet_name=0)

# ===== 2. 数据处理 =====
df_valid = df[["INSPECTION DATE", "SCORE", "GRADE"]].copy()
df_valid["INSPECTION DATE"] = pd.to_datetime(df_valid["INSPECTION DATE"], errors="coerce")
df_valid["SCORE"] = pd.to_numeric(df_valid["SCORE"], errors="coerce")
df_valid = df_valid.dropna(subset=["INSPECTION DATE", "SCORE"])
df_valid["YEAR"] = df_valid["INSPECTION DATE"].dt.year
df_valid["IS_PENDING"] = df_valid["GRADE"].astype(str).str.strip().isin(["N", "Z", "P"])

yearly_stats = df_valid.groupby("YEAR").agg(
    avg_score=("SCORE", "mean"),
    count=("SCORE", "count"),
    pending_pct=("IS_PENDING", lambda s: s.mean() * 100)
).reset_index()
yearly_stats = yearly_stats[yearly_stats["count"] > 100]

BG = "#FFFBEB"
LINE_COLOR = "#64748B"  
FILL_COLOR = "rgba(100, 116, 139, 0.15)" 
MAX_COLOR = "#EF4444"   
MIN_COLOR = "#10B981"   

max_idx = yearly_stats["avg_score"].idxmax()
min_idx = yearly_stats["avg_score"].idxmin()
max_year, max_score = yearly_stats.loc[max_idx, "YEAR"], yearly_stats.loc[max_idx, "avg_score"]
min_year, min_score = yearly_stats.loc[min_idx, "YEAR"], yearly_stats.loc[min_idx, "avg_score"]

fig = go.Figure()

# ===== 3. 添加背景分级色带 =====
x_min = yearly_stats["YEAR"].min() - 0.5
x_max = yearly_stats["YEAR"].max() + 0.5

fig.add_shape(type="rect", x0=x_min, x1=x_max, y0=0, y1=13, fillcolor="rgba(134, 239, 172, 0.1)", line_width=0, layer="below")
fig.add_shape(type="rect", x0=x_min, x1=x_max, y0=13, y1=27, fillcolor="rgba(253, 230, 138, 0.1)", line_width=0, layer="below")
fig.add_shape(type="rect", x0=x_min, x1=x_max, y0=27, y1=45, fillcolor="rgba(253, 164, 175, 0.1)", line_width=0, layer="below")

fig.add_annotation(x=x_max, y=6, text="<b>A 级</b>", showarrow=False, font=dict(size=14, color="#10B981"), xanchor="right", opacity=0.5)
fig.add_annotation(x=x_max, y=20, text="<b>B 级</b>", showarrow=False, font=dict(size=14, color="#D97706"), xanchor="right", opacity=0.5)
fig.add_annotation(x=x_max, y=32, text="<b>C 级</b>", showarrow=False, font=dict(size=14, color="#EF4444"), xanchor="right", opacity=0.5)

# ===== 4. 绘制面积折线图 =====
fig.add_trace(go.Scatter(
    x=yearly_stats["YEAR"], y=yearly_stats["avg_score"],
    mode="lines", line=dict(width=0, shape="spline"),
    fill="tozeroy", fillcolor=FILL_COLOR,
    hoverinfo="skip", showlegend=False
))

fig.add_trace(go.Scatter(
    x=yearly_stats["YEAR"], y=yearly_stats["avg_score"],
    mode="lines+markers",
    line=dict(color=LINE_COLOR, width=4, shape="spline"),
    marker=dict(size=10, color="#FFFFFF", line=dict(color=LINE_COLOR, width=2.5)),
    customdata=yearly_stats[["count", "pending_pct"]],
    hovertemplate=(
        "<b>%{x} 年</b><br>" +
        "平均扣分: <b>%{y:.2f}</b><br>" +
        "违规记录数: %{customdata[0]:,}<br>" +
        "待评级(N/Z/P)占比: %{customdata[1]:.1f}%<extra></extra>"
    ),
    showlegend=False
))

# ===== 5. 在折线上打分数（字往上抬高1.5个单位，防止遮挡） =====
for i, row in yearly_stats.iterrows():
    fig.add_trace(go.Scatter(
        x=[row["YEAR"]], 
        y=[row["avg_score"] + 3.5], # 👈 核心修改：Y轴坐标加1.5，把字提上去
        mode="text",
        text=[f"<b>{row['avg_score']:.1f}</b>"], 
        textposition="bottom center", # 居中对齐
        textfont=dict(family="Inter", size=13, color="#1F2937"),
        hoverinfo="skip",
        showlegend=False
    ))

# 高亮极值（去掉文字，只留圆点）
fig.add_trace(go.Scatter(x=[max_year], y=[max_score], mode="markers", marker=dict(size=16, color=MAX_COLOR, line=dict(color="#FFFFFF", width=2)), hoverinfo="skip", showlegend=False))
fig.add_trace(go.Scatter(x=[min_year], y=[min_score], mode="markers", marker=dict(size=16, color=MIN_COLOR, line=dict(color="#FFFFFF", width=2)), hoverinfo="skip", showlegend=False))

# ===== 6. 布局 =====
fig.update_layout(
    title=dict(
        text="全市卫生得分历年趋势",
        font=dict(family="Playfair Display, serif", size=24, color="#1F2937"),
        x=0.5, xanchor="center", y=0.95
    ),
    paper_bgcolor=BG,
    plot_bgcolor="rgba(0,0,0,0)",
    xaxis=dict(
        title="检查年份", showgrid=False, tickmode="linear", dtick=1,
        tickfont=dict(size=14, color="#4B5563")
    ),
    yaxis=dict(
        title="平均扣分 (分)", showgrid=False, gridcolor="#E5E7EB", zeroline=False,
        range=[0, 42] # 稍微放大一点Y轴上限，避免最顶部的字被切掉
    ),
    margin=dict(l=60, r=60, t=80, b=60),
    height=550,
    showlegend=False,
    hoverlabel=dict(bgcolor="white", bordercolor="#E5E7EB", font=dict(family="Inter", size=14, color="#1F2937"))
)

html_content = pio.to_html(fig, include_plotlyjs="../assets/plotly.min.js", full_html=False, config={"displayModeBar": False, "responsive": True})

final_html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>3-1 历年得分趋势</title>
    <style>
        body {{ background-color: {BG}; margin: 0; padding: 40px; display: flex; justify-content: center; font-family: 'Inter', -apple-system, sans-serif; }}
        .dashboard-card {{ background: #FFFFFF; width: 100%; max-width: 1100px; border-radius: 24px; padding: 20px; box-shadow: 0 12px 40px rgba(0, 0, 0, 0.04); border: 1px solid rgba(255, 255, 255, 0.8); }}
    </style>
</head>
<body>
    <div class="dashboard-card">
        {html_content}
    </div>
</body>
</html>
"""

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write(final_html)

print(f"✅ 3-1 文字上浮防遮挡版生成成功: {OUT_FILE}")