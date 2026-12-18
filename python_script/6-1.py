# 6-1.py
import os
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.io as pio

# ===== 1. 路径配置 =====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(SCRIPT_DIR, "..", "data_source", "restaurant.xlsx")
OUT_FILE = os.path.join(SCRIPT_DIR, "..", "page", "6-1.html")

df = pd.read_excel(FILE, sheet_name=0)

# ===== 2. 数据清洗 =====
df_valid = df[["CAMIS", "INSPECTION DATE", "GRADE"]].copy()
df_valid["INSPECTION DATE"] = pd.to_datetime(df_valid["INSPECTION DATE"], errors="coerce")
df_valid["GRADE"] = df_valid["GRADE"].astype(str).str.strip().str.upper()
df_valid = df_valid.dropna(subset=["CAMIS", "INSPECTION DATE", "GRADE"])

df_valid = df_valid.sort_values(by=["CAMIS", "INSPECTION DATE"]).drop_duplicates(subset=["CAMIS", "INSPECTION DATE"], keep="last")

def simplify_grade(g):
    if g in ["A", "B", "C"]: return g
    if g == "CLOSED": return "Closed"
    return "待评级"

df_valid["GRADE_SIMPLE"] = df_valid["GRADE"].apply(simplify_grade)

df_valid = df_valid.sort_values(by=["CAMIS", "INSPECTION DATE"])
first_insp = df_valid.groupby("CAMIS").first().reset_index()[["CAMIS", "INSPECTION DATE", "GRADE_SIMPLE"]]
last_insp = df_valid.groupby("CAMIS").last().reset_index()[["CAMIS", "INSPECTION DATE", "GRADE_SIMPLE"]]

df_flow_all = pd.merge(first_insp, last_insp, on="CAMIS", suffixes=("_init", "_final"))
df_flow_all = df_flow_all[df_flow_all["INSPECTION DATE_init"] != df_flow_all["INSPECTION DATE_final"]]
df_flow_changed = df_flow_all[df_flow_all["GRADE_SIMPLE_init"] != df_flow_all["GRADE_SIMPLE_final"]]

cat_order = ["A", "B", "C", "Closed", "待评级"]

crosstab_changed = pd.crosstab(df_flow_changed["GRADE_SIMPLE_init"], df_flow_changed["GRADE_SIMPLE_final"]).reindex(index=cat_order, columns=cat_order, fill_value=0)
crosstab_all = pd.crosstab(df_flow_all["GRADE_SIMPLE_init"], df_flow_all["GRADE_SIMPLE_final"]).reindex(index=cat_order, columns=cat_order, fill_value=0)
crosstab_pct = crosstab_all.div(crosstab_all.sum(axis=1), axis=0) * 100
crosstab_pct = crosstab_pct.round(1) 

color_map = {
    "A": "#10B981",   
    "B": "#F59E0B",   
    "C": "#EF4444",   
    "Closed": "#0F172A", 
    "待评级": "#94A3B8"  
}

BG = "#FFFBEB"

# ===== 3. 构建圆点贝塞尔桑基图 =====
fig = go.Figure()
y_positions = [4, 3, 2, 1, 0] 
max_flow = crosstab_changed.values.max()
grade_rank = {"A": 0, "B": 1, "C": 2, "Closed": 3}  # 数值越小越好

for i, init_g in enumerate(cat_order):
    for j, final_g in enumerate(cat_order):
        if init_g != final_g:
            val = crosstab_changed.loc[init_g, final_g]
            if val > 0:
                y0 = y_positions[i]
                y1 = y_positions[j]
                
                # 贝塞尔曲线
                t = np.linspace(0, 1, 100)
                x_curve = 3*t*(1-t)**2*0.4 + 3*t**2*(1-t)*0.6 + t**3
                y_curve = (1-t)**3*y0 + 3*t*(1-t)**2*y0 + 3*t**2*(1-t)*y1 + t**3*y1
                
                # 线宽动态计算
                line_width = np.sqrt(val) / 1.5
                
                c = color_map[final_g]
                rgb = tuple(int(c.lstrip('#')[k:k+2], 16) for k in (0, 2, 4))
                if init_g in grade_rank and final_g in grade_rank:
                    direction = "升为" if grade_rank[final_g] < grade_rank[init_g] else "降为"
                else:
                    direction = "转为"
                
                # 用 Scatter 画带透明度的线
                fig.add_trace(go.Scatter(
                    x=x_curve, y=y_curve,
                    mode="lines",
                    line=dict(color=f"rgba({rgb[0]}, {rgb[1]}, {rgb[2]}, 0.4)", width=line_width), 
                    name=f"flow_{init_g}_{final_g}",
                    hovertemplate=f"<b>{init_g} {direction} {final_g}</b><br>流转数量: {val:,} 家<extra></extra>",
                    showlegend=False
                ))

# 画左右圆点
for i, cat in enumerate(cat_order):
    y_val = y_positions[i]
    total_out = crosstab_all.loc[cat].sum()
    total_in = crosstab_all[cat].sum()
    
    if total_out > 0:
        fig.add_trace(go.Scatter(
            x=[0], y=[y_val], mode="markers",
            marker=dict(size=22, color=color_map[cat], line=dict(color="white", width=2)),
            hovertemplate=f"<b>{cat} (初评)</b><br>总流出: {total_out:,} 家<extra></extra>",
            showlegend=False
        ))
        fig.add_annotation(x=-0.1, y=y_val, text=f"<b>{cat}</b>", showarrow=False, xanchor="right", font=dict(size=15, color="#1F2937"))

    if total_in > 0:
        fig.add_trace(go.Scatter(
            x=[1], y=[y_val], mode="markers",
            marker=dict(size=22, color=color_map[cat], line=dict(color="white", width=2)),
            hovertemplate=f"<b>{cat} (终评)</b><br>总流入: {total_in:,} 家<extra></extra>",
            showlegend=False
        ))
        fig.add_annotation(x=1.1, y=y_val, text=f"<b>{cat}</b>", showarrow=False, xanchor="left", font=dict(size=15, color="#1F2937"))

fig.update_layout(
    title=dict(text="多次受检餐厅评级流转<br><span style='font-size:14px;color:#6B7280'>仅展示等级发生变化的数据，未发生变化的数据已被剔除。</span>", font=dict(family="Playfair Display, serif", size=24, color="#1F2937"), x=0.5, y=0.92),
    paper_bgcolor="rgba(0,0,0,0)", 
    plot_bgcolor="rgba(0,0,0,0)", 
    xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-0.2, 1.2]),
    yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, range=[-0.5, 4.5]),
    margin=dict(l=100, r=100, t=95, b=20), 
    height=450,
    hovermode="closest",
    hoverlabel=dict(bgcolor="white", bordercolor="#E5E7EB", font=dict(family="Inter", size=14, color="#1F2937"))
)

html_content = pio.to_html(fig, include_plotlyjs="../assets/plotly.min.js", full_html=False, config={"displayModeBar": False, "responsive": True})

# ===== 4. 构建表格 =====
def build_table(crosstab_data, title, is_pct=False, is_small=False):
    fs = "12px" if is_small else "14px"
    pad = "8px" if is_small else "10px"

    html = f"""
    <div style="font-size: 15px; font-weight: 700; color: #1F2937; margin-bottom: 12px; text-align: center;">{title}</div>
    <table style="width: 100%; border-collapse: separate; border-spacing: 4px; text-align: center;">
        <thead>
            <tr>
                <th style="padding: {pad}; font-size: 12px; color: #6B7280; font-weight: 600;">初评 \\ 终评</th>
    """
    for g in cat_order:
        html += f'<th style="padding: {pad}; font-size: 13px; color: #1F2937; font-weight: 700;">{g}</th>'
    html += "</tr></thead><tbody>"

    for init_g in cat_order:
        html += f'<tr><td style="font-size: {fs}; color: #374151; font-weight: 700; padding: {pad};">{init_g}</td>'
        for final_g in cat_order:
            val = crosstab_data.loc[init_g, final_g]
            
            onmouse = f'onmouseover="highlightFlow(\'{init_g}\', \'{final_g}\')" onmouseout="resetHighlight()"'
            
            if val == 0:
                td_style = f"background: transparent; color: #E5E7EB; font-size: 14px; padding: {pad}; cursor: default;"
                content = "\\"
            elif init_g == final_g:
                td_style = f"background: #F1F5F9; color: #334155; font-weight: 600; font-size: {fs}; padding: {pad}; border-radius: 6px; cursor: default;"
                content = f"{val:.1f}%" if is_pct else f"{val:,}"
            else:
                c = color_map[final_g]
                td_style = f"background: #FFFFFF; color: {c}; font-weight: 700; font-size: {fs}; padding: {pad}; border-radius: 16px; box-shadow: 0 2px 4px rgba(0,0,0,0.05); cursor: pointer; transition: all 0.2s;"
                content = f"{val:.1f}%" if is_pct else f"{val:,}"
                
            html += f'<td style="{td_style}" {onmouse}>{content}</td>'
        html += "</tr>"
    html += "</tbody></table>"
    return html

table1_html = build_table(crosstab_changed, f"仅等级发生变化的数量矩阵（桑基图同源，N={len(df_flow_changed):,} 家）", is_small=False)
table2_html = build_table(crosstab_all, f"全部样本的数量矩阵（N={len(df_flow_all):,} 家）", is_small=True)
table3_html = build_table(crosstab_pct, f"全部样本的百分比矩阵（N={len(df_flow_all):,} 家）", is_pct=True, is_small=True)

# ===== 5. 拼装最终网页与 JS 联动 =====
final_html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>6-1 评级流转效能</title>
    <style>
        body {{ background-color: {BG}; margin: 0; padding: 40px; display: flex; justify-content: center; font-family: 'Inter', -apple-system, sans-serif; }}
        .dashboard-card {{ background: #FFFFFF; width: 100%; max-width: 1200px; border-radius: 24px; padding: 30px; box-shadow: 0 12px 40px rgba(0, 0, 0, 0.04); border: 1px solid rgba(255, 255, 255, 0.8); }}
        .bottom-tables {{ display: flex; flex-direction: column; gap: 30px; margin-top: 20px; }}
        .table-row {{ display: flex; gap: 20px; }}
        .table-box {{ flex: 1; background: #FAFAFA; padding: 15px; border-radius: 16px; border: 1px solid #F1F5F9; }} 
        .table-box-full {{ width: 100%; }}
    </style>
</head>
<body>
    <div class="dashboard-card">
        {html_content}
        <div class="bottom-tables">
            <div class="table-box-full">
                {table1_html}
            </div>
            <div class="table-row">
                <div class="table-box">{table2_html}</div>
                <div class="table-box">{table3_html}</div>
            </div>
        </div>
    </div>

    <script>
        var plotly_div = document.querySelector('.plotly-graph-div');
        
        function highlightFlow(initG, finalG) {{
            if (initG === finalG) return;

            var targetName = "flow_" + initG + "_" + finalG;
            var updateOpacity = [];

            plotly_div.data.forEach(function(trace) {{
                if (trace.name && trace.name.startsWith("flow_")) {{
                    if (trace.name === targetName) {{
                        updateOpacity.push(1); // 目标线极亮
                    }} else {{
                        updateOpacity.push(0.05); // 其他线变暗
                    }}
                }} else {{
                    updateOpacity.push(trace.opacity !== undefined ? trace.opacity : 1); // 节点保持
                }}
            }});

            // 瞬间更新透明度
            Plotly.update(plotly_div, {{'opacity': updateOpacity}});
        }}

        function resetHighlight() {{
            var updateOpacity = [];
            plotly_div.data.forEach(function(trace) {{
                if (trace.name && trace.name.startsWith("flow_")) {{
                    updateOpacity.push(1); // 恢复默认（原先我们在连线里加过透明度，这里直接恢复1即可）
                }} else {{
                    updateOpacity.push(trace.opacity !== undefined ? trace.opacity : 1);
                }}
            }});
            Plotly.update(plotly_div, {{'opacity': updateOpacity}});
        }}
    </script>
</body>
</html>
"""

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write(final_html)

print(f"✅ 6-1 完美圆点联动版生成成功: {OUT_FILE}")