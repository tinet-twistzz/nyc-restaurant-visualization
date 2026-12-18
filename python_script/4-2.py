# 4-2.py
import os
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from scipy.stats import chi2_contingency

# ===== 1. 路径配置 =====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(SCRIPT_DIR, "..", "data_source", "restaurant.xlsx")
OUT_FILE = os.path.join(SCRIPT_DIR, "..", "page", "4-2.html")

# ===== 2. 真实 Top15 致命违规数据 =====
data = [
    {"CODE": "04F", "rate": 70.7, "total": 58, "closed": 41, "zh": "区域受污水/废弃物污染", "en": "Food, food preparation area, food storage area, or other area used by employees or patrons, contaminated by sewage or liquid waste."},
    {"CODE": "05A", "rate": 46.6, "total": 73, "closed": 34, "zh": "排污系统不当或未提供", "en": "Sewage disposal system is not provided, improper, inadequate or unapproved."},
    {"CODE": "05F", "rate": 46.4, "total": 168, "closed": 78, "zh": "保温/冷藏设备不足", "en": "Insufficient or no hot holding, cold storage or cold holding equipment provided to maintain Time/Temperature Control for Safety Foods (TCS) at required temperatures."},
    {"CODE": "05C", "rate": 30.4, "total": 56, "closed": 17, "zh": "接触面材质不当或缺洗菜池", "en": "Design, construction, materials used or maintenance of food contact surface improper."},
    {"CODE": "05H", "rate": 25.9, "total": 174, "closed": 45, "zh": "缺容器重复使用(SOP)", "en": "Written Standard Operating Procedure (SOP) approved by the Department for refillable, reusable containers not available at the time of inspection."},
    {"CODE": "04M", "rate": 18.6, "total": 1987, "closed": 370, "zh": "发现活体蟑螂", "en": "Live roaches present in facility's food and/or non-food areas."},
    {"CODE": "04K", "rate": 16.5, "total": 1000, "closed": 165, "zh": "发现活体老鼠", "en": "Evidence of rats or live rats present in facility's food and/or non-food areas."},
    {"CODE": "04H", "rate": 15.4, "total": 2125, "closed": 327, "zh": "食品污染/交叉污染", "en": "Raw, cooked or prepared food is adulterated, contaminated, cross-contaminated, or not discarded in accordance with HACCP plan."},
    {"CODE": "05D", "rate": 14.1, "total": 1185, "closed": 167, "zh": "缺洗手设施/无冷热水", "en": "No hand washing facility in or adjacent to toilet room or within 25 feet of a food preparation area."},
    {"CODE": "03A", "rate": 11.4, "total": 202, "closed": 23, "zh": "食品来源未知/自制", "en": "Food, prohibited, from unapproved or unknown source, home canned or home prepared."},
    {"CODE": "04L", "rate": 10.3, "total": 6827, "closed": 706, "zh": "发现老鼠痕迹", "en": "Evidence of mice or live mice present in facility's food and/or non-food areas."},
    {"CODE": "04A", "rate": 9.1, "total": 2552, "closed": 232, "zh": "经理无食品保护证书", "en": "Food Protection Certificate (FPC) not held by manager or supervisor of food operations."},
    {"CODE": "08A", "rate": 8.9, "total": 10768, "closed": 956, "zh": "设施未防虫防鼠", "en": "Facility not vermin proof. Harborage or conditions conducive to attracting vermin to the premises and/or allowing vermin to exist."},
    {"CODE": "04N", "rate": 8.8, "total": 4178, "closed": 367, "zh": "发现污蝇/苍蝇", "en": "Filth flies or food/refuse/sewage-associated (FRSA) flies present in facility’s food and/or non-food areas."},
    {"CODE": "02G", "rate": 7.0, "total": 5389, "closed": 376, "zh": "冷藏食品温度不达标", "en": "Cold TCS food item held above 41 °F."}
]

df_stats = pd.DataFrame(data)

stats_for_chi = []
for _, row in df_stats.iterrows():
    stats_for_chi.append([row["total"] - row["closed"], row["closed"]])
chi2, p_value, dof, expected = chi2_contingency(stats_for_chi)

sig_symbol = "***" if p_value < 0.001 else ("**" if p_value < 0.01 else ("*" if p_value < 0.05 else "ns"))

df_plot = df_stats.iloc[::-1].copy()
df_plot["Y_LABEL"] = df_plot["CODE"] + " - " + df_plot["zh"]

BG = "#FFFBEB"

# ===== 3. 构建图表 =====
fig = go.Figure()

fig.add_trace(go.Bar(
    y=df_plot["Y_LABEL"],
    x=100 - df_plot["rate"],
    name="未关停记录",
    orientation="h",
    marker=dict(color="rgba(203, 213, 225, 0.6)", line=dict(color="white", width=1)),
    hovertemplate="未关停记录（含A/B/C与待评级等）: %{x:.1f}%<extra></extra>"
))

fig.add_trace(go.Bar(
    y=df_plot["Y_LABEL"],
    x=df_plot["rate"],
    name="Closed",
    orientation="h",
    marker=dict(color="#475569", line=dict(color="white", width=1)),
    text=[f"<b>{x:.1f}%</b>" for x in df_plot["rate"]],
    textposition="inside",
    insidetextanchor="middle",
    textfont=dict(color="white", size=12),
    hovertemplate="Closed 记录占比: %{x:.1f}%<br>(违规记录 %{customdata[0]:,} 条)<extra></extra>",
    customdata=df_plot[["total"]]
))

# ===== 4. 布局 =====
fig.update_layout(
    title=dict(
        text=f"违规行为与关停关联<br><span style='font-size:14px;color:#6B7280'>卡方检验: {sig_symbol} (P={p_value:.3f})</span>",
        font=dict(family="Playfair Display, serif", size=24, color="#1F2937"),
        x=0.5, xanchor="center", y=0.95
    ),
    barmode="stack",
    paper_bgcolor=BG,
    plot_bgcolor="rgba(0,0,0,0)",
    xaxis=dict(
        title="占比 (%)",
        showgrid=True,
        gridcolor="#E5E7EB",
        range=[0, 100],
        zeroline=False
    ),
    yaxis=dict(
        showgrid=False,
        tickfont=dict(size=13, color="#4B5563")
    ),
    showlegend=False, # 👈 彻底关闭原生图例
    margin=dict(l=250, r=40, t=110, b=60),
    height=750,
    hoverlabel=dict(bgcolor="white", bordercolor="#E5E7EB", font=dict(family="Inter", size=14, color="#1F2937"))
)

html_content = pio.to_html(fig, include_plotlyjs="../assets/plotly.min.js", full_html=False, config={"displayModeBar": False, "responsive": True})

# ===== 5. 用原生 HTML 完美居中图例 =====
final_html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>4-2 违规行为与关停关联</title>
    <style>
        body {{ background-color: {BG}; margin: 0; padding: 40px; display: flex; justify-content: center; font-family: 'Inter', -apple-system, sans-serif; }}
        .dashboard-card {{ background: #FFFFFF; width: 100%; max-width: 1100px; border-radius: 24px; padding: 20px; box-shadow: 0 12px 40px rgba(0, 0, 0, 0.04); border: 1px solid rgba(255, 255, 255, 0.8); position: relative; }}
        
        /* 自定义完美居中的图例 */
        .custom-legend {{
            position: absolute;
            top: 95px; /* 调整这个值刚好卡在副标题下方 */
            left: 50%;
            transform: translateX(-50%);
            display: flex;
            gap: 20px;
            font-size: 14px;
            color: #374151;
            font-family: 'Inter', sans-serif;
            z-index: 100;
        }}
        .legend-item {{ display: flex; align-items: center; gap: 6px; }}
        .legend-color {{ width: 14px; height: 14px; border-radius: 2px; }}
    </style>
</head>
<body>
    <div class="dashboard-card">
        {html_content}
        <!-- 绝对居中的 HTML 图例 -->
        <div class="custom-legend">
            <div class="legend-item">
                <div class="legend-color" style="background: #475569;"></div>Closed
            </div>
            <div class="legend-item">
                <div class="legend-color" style="background: rgba(203, 213, 225, 0.8);"></div>未关停记录
            </div>
        </div>
    </div>
</body>
</html>
"""

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write(final_html)

print(f"✅ 4-2 HTML 图例绝对居中版生成成功: {OUT_FILE}")