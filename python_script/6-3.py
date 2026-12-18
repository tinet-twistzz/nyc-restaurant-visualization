# 6-3.py
import os
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.io as pio
from scipy import stats

# ===== 1. 路径配置 =====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(SCRIPT_DIR, "..", "data_source", "restaurant.xlsx")
OUT_FILE = os.path.join(SCRIPT_DIR, "..", "page", "6-3.html")

df = pd.read_excel(FILE, sheet_name=0)

# ===== 2. 数据提取与配对（检查事件级）=====
df_valid = df[["CAMIS", "INSPECTION DATE", "INSPECTION TYPE", "SCORE"]].copy()
df_valid["INSPECTION DATE"] = pd.to_datetime(df_valid["INSPECTION DATE"], errors="coerce")
df_valid["SCORE"] = pd.to_numeric(df_valid["SCORE"], errors="coerce")
df_valid["TYPE"] = df_valid["INSPECTION TYPE"].astype(str).str.upper()
df_valid = df_valid.dropna(subset=["CAMIS", "INSPECTION DATE", "SCORE", "TYPE"])

# SCORE 是「一次检查的总扣分」，同一次检查的每条违规行都重复这个分数，
# 所以配对前必须先压成检查事件，否则一次检查会被算成多条。
df_event = df_valid.drop_duplicates(
    subset=["CAMIS", "INSPECTION DATE", "TYPE", "SCORE"]
).sort_values(["CAMIS", "INSPECTION DATE"])

# 与 6-2 保持完全一致的配对口径
MAX_GAP_DAYS = 365
MAX_SCORE = 60

initial = (df_event[df_event["TYPE"].str.contains("INITIAL")]
           [["CAMIS", "INSPECTION DATE", "SCORE"]]
           .rename(columns={"INSPECTION DATE": "INIT_DATE", "SCORE": "INIT_SCORE"}))
reinsp = (df_event[df_event["TYPE"].str.contains("RE-INSPECTION|REOPENING")]
          [["CAMIS", "INSPECTION DATE", "SCORE"]]
          .rename(columns={"INSPECTION DATE": "RE_DATE", "SCORE": "RE_SCORE"}))

# 每次复查回溯同一家店最近的一次初检；同一初检只配一次，避免重复计入
joined = pd.merge_asof(
    reinsp.sort_values("RE_DATE"), initial.sort_values("INIT_DATE"),
    left_on="RE_DATE", right_on="INIT_DATE", by="CAMIS",
    direction="backward", allow_exact_matches=False
).dropna(subset=["INIT_SCORE"])
joined["DAYS_GAP"] = (joined["RE_DATE"] - joined["INIT_DATE"]).dt.days
joined = joined[(joined["DAYS_GAP"] > 0) & (joined["DAYS_GAP"] <= MAX_GAP_DAYS)]
joined = joined.drop_duplicates(subset=["CAMIS", "INIT_DATE"])

df_pairs = joined[joined["INIT_SCORE"].between(0, MAX_SCORE)
                  & joined["RE_SCORE"].between(0, MAX_SCORE)].reset_index(drop=True)
df_pairs["IMPROVEMENT"] = df_pairs["INIT_SCORE"] - df_pairs["RE_SCORE"]

# ===== 3. 皮尔逊相关系数检验 =====
corr, p_value = stats.pearsonr(df_pairs["DAYS_GAP"], df_pairs["IMPROVEMENT"])
sig_symbol = "***" if p_value < 0.001 else ("**" if p_value < 0.01 else ("*" if p_value < 0.05 else "ns"))
relation = ("显著负相关：间隔越长改善越小" if corr < 0 and p_value < 0.05
            else ("显著正相关" if corr > 0 and p_value < 0.05 else "无显著线性关系"))

# 线性回归
slope, intercept, r_value, p_value_reg, std_err = stats.linregress(df_pairs["DAYS_GAP"], df_pairs["IMPROVEMENT"])
line_x = np.array([0, df_pairs["DAYS_GAP"].max()])
line_y = slope * line_x + intercept

BG = "#FFFBEB"

# ===== 4. 构建全量散点回归图 =====
fig = go.Figure()

# 按改善方向分成两组，图例才能解释红绿两色
mask_up = df_pairs["IMPROVEMENT"] >= 0
for up, color, label in [(True, "#10B981", "扣分减少"), (False, "#EF4444", "扣分增加")]:
    part = df_pairs[mask_up if up else ~mask_up]
    fig.add_trace(go.Scatter(
        x=part["DAYS_GAP"], y=part["IMPROVEMENT"],
        mode="markers",
        marker=dict(color=color, size=6, opacity=0.4, line=dict(width=0)),
        name=label,
        hovertemplate="间隔天数: %{x} 天<br>改善幅度: %{y} 分<extra></extra>"
    ))

# 趋势回归线
fig.add_trace(go.Scatter(
    x=line_x, y=line_y,
    mode="lines",
    line=dict(color="#1F2937", width=3, dash="dash"),
    name="回归趋势线",
    hoverinfo="skip"
))

# ===== 6. 布局设置 =====
fig.update_layout(
    title=dict(
        text="整改周期与得分改善关联",
        font=dict(family="Playfair Display, serif", size=24, color="#1F2937"),
        x=0.5, xanchor="center", y=0.95
    ),
    paper_bgcolor=BG,
    plot_bgcolor="rgba(0,0,0,0)",
    xaxis=dict(
        title="初评至复查的时间间隔 (天数)",
        showgrid=True, gridcolor="rgba(229, 231, 235, 0.5)",
        zeroline=False
    ),
    yaxis=dict(
        title="得分改善幅度 (正数=扣分减少)",
        showgrid=True, gridcolor="rgba(229, 231, 235, 0.5)",
        zeroline=True, zerolinecolor="#9CA3AF", zerolinewidth=2,
        range=[-40, 60]
    ),
    margin=dict(l=60, r=40, t=100, b=60),
    height=650,
    showlegend=True,
    legend=dict(
        orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
        font=dict(size=12, family="Inter", color="#4B5563"),
        bgcolor="rgba(255,255,255,0.85)", bordercolor="#E5E7EB", borderwidth=1
    ),
    hoverlabel=dict(bgcolor="white", bordercolor="#E5E7EB", font=dict(family="Inter", size=14, color="#1F2937"))
)

# ===== 7. 生成 HTML =====
html_content = pio.to_html(fig, include_plotlyjs="../assets/plotly.min.js", full_html=False, config={"displayModeBar": False, "responsive": True})

final_html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>6-3 时间间隔与得分改善</title>
    <style>
        body {{ background-color: {BG}; margin: 0; padding: 40px; display: flex; justify-content: center; font-family: 'Inter', -apple-system, sans-serif; }}
        .dashboard-card {{ background: #FFFFFF; width: 100%; max-width: 1000px; border-radius: 24px; padding: 20px; box-shadow: 0 12px 40px rgba(0, 0, 0, 0.04); border: 1px solid rgba(255, 255, 255, 0.8); }}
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

print(f"✅ 6-3 图例优化版生成成功，当前样本: {len(df_pairs)} 对")