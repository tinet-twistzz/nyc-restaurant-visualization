# 1-3.py
import os
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio

# ===== 1. 路径配置 =====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(SCRIPT_DIR, "..", "data_source", "restaurant.xlsx")
OUT_FILE = os.path.join(SCRIPT_DIR, "..", "page", "1-3.html")

df = pd.read_excel(FILE, sheet_name=0)

# ===== 2. 数据提取与逻辑分类 =====
df_valid = df[["INSPECTION TYPE", "SCORE"]].copy()
df_valid["SCORE"] = pd.to_numeric(df_valid["SCORE"], errors="coerce")
df_valid = df_valid.dropna(subset=["INSPECTION TYPE", "SCORE"])

def categorize_type(t):
    t = str(t)
    if "Reopening" in t: return "重开检查"
    if "Cycle Inspection" in t: return "常规检查"
    if "Pre-permit" in t: return "发证前检查"
    if "Inter-Agency" in t or "Smoke-Free" in t or "Trans Fat" in t: return "专项/联合检查"
    return "行政杂项"

df_valid["检查大类"] = df_valid["INSPECTION TYPE"].apply(categorize_type)

# 统计数量并排序
type_counts = df_valid["检查大类"].value_counts()
valid_types = type_counts.index.tolist()

BG = "#FFFBEB"
colors = {
    "常规检查": "rgba(253, 164, 175, 0.6)",   # 灰粉
    "发证前检查": "rgba(147, 197, 253, 0.6)", # 灰蓝
    "重开检查": "rgba(253, 230, 138, 0.6)",   # 灰黄
    "专项/联合检查": "rgba(134, 239, 172, 0.6)", # 灰绿
    "行政杂项": "rgba(203, 213, 225, 0.6)"    # 灰灰
}

# ===== 3. 构建蜂群图 =====
fig = go.Figure()

# --- 背景色带和虚线 ---
fig.add_shape(type="rect", x0=-0.5, x1=len(valid_types)-0.5, y0=0, y1=13, fillcolor="rgba(134, 239, 172, 0.1)", line_width=0, layer="below")
fig.add_shape(type="rect", x0=-0.5, x1=len(valid_types)-0.5, y0=13, y1=27, fillcolor="rgba(253, 230, 138, 0.1)", line_width=0, layer="below")
fig.add_shape(type="rect", x0=-0.5, x1=len(valid_types)-0.5, y0=27, y1=60, fillcolor="rgba(253, 164, 175, 0.1)", line_width=0, layer="below")

# A/B/C 虚线
fig.add_hline(y=13, line_dash="dash", line_color="#86EFAC", line_width=2)
fig.add_hline(y=27, line_dash="dash", line_color="#FDE68A", line_width=2)

# 右侧只标 A、B、C（去掉分界线文字）
fig.add_annotation(x=len(valid_types)-0.5, y=6.5, text="A级", showarrow=False, font=dict(size=14, color="#10B981", weight="bold"), xanchor="right")
fig.add_annotation(x=len(valid_types)-0.5, y=20, text="B级", showarrow=False, font=dict(size=14, color="#D97706", weight="bold"), xanchor="right")
fig.add_annotation(x=len(valid_types)-0.5, y=38, text="C级", showarrow=False, font=dict(size=14, color="#EF4444", weight="bold"), xanchor="right")

for i, t in enumerate(valid_types):
    group_data = df_valid[df_valid["检查大类"] == t]["SCORE"]
    count = len(group_data)
    
    # 性能优化
    sample_data = group_data.sample(n=3000, random_state=42) if count > 3000 else group_data

    fig.add_trace(go.Violin(
        y=sample_data,
        name=t,
        points="all",           
        pointpos=0,             
        jitter=0.6,             
        marker=dict(color=colors.get(t, "#CBD5E1"), size=5, line=dict(width=0)),
        fillcolor="rgba(0,0,0,0)", 
        line_color="rgba(0,0,0,0)", 
        hovertemplate=f"<b>{t}</b><br>得分：%{{y}}<extra></extra>",
        hoveron="points",
        width=0.8
    ))

# ===== 4. 布局设置 =====
fig.update_layout(
    title=dict(
        text="不同检查类型的得分差异",
        font=dict(family="Playfair Display, serif", size=24, color="#1F2937"),
        x=0.5, xanchor="center", y=0.95
    ),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    yaxis=dict(
        title="卫生得分 (扣分；上限60，另有3.9%更高分记录未显示)",
        showgrid=True,
        gridcolor="#E5E7EB",
        zeroline=False,
        range=[-2, 60] 
    ),
    xaxis=dict(
        tickfont=dict(size=14, color="#4B5563"),
        range=[-0.5, len(valid_types)-0.5],
        # 隐藏底部的 N 标签，因为改用外部 HTML 渲染
        showticklabels=False 
    ),
    margin=dict(l=60, r=40, t=80, b=60),
    height=550, # 缩小图表本身的高度
    showlegend=False,
    hoverlabel=dict(bgcolor="white", bordercolor="#E5E7EB", font=dict(family="Inter", size=14, color="#1F2937"))
)

# ===== 5. 生成 HTML =====
html_content = pio.to_html(
    fig, 
    include_plotlyjs="../assets/plotly.min.js", 
    full_html=False, 
    config={"displayModeBar": False, "responsive": True}
)

# 用原生的 HTML 和 CSS 拼装底部的类别和样本量卡片，绝对不丢失
bottom_html = '<div class="bottom-labels">'
for t in valid_types:
    count = len(df_valid[df_valid["检查大类"] == t])
    drawn = min(count, 3000)
    rate = drawn / count * 100
    bottom_html += f"""
    <div class="label-item">
        <div class="label-name">{t}</div>
        <div class="label-count">N={count:,} · 抽样 {rate:.0f}%</div>
    </div>
    """
bottom_html += '</div>'

final_html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>1-3 检查类型与得分分布</title>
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
            max-width: 1100px;
            border-radius: 24px;
            padding: 20px 20px 0 20px; /* 底部不留白，给标签 */
            box-shadow: 0 12px 40px rgba(0, 0, 0, 0.04), 0 1px 5px rgba(0, 0, 0, 0.02);
            border: 1px solid rgba(255, 255, 255, 0.8);
            overflow: hidden;
        }}
        
        /* HTML 底部标签样式 */
        .bottom-labels {{
            display: flex;
            justify-content: space-around;
            padding: 10px 60px 30px 60px; /* 左右对齐图表内部 */
            margin-top: -20px; 
        }}
        .label-item {{
            text-align: center;
            flex: 1;
        }}
        .label-name {{
            font-size: 14px;
            color: #4B5563;
            margin-bottom: 6px;
        }}
        .label-count {{
            font-size: 13px;
            font-weight: 600;
            color: #6B7280;
        }}
    </style>
</head>
<body>
    <div class="dashboard-card">
        {html_content}
        {bottom_html}
    </div>
</body>
</html>
"""

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write(final_html)

print(f"✅ 1-3 HTML标签修复版已生成: {OUT_FILE}")