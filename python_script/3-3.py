# 3-3.py
import os
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.io as pio

# ===== 1. 路径配置 =====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(SCRIPT_DIR, "..", "data_source", "restaurant.xlsx")
OUT_FILE = os.path.join(SCRIPT_DIR, "..", "page", "3-3.html")

df = pd.read_excel(FILE, sheet_name=0)

# ===== 2. 数据处理 =====
df_valid = df[["INSPECTION DATE", "BORO", "SCORE", "GRADE"]].copy()
df_valid["INSPECTION DATE"] = pd.to_datetime(df_valid["INSPECTION DATE"], errors="coerce")
df_valid["SCORE"] = pd.to_numeric(df_valid["SCORE"], errors="coerce")
df_valid = df_valid.dropna(subset=["INSPECTION DATE", "BORO", "SCORE"])

df_valid["YEAR"] = df_valid["INSPECTION DATE"].dt.year
df_valid["IS_PENDING"] = df_valid["GRADE"].astype(str).str.strip().isin(["N", "Z", "P"])

year_counts = df_valid["YEAR"].value_counts()
valid_years = sorted(year_counts[year_counts > 100].index.tolist())
valid_years = [int(y) for y in valid_years if y >= 2016]

boro_counts = df_valid["BORO"].value_counts()
valid_boros = sorted(boro_counts[boro_counts > 100].index.tolist())

yearly_stats = df_valid.groupby(["YEAR", "BORO"]).agg(
    median_score=("SCORE", "median"),
    count=("SCORE", "count"),
    pending_pct=("IS_PENDING", lambda s: s.mean() * 100)
).reset_index()

BG = "#FFFBEB"

boro_colors = {
    "Manhattan": "#3B82F6", "Brooklyn": "#10B981", "Queens": "#F59E0B", 
    "Bronx": "#E11D48", "Staten Island": "#8B5CF6"
}

# ===== 3. 构建 2x3 网格 =====
# 这里我们在第 6 个位置放一个全局对比图
subplot_titles = [f"<b>{b}</b>" for b in valid_boros] + ["<b>全部行政区趋势对比</b>"]

fig = make_subplots(
    rows=2, cols=3,
    subplot_titles=subplot_titles,
    vertical_spacing=0.15,
    horizontal_spacing=0.08
)

# 遍历 5 个独立区，画在 (1,1) 到 (2,2)
for i, boro in enumerate(valid_boros):
    r = i // 3 + 1
    c = i % 3 + 1
    
    boro_data = yearly_stats[yearly_stats["BORO"] == boro].sort_values("YEAR")
    color = boro_colors.get(boro, "#CBD5E1")
    
    hex_color = color.lstrip('#')
    rgb = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    fill_color = f"rgba({rgb[0]}, {rgb[1]}, {rgb[2]}, 0.2)"
    
    # 面积底色
    fig.add_trace(go.Scatter(
        x=boro_data["YEAR"], y=boro_data["median_score"],
        mode="lines", line=dict(width=0, shape="spline"),
        fill="tozeroy", fillcolor=fill_color,
        hoverinfo="skip", showlegend=False
    ), row=r, col=c)

    # 主线
    fig.add_trace(go.Scatter(
        x=boro_data["YEAR"], y=boro_data["median_score"],
        mode="lines+markers",
        line=dict(color=color, width=3, shape="spline"),
        marker=dict(size=6, color="#FFFFFF", line=dict(color=color, width=2)),
        customdata=boro_data[["count", "pending_pct"]],
        hovertemplate=(
            f"<b>{boro}</b><br>" +
            "年份: %{x}<br>" +
            "中位数得分: <b>%{y:.1f}</b><br>" +
            "违规记录数: %{customdata[0]:,}<br>" +
            "待评级(N/Z/P)占比: %{customdata[1]:.1f}%<extra></extra>"
        ),
        showlegend=False
    ), row=r, col=c)

    fig.update_xaxes(
        tickmode="array", tickvals=[2016, 2019, 2022], ticktext=["16年", "19年", "22年"],
        showgrid=False, row=r, col=c
    )
    fig.update_yaxes(
        showgrid=True, gridcolor="rgba(229, 231, 235, 0.5)", zeroline=False,
        range=[5, 22], row=r, col=c
    )

# ===== 4. 绘制第 6 个格子：全局对比图 =====
# 在第 2 行第 3 列画所有区的折线（不加面积色块，避免全糊在一起）
for boro in valid_boros:
    boro_data = yearly_stats[yearly_stats["BORO"] == boro].sort_values("YEAR")
    color = boro_colors.get(boro, "#CBD5E1")
    
    fig.add_trace(go.Scatter(
        x=boro_data["YEAR"], y=boro_data["median_score"],
        mode="lines",
        line=dict(color=color, width=2.5, shape="spline"),
        name=boro,
        customdata=boro_data[["count", "pending_pct"]],
        hovertemplate=(
            f"<b>{boro}</b><br>" +
            "年份: %{x}<br>" +
            "得分: <b>%{y:.1f}</b><br>" +
            "违规记录数: %{customdata[0]:,}<br>" +
            "待评级(N/Z/P)占比: %{customdata[1]:.1f}%<extra></extra>"
        ),
        showlegend=False
    ), row=2, col=3)

fig.update_xaxes(
    tickmode="array", tickvals=[2016, 2019, 2022], ticktext=["16年", "19年", "22年"],
    showgrid=False, row=2, col=3
)
fig.update_yaxes(
    showgrid=True, gridcolor="rgba(229, 231, 235, 0.5)", zeroline=False,
    range=[5, 22], row=2, col=3
)

# ===== 5. 布局设置 =====
fig.update_layout(
    title=dict(
        text="各行政区时序演变对比",
        font=dict(family="Playfair Display, serif", size=24, color="#1F2937"),
        x=0.5, xanchor="center", y=0.96
    ),
    paper_bgcolor=BG,
    plot_bgcolor="rgba(0,0,0,0)",
    height=700,
    margin=dict(l=60, r=40, t=100, b=60),
    hoverlabel=dict(bgcolor="white", bordercolor="#E5E7EB", font=dict(family="Inter", size=14, color="#1F2937"))
)

# 统一修改子标题的字体
for ann in fig.layout.annotations:
    ann.font = dict(size=15, color="#1F2937", family="Inter")

# ===== 6. 生成 HTML =====
html_content = pio.to_html(fig, include_plotlyjs="../assets/plotly.min.js", full_html=False, config={"displayModeBar": False, "responsive": True})

final_html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>3-3 多面板演变趋势</title>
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

print(f"✅ 3-3 多面板+汇总图版生成成功: {OUT_FILE}")