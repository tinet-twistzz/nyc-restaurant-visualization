# 2-1.py
import os
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from scipy import stats
from scipy.stats import chi2_contingency

# ===== 1. 路径配置 =====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(SCRIPT_DIR, "..", "data_source", "restaurant.xlsx")
OUT_FILE = os.path.join(SCRIPT_DIR, "..", "page", "2-1.html")

df = pd.read_excel(FILE, sheet_name=0)

# ===== 2. 数据提取与处理 =====
df_valid = df[["BORO", "SCORE", "GRADE"]].copy()
df_valid["SCORE"] = pd.to_numeric(df_valid["SCORE"], errors="coerce")
df_valid = df_valid.dropna(subset=["BORO", "SCORE", "GRADE"])

boro_counts = df_valid["BORO"].value_counts()
valid_boros = sorted(boro_counts[boro_counts > 50].index.tolist(), key=lambda x: -boro_counts[x])
df_valid = df_valid[df_valid["BORO"].isin(valid_boros)]

# --- ANOVA 检验 ---
groups = [df_valid[df_valid["BORO"] == b]["SCORE"] for b in valid_boros]
f_stat, p_value_anova = stats.f_oneway(*groups)
sig_anova = "***" if p_value_anova < 0.001 else ("**" if p_value_anova < 0.01 else ("*" if p_value_anova < 0.05 else "ns"))

# --- 卡方检验 ---
df_valid["GRADE"] = df_valid["GRADE"].astype(str).str.strip()
grade_counts = df_valid["GRADE"].value_counts()
valid_grades = [g for g in grade_counts.index if grade_counts[g] > 100] 
grade_order = [g for g in ["A", "B", "C", "Closed"] if g in valid_grades]
df_grade = df_valid[df_valid["GRADE"].isin(grade_order)]

cross_tab = pd.crosstab(df_grade["BORO"], df_grade["GRADE"])
chi2, p_value_chi, dof, expected = chi2_contingency(cross_tab)
sig_chi = "***" if p_value_chi < 0.001 else ("**" if p_value_chi < 0.01 else ("*" if p_value_chi < 0.05 else "ns"))

# 效应量：显著不等于差距大
grand_mean = df_valid["SCORE"].mean()
eta_sq = sum(len(g) * (g.mean() - grand_mean) ** 2 for g in groups) / ((df_valid["SCORE"] - grand_mean) ** 2).sum()
cramers_v = (chi2 / (cross_tab.values.sum() * (min(cross_tab.shape) - 1))) ** 0.5

percent_df = cross_tab.div(cross_tab.sum(axis=1), axis=0) * 100
percent_df = percent_df.reindex(valid_boros)

BG = "#FFFBEB"
colors_box = ["#94A3B8", "#86EFAC", "#FDA4AF", "#FDE68A", "#CBD5E1"]
color_map_grade = {
    "A": "#86EFAC", "B": "#FDE68A", "C": "#FDA4AF", "Closed": "#94A3B8"
}

# ===== 3. 构建左侧：极简箱线图 =====
fig_box = go.Figure()
for i, b in enumerate(valid_boros):
    group_data = df_valid[df_valid["BORO"] == b]["SCORE"]
    fig_box.add_trace(go.Box(
        y=group_data, name=b,
        marker_color=colors_box[i % len(colors_box)],
        boxpoints=False,      
        line=dict(width=2, color="#4B5563"),
        fillcolor=colors_box[i % len(colors_box)],
        opacity=0.8, width=0.4,
        hovertemplate=f"<b>{b}</b><br>中位数: %{{median}}<extra></extra>",
        showlegend=False
    ))

fig_box.update_layout(
    title=dict(text=f"卫生得分对比<br><span style='font-size:13px;color:#6B7280'>ANOVA: {sig_anova} (P={p_value_anova:.3f})</span>", x=0.5, xanchor="center", font=dict(size=18)),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    yaxis=dict(title="卫生得分 (扣分)", range=[-2, 60], gridcolor="#E5E7EB", zeroline=False),
    xaxis=dict(showticklabels=False),
    margin=dict(l=40, r=20, t=70, b=10), height=450, showlegend=False
)

# ===== 4. 构建右侧：百分比堆叠柱状图 =====
fig_bar = go.Figure()
for g in grade_order:
    if g in percent_df.columns:
        fig_bar.add_trace(go.Bar(
            x=valid_boros, y=percent_df[g], name=g,
            marker_color=color_map_grade.get(g, "#CBD5E1"),
            text=[f"{val:.1f}%" for val in percent_df[g]],
            textposition="inside", insidetextanchor="middle",
            textfont=dict(color="#374151" if g in ["A", "B"] else "white", size=12),
            hovertemplate="<b>%{x}</b><br>等级 %{name}: %{y:.1f}%<extra></extra>"
        ))

fig_bar.update_layout(
    title=dict(text=f"卫生评级构成<br><span style='font-size:13px;color:#6B7280'>卡方检验: {sig_chi} (P={p_value_chi:.3f})</span>", x=0.5, xanchor="center", font=dict(size=18)),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    barmode="stack",
    yaxis=dict(title="占比 (%)", range=[0, 100], gridcolor="#E5E7EB"),
    xaxis=dict(showticklabels=False),
    legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5), # 图例放到底部
    margin=dict(l=40, r=20, t=70, b=40), height=450
)

# ===== 5. 生成 HTML =====
div_box = pio.to_html(fig_box, include_plotlyjs="../assets/plotly.min.js", full_html=False, config={"displayModeBar": False})
div_bar = pio.to_html(fig_bar, include_plotlyjs=False, full_html=False, config={"displayModeBar": False})

# 生成完美对齐的 X 轴标签和 N 值（使用 Grid 布局）
bottom_labels_html = '<div class="label-row">'
for b in valid_boros:
    count = len(df_valid[df_valid["BORO"] == b])
    bottom_labels_html += f'''
    <div class="label-item">
        <div class="label-name">{b}</div>
        <div class="label-count">N={count:,}</div>
    </div>'''
bottom_labels_html += '</div>'

final_html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>2-1 行政区深度对比</title>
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
            padding: 20px;
            box-shadow: 0 12px 40px rgba(0, 0, 0, 0.04), 0 1px 5px rgba(0, 0, 0, 0.02);
            border: 1px solid rgba(255, 255, 255, 0.8);
        }}
        .main-title {{
            text-align: center;
            font-family: 'Playfair Display', serif;
            font-size: 24px;
            color: #1F2937;
            margin: 10px 0 0 0;
            font-weight: bold;
        }}
        .grid-container {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 40px;
        }}
        .chart-col {{
            display: flex;
            flex-direction: column;
        }}
        /* 完美对齐的底部标签行 */
        .label-row {{
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            padding: 0 30px; /* 微调以对齐图表内部空间 */
            margin-top: -10px;
        }}
        .label-item {{
            text-align: center;
        }}
        .label-name {{
            font-size: 14px;
            color: #374151;
            margin-bottom: 4px;
            font-weight: 500;
        }}
        .label-count {{
            font-size: 13px;
            color: #6B7280;
            font-weight: 600;
        }}
    </style>
</head>
<body>
    <div class="dashboard-card">
        <div class="main-title">各行政区卫生得分差异</div>
        <div class="grid-container">
            <!-- 左侧 -->
            <div class="chart-col">
                {div_box}
                {bottom_labels_html}
            </div>
            <!-- 右侧 -->
            <div class="chart-col">
                {div_bar}
                {bottom_labels_html}
            </div>
        </div>
    </div>
</body>
</html>
"""

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write(final_html)

print(f"✅ 2-1 完美对齐版已生成: {OUT_FILE}")