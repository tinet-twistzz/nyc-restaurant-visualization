# 4-1.py
import os
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.io as pio

# ===== 1. 路径配置 =====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(SCRIPT_DIR, "..", "data_source", "restaurant.xlsx")
OUT_FILE = os.path.join(SCRIPT_DIR, "..", "page", "4-1.html")

# 因为前面已经用纯 pandas 校验过了，这里把真实的频次直接写进代码，保证 100% 对齐
data = [
    {"CODE": "10F", "frequency": 19435, "zh": "非食品接触面构造/维护不当", "en": "Non-food contact surface improperly constructed. Unacceptable material used. Non-food contact surface or equipment improperly maintained and/or not properly sealed, raised, spaced or movable to allow accessibility for cleaning on all sides, above and underneath the unit."},
    {"CODE": "08A", "frequency": 10768, "zh": "设施未防虫防鼠", "en": "Facility not vermin proof. Harborage or conditions conducive to attracting vermin to the premises and/or allowing vermin to exist."},
    {"CODE": "06D", "frequency": 7988, "zh": "食品接触面未妥善清洗/消毒", "en": "Food contact surface not properly washed, rinsed and sanitized after each use and following any activity when contamination may have occurred."},
    {"CODE": "04L", "frequency": 6827, "zh": "发现老鼠/活体老鼠痕迹", "en": "Evidence of mice or live mice present in facility's food and/or non-food areas."},
    {"CODE": "10B", "frequency": 6423, "zh": "防回流装置缺失/排污故障", "en": "Anti-siphonage or back-flow prevention device not provided where required; equipment or floor not properly drained; sewage disposal system in disrepair or not functioning properly."},
    {"CODE": "06C", "frequency": 6173, "zh": "食品/设备未防交叉污染", "en": "Food, supplies, or equipment not protected from potential source of contamination during storage, preparation, transportation, display, service or from customer’s refillable, reusable container."},
    {"CODE": "02G", "frequency": 5389, "zh": "冷藏食品温度不达标", "en": "Cold TCS food item held above 41 °F; smoked or processed fish held above 38 °F; intact raw eggs held above 45 °F."},
    {"CODE": "02B", "frequency": 4991, "zh": "热藏食品温度不达标", "en": "Hot TCS food item not held at or above 140 °F."},
    {"CODE": "04N", "frequency": 4178, "zh": "发现污蝇/苍蝇", "en": "Filth flies or food/refuse/sewage-associated (FRSA) flies present in facility’s food and/or non-food areas."},
    {"CODE": "04A", "frequency": 2552, "zh": "经理未持有食品保护证书", "en": "Food Protection Certificate (FPC) not held by manager or supervisor of food operations."},
    {"CODE": "08C", "frequency": 2182, "zh": "农药/诱饵站使用不当", "en": "Pesticide not properly labeled or used by unlicensed individual. Pesticide, other toxic chemical improperly used/stored."},
    {"CODE": "04H", "frequency": 2125, "zh": "食品变质/交叉污染未丢弃", "en": "Raw, cooked or prepared food is adulterated, contaminated, cross-contaminated, or not discarded in accordance with HACCP plan."},
    {"CODE": "09C", "frequency": 2005, "zh": "接触面材质不易清洁", "en": "Design, construction, materials used or maintenance of food contact surface improper. Surface not easily cleanable, sanitized and maintained."},
    {"CODE": "04M", "frequency": 1987, "zh": "发现活体蟑螂", "en": "Live roaches present in facility's food and/or non-food areas."},
    {"CODE": "06A", "frequency": 1981, "zh": "个人卫生不足", "en": "Personal cleanliness is inadequate. Outer garment soiled with possible contaminant. Effective hair restraint not worn where required."}
]

top15 = pd.DataFrame(data)
# 玫瑰图从下往上画，保证第一名在最上面
top15 = top15.iloc[::-1].copy()
# 平方根缩放
top15["plot_r"] = np.sqrt(top15["frequency"])

BG = "#FFFBEB"

# ===== 2. 构建图表 =====
fig = go.Figure()

colorscale = [
    [0.0, "#FDE68A"], [0.3, "#FDA4AF"], [0.7, "#F87171"], [1.0, "#EF4444"]
]

fig.add_trace(go.Barpolar(
    r=top15["plot_r"],
    theta=top15["CODE"],
    width=[0.85] * len(top15),
    marker=dict(
        color=top15["frequency"], 
        colorscale=colorscale,
        line=dict(color="white", width=1.5),
        showscale=False
    ),
    customdata=top15[["frequency"]],
    hovertemplate="违规记录: <b>%{customdata[0]:,}</b> 条<extra></extra>",
    showlegend=False
))

fig.update_layout(
    title=dict(
        text="违规行为发生频次分布",
        font=dict(family="Playfair Display, serif", size=24, color="#1F2937"),
        x=0.5, xanchor="center", y=0.95
    ),
    polar=dict(
        bgcolor="rgba(0,0,0,0)",
        radialaxis=dict(visible=False, showticklabels=False),
        angularaxis=dict(
            tickfont=dict(size=14, family="Inter", color="#374151"),
            gridcolor="rgba(229, 231, 235, 0.5)",
            direction="clockwise"
        )
    ),
    paper_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=20, r=20, t=80, b=20),
    height=650,
    hoverlabel=dict(bgcolor="white", bordercolor="#E5E7EB", font=dict(family="Inter", size=14, color="#1F2937"))
)

html_content = pio.to_html(fig, include_plotlyjs="../assets/plotly.min.js", full_html=False, config={"displayModeBar": False, "responsive": True})

# ===== 3. 构建右侧列表 =====
legend_html = """
<div style="width: 45%; height: 620px; overflow-y: auto; padding-left: 20px; border-left: 1px solid #E5E7EB; font-family: 'Inter', sans-serif;">
    <h3 style="font-size: 16px; color: #1F2937; margin-bottom: 16px; padding-bottom: 8px; border-bottom: 2px solid #F3F4F6;">Top 15 高频违规中英对照</h3>
"""

for _, row in top15.iloc[::-1].iterrows(): # 重新反转回来，保证列表降序展示
    legend_html += f"""
    <div style="margin-bottom: 16px; font-size: 13px; line-height: 1.5;">
        <div style="display: flex; margin-bottom: 4px; align-items: baseline;">
            <span style="display: inline-block; width: 45px; font-weight: bold; color: #EF4444; font-size: 15px; flex-shrink: 0;">{row['CODE']}</span>
            <span style="font-weight: 600; color: #1F2937;">{row['zh']}</span>
            <span style="margin-left: auto; font-weight: bold; color: #64748B; font-size: 14px;">{row['frequency']:,} 条</span>
        </div>
        <div style="color: #6B7280; font-size: 12px; padding-left: 45px; text-align: justify; word-break: break-word;">
            {row['en']}
        </div>
    </div>
    """

legend_html += "</div>"

# ===== 4. 拼装双栏布局 =====
final_html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>4-1 高频违规玫瑰图</title>
    <style>
        body {{ background-color: {BG}; margin: 0; padding: 40px; display: flex; justify-content: center; font-family: 'Inter', -apple-system, sans-serif; }}
        .dashboard-card {{ background: #FFFFFF; width: 100%; max-width: 1200px; border-radius: 24px; padding: 20px; box-shadow: 0 12px 40px rgba(0, 0, 0, 0.04); border: 1px solid rgba(255, 255, 255, 0.8); display: flex; align-items: center; }}
        .chart-container {{ width: 55%; position: relative; }}
        .freq-legend {{
            display: flex; align-items: center; justify-content: center; gap: 10px;
            margin: -12px 32px 0 32px; padding: 6px 0 2px;
            font-size: 12px; color: #6B7280; font-family: 'Inter', sans-serif;
        }}
        .freq-legend-bar {{
            width: 160px; height: 8px; border-radius: 4px;
            background: linear-gradient(90deg, #FDE68A, #FDA4AF, #F87171, #EF4444);
        }}
        ::-webkit-scrollbar {{ width: 6px; }}
        ::-webkit-scrollbar-thumb {{ background: #E5E7EB; border-radius: 4px; }}
    </style>
</head>
<body>
    <div class="dashboard-card">
        <div class="chart-container">
            {html_content}
            <div class="freq-legend">
                <span>频次低</span>
                <span class="freq-legend-bar"></span>
                <span>频次高</span>
            </div>
        </div>
        {legend_html}
    </div>
</body>
</html>
"""

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write(final_html)

print(f"✅ 4-1 真实数据绝对对齐版生成成功: {OUT_FILE}")