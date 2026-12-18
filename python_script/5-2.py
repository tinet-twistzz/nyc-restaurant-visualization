# 5-2.py
import os
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.io as pio

# ===== 1. 路径配置 =====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(SCRIPT_DIR, "..", "data_source", "restaurant.xlsx")
OUT_FILE = os.path.join(SCRIPT_DIR, "..", "page", "5-2.html")

df = pd.read_excel(FILE, sheet_name=0)

# ===== 2. 数据处理 =====
df_valid = df[["CUISINE DESCRIPTION", "SCORE"]].copy()
df_valid["SCORE"] = pd.to_numeric(df_valid["SCORE"], errors="coerce")
df_valid = df_valid.dropna(subset=["CUISINE DESCRIPTION", "SCORE"])
df_valid["CUISINE"] = df_valid["CUISINE DESCRIPTION"].astype(str).str.strip().str.title()

# 获取 Top 15 菜系
cuisine_counts = df_valid["CUISINE"].value_counts()
valid_cuisines = cuisine_counts[cuisine_counts > 100].head(15).index.tolist()

df_plot = df_valid[df_valid["CUISINE"].isin(valid_cuisines)]
df_plot = df_plot[(df_plot["SCORE"] >= 0) & (df_plot["SCORE"] <= 40)]

cuisine_zh_dict = {
    "American": "美餐", "Chinese": "中餐", "Cafe/Coffee/Tea": "咖啡/茶饮", 
    "Pizza": "披萨", "Italian": "意餐", "Mexican": "墨西哥餐", 
    "Japanese": "日料", "Latin American": "拉美餐", "Caribbean": "加勒比餐",
    "Bakery Products/Desserts": "烘焙/甜点", "Chicken": "炸鸡", "Spanish": "西班牙餐",
    "Indian": "印度餐", "Korean": "韩餐", "Thai": "泰餐", "French": "法餐",
    "Coffee/Tea": "咖啡/茶饮", "Hamburgers": "汉堡", "Seafood": "海鲜", "Donuts": "甜甜圈",
    "Sandwiches": "三明治"
}

def format_label(c):
    zh = cuisine_zh_dict.get(c, "")
    return f"{c} ({zh})" if zh else c

medians = df_plot.groupby("CUISINE")["SCORE"].median().sort_values(ascending=True)
valid_cuisines = medians.index.tolist()

BG = "#FFFBEB"

fig = go.Figure()
left_html = ""
ROW_HEIGHT = 50 
total_height = len(valid_cuisines) * ROW_HEIGHT

# ===== 3. 绘制右侧图表 =====
for idx, cuisine in enumerate(valid_cuisines):
    scores = df_plot[df_plot["CUISINE"] == cuisine]["SCORE"]
    cnt = len(scores)
    
    q10 = scores.quantile(0.10) 
    q90 = scores.quantile(0.90) 
    median = scores.median()
    
    fig.add_trace(go.Scatter(
        x=[q10, q90, q90, q10], y=[idx, idx, idx, idx],
        fill="toself", fillcolor="rgba(148, 163, 184, 0.15)",
        line=dict(color="rgba(255,255,255,0)"),
        hoverinfo="skip", showlegend=False
    ))
    
    fig.add_trace(go.Scatter(
        x=[q10, q90], y=[idx, idx], mode="lines",
        line=dict(color="#94A3B8", width=2), hoverinfo="skip", showlegend=False
    ))
    
    fig.add_trace(go.Scatter(x=[q10], y=[idx], mode="markers", marker=dict(color="#10B981", size=10, line=dict(color="white", width=1)), hovertemplate=f"<b>{cuisine}</b><br>前 10% 优秀下限: {q10:.1f} 分<extra></extra>", showlegend=False))
    fig.add_trace(go.Scatter(x=[q90], y=[idx], mode="markers", marker=dict(color="#EF4444", size=10, line=dict(color="white", width=1)), hovertemplate=f"<b>{cuisine}</b><br>后 10% 危险上限: {q90:.1f} 分<extra></extra>", showlegend=False))
    fig.add_trace(go.Scatter(x=[median], y=[idx], mode="markers", marker=dict(color="#1F2937", size=14, line=dict(color="white", width=2)), hovertemplate=f"<b>{cuisine}</b><br>中位数: {median:.1f} 分<extra></extra>", showlegend=False))

    # 左侧行
    left_html += f"""
    <div title="违规记录数 N = {cnt:,} 条" style="height: {ROW_HEIGHT}px; display: flex; align-items: center; justify-content: flex-end; padding-right: 20px; box-sizing: border-box;">
        <span style="font-size: 13px; color: #374151; font-family: Inter; font-weight: 500; cursor: help; white-space: nowrap;">
            {format_label(cuisine)}
        </span>
    </div>
    """

# ===== 4. 分界线 =====
y_max = len(valid_cuisines) - 0.5
fig.add_shape(type="line", x0=13, x1=13, y0=-0.5, y1=y_max, line=dict(color="#10B981", width=2, dash="dash"))
fig.add_annotation(x=13, y=y_max + 0.5, text="<b>A/B 分界线 (13分)</b>", showarrow=False, font=dict(size=12, color="#10B981"), bgcolor="rgba(255,255,255,0.8)")

fig.add_shape(type="line", x0=27, x1=27, y0=-0.5, y1=y_max, line=dict(color="#FDE68A", width=2, dash="dash"))
fig.add_annotation(x=27, y=y_max + 0.5, text="<b>B/C 分界线 (27分)</b>", showarrow=False, font=dict(size=12, color="#D97706"), bgcolor="rgba(255,255,255,0.8)")

# ===== 5. 布局设置 =====
fig.update_layout(
    # 【修改点1】：彻底删掉 Plotly 里的标题
    paper_bgcolor="rgba(0,0,0,0)", 
    plot_bgcolor="rgba(0,0,0,0)",
    xaxis=dict(title="卫生得分 (扣分；仅显示 0–40 分记录)", showgrid=True, gridcolor="rgba(229, 231, 235, 0.5)", zeroline=False, range=[0, 40]),
    yaxis=dict(showgrid=False, showticklabels=False, range=[-0.5, y_max]),
    margin=dict(l=0, r=40, t=40, b=60), # 顶部边距减小
    height=total_height + 100
)

html_content = pio.to_html(fig, include_plotlyjs="../assets/plotly.min.js", full_html=False, config={"displayModeBar": False, "responsive": True})

# ===== 6. 拼装最终 HTML =====
final_html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>5-2 菜系内部稳定性</title>
    <style>
        body {{ background-color: {BG}; margin: 0; padding: 40px; display: flex; justify-content: center; font-family: 'Inter', -apple-system, sans-serif; }}
        .dashboard-card {{ background: #FFFFFF; width: 100%; max-width: 1200px; border-radius: 24px; padding: 20px; box-shadow: 0 12px 40px rgba(0, 0, 0, 0.04); border: 1px solid rgba(255, 255, 255, 0.8); }}
        
        /* 【修改点2】：HTML 标题绝对居中 */
        .main-title {{
            text-align: center;
            font-family: 'Playfair Display', serif;
            font-size: 24px;
            color: #1F2937;
            margin-top: 10px;
            margin-bottom: 6px;
            font-weight: bold;
        }}
        .subtitle {{
            text-align: center;
            font-size: 14px;
            color: #6B7280;
            margin-bottom: 20px;
        }}
        .symbol-legend {{
            display: flex;
            justify-content: center;
            flex-wrap: wrap;
            gap: 22px;
            margin: -8px 0 16px;
            font-size: 12px;
            color: #4B5563;
            font-family: Inter, sans-serif;
        }}
        .symbol-legend span {{ display: inline-flex; align-items: center; gap: 6px; }}
        .lg-dot {{ width: 10px; height: 10px; border-radius: 50%; display: inline-block; }}
        .lg-bar {{ width: 20px; height: 6px; border-radius: 3px; display: inline-block; }}

        .chart-wrapper {{ display: flex; position: relative; }}
        /* 【修改点3】：左侧宽度拉大到 280px，防止溢出 */
        .left-panel {{ width: 280px; padding-top: 40px; padding-bottom: 60px; }}
        .right-panel {{ flex-grow: 1; }}
        
        .js-plotly-plot .plotly .main-svg {{ background: transparent !important; }}
    </style>
</head>
<body>
    <div class="dashboard-card">
        <!-- HTML 居中大标题 -->
        <div class="main-title">菜系内部得分稳定性差异</div>
        <div class="subtitle">比较 Top 15 菜系 P10–P90 区间与中位数</div>
        <div class="symbol-legend">
            <span><i class="lg-dot" style="background:#10B981;"></i>P10 下限</span>
            <span><i class="lg-dot" style="background:#EF4444;"></i>P90 上限</span>
            <span><i class="lg-dot" style="background:#1F2937;"></i>中位数</span>
            <span><i class="lg-bar" style="background:rgba(148,163,184,0.45);"></i>P10–P90 区间</span>
        </div>
        <div class="chart-wrapper">
            <!-- 左侧列表 -->
            <div class="left-panel">
                {left_html}
            </div>
            <!-- 右侧图表 -->
            <div class="right-panel">
                {html_content}
            </div>
        </div>
    </div>
</body>
</html>
"""

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write(final_html)

print(f"✅ 5-2 左侧加宽+标题绝对居中版生成成功: {OUT_FILE}")