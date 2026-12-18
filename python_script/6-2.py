# 6-2.py
import os
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.io as pio
from scipy import stats
from scipy.stats import gaussian_kde

# ===== 1. 路径配置 =====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(SCRIPT_DIR, "..", "data_source", "restaurant.xlsx")
OUT_FILE = os.path.join(SCRIPT_DIR, "..", "page", "6-2.html")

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

# 90 天内只剩 78 对，样本不足以做相关分析；放宽到 365 天仍保持「初检→复查」语义
MAX_GAP_DAYS = 365
MAX_SCORE = 60  # 与全项目其余图一致，只展示 0–60 分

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

# 计算 T 检验
t_stat, p_value = stats.ttest_rel(df_pairs["INIT_SCORE"], df_pairs["RE_SCORE"])
mean_improvement = df_pairs["IMPROVEMENT"].mean()
improved_pct = (df_pairs["IMPROVEMENT"] > 0).mean() * 100
half_ci = (stats.t.ppf(0.975, len(df_pairs) - 1)
           * df_pairs["IMPROVEMENT"].std() / np.sqrt(len(df_pairs)))
ci_low, ci_high = mean_improvement - half_ci, mean_improvement + half_ci
init_med = df_pairs["INIT_SCORE"].median()
re_med = df_pairs["RE_SCORE"].median()
kde_n = int(((df_pairs["INIT_SCORE"] <= 40) & (df_pairs["RE_SCORE"] <= 40)).sum())

# ===== 3. 计算 3D 密度 =====
df_plot = df_pairs[(df_pairs["INIT_SCORE"] <= 40) & (df_pairs["RE_SCORE"] <= 40)]
values = np.vstack([df_plot["INIT_SCORE"], df_plot["RE_SCORE"]])
kde = gaussian_kde(values, bw_method=0.35)

x_grid = np.linspace(0, 40, 60)
y_grid = np.linspace(0, 40, 60)
X, Y = np.meshgrid(x_grid, y_grid)
Z = kde(np.vstack([X.ravel(), Y.ravel()])).reshape(X.shape)
Z = Z / Z.max()

BG = "#FFFBEB"

# ===== 4. 构建 3D 地形图 =====
fig = go.Figure()

fig.add_trace(go.Surface(
    x=x_grid, y=y_grid, z=Z,
    colorscale=[
        [0.0, "rgba(16, 185, 129, 0.05)"],  
        [0.2, "rgba(16, 185, 129, 0.5)"],  
        [0.4, "rgba(134, 239, 172, 0.8)"], 
        [0.6, "rgba(253, 230, 138, 0.9)"], 
        [0.8, "rgba(253, 164, 175, 1.0)"], 
        [1.0, "rgba(239, 68, 68, 1.0)"]     
    ],
    lighting=dict(ambient=0.6, diffuse=0.9, specular=1.0, roughness=0.4),
    contours=dict(
        z=dict(show=True, usecolormap=True, highlightcolor="#1F2937", project=dict(z=True))
    ),
    showscale=False,
    showlegend=False,
    hovertemplate="初评: %{x:.1f}<br>复查: %{y:.1f}<br>密集度: %{z:.2f}<extra></extra>"
))

# 45度参考线
fig.add_trace(go.Scatter3d(
    x=[0, 40], y=[0, 40], z=[0, 0],
    mode="lines",
    line=dict(color="#1F2937", width=5, dash="dash"),
    name="无变化参考线",
    showlegend=False
))

# ===== 5. 布局与视角重塑 =====
fig.update_layout(
    title=dict(
        text="初检与复查整改效果对比",
        font=dict(family="Playfair Display, serif", size=24, color="#1F2937"),
        x=0.5, xanchor="center", y=0.90  # 【修改点1】：标题下移（y值从 0.96 降到 0.90）
    ),
    scene=dict(
        xaxis=dict(title=dict(text="初评得分", font=dict(size=14)), tickfont=dict(size=10)),
        yaxis=dict(title=dict(text="复查得分", font=dict(size=14)), tickfont=dict(size=10)),
        zaxis=dict(title=dict(text="密集度", font=dict(size=14)), showticklabels=False),
        camera=dict(eye=dict(x=1.8, y=1.8, z=1.2)),
        bgcolor="rgba(0,0,0,0)"
    ),
    paper_bgcolor=BG,
    margin=dict(l=0, r=0, t=70, b=10), # 留出顶部的空间给下移的标题
    height=620 
)

# ===== 6. 生成 HTML =====
html_content = pio.to_html(fig, include_plotlyjs="../assets/plotly.min.js", full_html=False, config={"displayModeBar": False, "responsive": True})

final_html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>6-2 三维密度地貌图</title>
    <style>
        body {{ background-color: {BG}; margin: 0; padding: 20px; display: flex; justify-content: center; font-family: 'Inter', -apple-system, sans-serif; }}
        .dashboard-card {{ background: #FFFFFF; width: 100%; max-width: 1000px; border-radius: 24px; padding: 10px 10px 40px 10px; box-shadow: 0 12px 40px rgba(0, 0, 0, 0.04); border: 1px solid rgba(255, 255, 255, 0.8); }}
        
        .explanation {{
            /* 【修改点2】：底部解读往下挪（margin-top 增加） */
            margin: 40px 40px 0 40px; 
            padding: 20px 24px;
            background: #F8FAFC;
            border-radius: 12px;
            border-left: 5px solid #EF4444;
            font-size: 14px;
            color: #4B5563;
            line-height: 1.8;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
        }}
        .explanation b {{ color: #1F2937; font-weight: 600; }}
        .highlight {{ color: #10B981; font-weight: 700; }}

        /* 合并图例：密集度 + 无变化参考线 */
        .legend-panel {{
            width: fit-content;
            margin: 6px auto 0 auto;
            display: flex;
            align-items: center;
            gap: 20px;
            padding: 10px 20px;
            background: #F8FAFC;
            border: 1px solid #E5E7EB;
            border-radius: 12px;
            font-size: 12px;
            color: #4B5563;
        }}
        .legend-panel .group {{ display: flex; align-items: center; gap: 8px; white-space: nowrap; }}
        .legend-panel .scale {{
            width: 130px; height: 8px; border-radius: 4px;
            background: linear-gradient(90deg, #A7F3D0, #86EFAC, #FDE68A, #FDA4AF, #EF4444);
        }}
        .legend-panel .dash {{ width: 26px; border-top: 2px dashed #1F2937; }}
        .legend-panel .divider {{ width: 1px; height: 18px; background: #E5E7EB; }}
        .legend-panel .muted {{ color: #9CA3AF; }}
    </style>
</head>
<body>
    <div class="dashboard-card">
        {html_content}
        <div class="legend-panel">
            <div class="group">
                <span>密集度</span>
                <span class="muted">低</span>
                <span class="scale"></span>
                <span class="muted">高</span>
            </div>
            <span class="divider"></span>
            <div class="group">
                <span class="dash"></span>
                <span>无变化参考线</span>
            </div>
        </div>
    </div>
</body>
</html>
"""

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write(final_html)

print(f"✅ 6-2 版面微调版生成成功: {OUT_FILE}")