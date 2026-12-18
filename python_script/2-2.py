# 2-2.py
import os
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.io as pio
import urllib.request
import json

# ===== 1. 路径配置 =====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(SCRIPT_DIR, "..", "data_source", "restaurant.xlsx")
OUT_FILE = os.path.join(SCRIPT_DIR, "..", "page", "2-2.html")
GEOJSON_CACHE = os.path.join(SCRIPT_DIR, "..", "data_source", "nyc_boroughs.geojson")

df = pd.read_excel(FILE, sheet_name=0)

# ===== 2. 数据提取与处理 =====
df_valid = df[["CAMIS", "INSPECTION DATE", "BORO", "Latitude", "Longitude", "SCORE", "GRADE", "DBA", "CUISINE DESCRIPTION"]].copy()
df_valid["INSPECTION DATE"] = pd.to_datetime(df_valid["INSPECTION DATE"], errors="coerce")
df_valid["SCORE"] = pd.to_numeric(df_valid["SCORE"], errors="coerce")
df_valid = df_valid.dropna(subset=["CAMIS", "INSPECTION DATE", "Latitude", "Longitude", "GRADE"])

df_map_points = df_valid.copy()

# 加入微小抖动
np.random.seed(42)
df_map_points["Lon_Jittered"] = df_map_points["Longitude"] + np.random.normal(0, 0.0005, len(df_map_points))
df_map_points["Lat_Jittered"] = df_map_points["Latitude"] + np.random.normal(0, 0.0005, len(df_map_points))

def simplify_grade(g):
    g = str(g).strip().upper()
    if g in ["A", "B", "C", "CLOSED"]: return g
    return "OTHER"

df_map_points["GRADE_CLEAN"] = df_map_points["GRADE"].apply(simplify_grade)

# 宏观用全量历史记录算（按 A 级占比排名）
cross_tab = pd.crosstab(df_map_points["BORO"], df_map_points["GRADE_CLEAN"], normalize="index") * 100
cross_tab = cross_tab.fillna(0).reset_index()

for col in ["A", "B", "C", "CLOSED", "OTHER"]:
    if col not in cross_tab.columns:
        cross_tab[col] = 0.0

# 按 A 级占比从高到低排序（第一名在前）
cross_tab = cross_tab.sort_values("A", ascending=False).reset_index(drop=True)

# 【核心修改1】：设定 5 种非常分明的高级颜色
distinct_colors = ["#10B981", "#86EFAC", "#FDE68A", "#FDA4AF", "#EF4444"]

# 建立排名映射字典
color_map = {}
for i, row in cross_tab.iterrows():
    color_map[row["BORO"]] = distinct_colors[i]

cross_tab["color_idx"] = cross_tab.index 
BG = "#FFFBEB"

# ===== 3. 拆分微观图层 =====
trace_a_lat, trace_a_lon, trace_a_data = [], [], []
trace_b_lat, trace_b_lon, trace_b_data = [], [], []
trace_c_lat, trace_c_lon, trace_c_data = [], [], []
trace_closed_lat, trace_closed_lon, trace_closed_data = [], [], []

for _, row in df_map_points.iterrows():
    g = row["GRADE_CLEAN"]
    lat, lon = row["Lat_Jittered"], row["Lon_Jittered"]
    data = [row["DBA"], row["CUISINE DESCRIPTION"], row["SCORE"], row["BORO"]]
    
    if g == "A":
        trace_a_lat.append(lat); trace_a_lon.append(lon); trace_a_data.append(data)
    elif g == "B":
        trace_b_lat.append(lat); trace_b_lon.append(lon); trace_b_data.append(data)
    elif g == "C":
        trace_c_lat.append(lat); trace_c_lon.append(lon); trace_c_data.append(data)
    else:
        trace_closed_lat.append(lat); trace_closed_lon.append(lon); trace_closed_data.append(data)

# ===== 4. 加载真实边界 =====
nyc_geojson = None
if os.path.exists(GEOJSON_CACHE):
    with open(GEOJSON_CACHE, "r", encoding="utf-8") as f:
        nyc_geojson = json.load(f)
else:
    print("本地无缓存，正在尝试下载...")
    geojson_url = "https://raw.githubusercontent.com/codeforgermany/click_that_hood/main/public/data/new-york-city-boroughs.geojson"
    try:
        with urllib.request.urlopen(geojson_url, timeout=10) as response:
            data = response.read().decode()
            with open(GEOJSON_CACHE, "w", encoding="utf-8") as f:
                f.write(data)
            nyc_geojson = json.loads(data)
    except Exception as e:
        print(f"下载失败: {e}")

fig = go.Figure()

hover_tpl = "<b>%{customdata[0]}</b><br>餐厅种类: %{customdata[1]}<br>卫生得分: <b>%{customdata[2]}</b><br>行政区: %{customdata[3]}<extra></extra>"

fig.add_trace(go.Scattermap(lat=trace_a_lat, lon=trace_a_lon, mode='markers', marker=dict(size=4, color="#86EFAC", opacity=0.6), customdata=trace_a_data, hovertemplate=hover_tpl, name="A 级", visible=True))
fig.add_trace(go.Scattermap(lat=trace_b_lat, lon=trace_b_lon, mode='markers', marker=dict(size=4, color="#FDE68A", opacity=0.6), customdata=trace_b_data, hovertemplate=hover_tpl, name="B 级", visible=True))
fig.add_trace(go.Scattermap(lat=trace_c_lat, lon=trace_c_lon, mode='markers', marker=dict(size=4, color="#FDA4AF", opacity=0.6), customdata=trace_c_data, hovertemplate=hover_tpl, name="C 级", visible=True))
fig.add_trace(go.Scattermap(lat=trace_closed_lat, lon=trace_closed_lon, mode='markers', marker=dict(size=4, color="#94A3B8", opacity=0.6), customdata=trace_closed_data, hovertemplate=hover_tpl, name="Closed / 其他(含待评级)", visible=True))

# 宏观多边形层
if nyc_geojson:
    fig.add_trace(go.Choroplethmap(
        geojson=nyc_geojson, 
        locations=cross_tab["BORO"], 
        z=cross_tab["color_idx"], 
        featureidkey="properties.name", 
        # 【核心修改2】：强行阶梯分界，确保这5个颜色绝对、彻底地分开，没有任何渐变混合
        colorscale=[
            [0.0, distinct_colors[0]], [0.2, distinct_colors[0]],
            [0.2, distinct_colors[1]], [0.4, distinct_colors[1]],
            [0.4, distinct_colors[2]], [0.6, distinct_colors[2]],
            [0.6, distinct_colors[3]], [0.8, distinct_colors[3]],
            [0.8, distinct_colors[4]], [1.0, distinct_colors[4]]
        ],
        zmin=0, zmax=4,
        marker_opacity=0.9, 
        marker_line_width=2, 
        marker_line_color="#FFFFFF",
        showscale=False, 
        text=cross_tab["BORO"],
        customdata=cross_tab[["BORO", "A", "B", "C", "CLOSED", "OTHER"]],
        hovertemplate=(
            "<b>%{customdata[0]}</b><br><br>" +
            "A 级: <b>%{customdata[1]:.1f}%</b><br>" +
            "B 级: <b>%{customdata[2]:.1f}%</b><br>" +
            "C 级: <b>%{customdata[3]:.1f}%</b><br>" +
            "Closed: <b>%{customdata[4]:.1f}%</b><br>" +
            "待评级/其他: %{customdata[5]:.1f}%<extra></extra>"
        ),
        name="行政区", visible=False 
    ))

fig.update_layout(
    title=dict(
        text="高风险餐厅地理空间分布<br><span style='font-size:14px;color:#6B7280'>注：微观视图展示历史全量违规记录（一条违规一个点，同一次检查的多条违规会呈现为多个抖动散点）；宏观视图依据各区 A 级占比排名，呈现 5 种高对比度色块。</span>",
        font=dict(family="Playfair Display, serif", size=24, color="#1F2937"),
        x=0.5, xanchor="center", y=0.95
    ),
    map=dict(style="carto-positron", center=dict(lat=40.7128, lon=-74.0060), zoom=9.5),
    paper_bgcolor=BG, margin=dict(l=0, r=0, t=80, b=0), height=700,
    showlegend=False,
    hoverlabel=dict(bgcolor="white", bordercolor="#E5E7EB", font=dict(family="Inter", size=14, color="#1F2937"))
)

html_content = pio.to_html(fig, include_plotlyjs="../assets/plotly.min.js", full_html=False, config={"displayModeBar": False, "responsive": True})

macro_items = ""
for i, row in cross_tab.iterrows():
    macro_items += (
        f'<div style="display: flex; align-items: center; gap: 6px;">'
        f'<span style="width:12px; height:12px; background:{distinct_colors[i]}; border-radius:3px; flex-shrink:0;"></span>'
        f'<span style="font-size:12px; color:#374151;">{i+1}. {row["BORO"]}</span></div>'
    )

controls_html = f"""
<div style="position: absolute; bottom: 40px; left: 40px; background: rgba(255, 255, 255, 0.95); padding: 16px 20px; border-radius: 16px; box-shadow: 0 4px 20px rgba(0,0,0,0.1); font-size: 14px; z-index: 100; font-family: 'Inter'; width: 240px;">
    <div style="display: flex; gap: 15px; margin-bottom: 15px; border-bottom: 1px solid #E5E7EB; padding-bottom: 12px;">
        <label style="cursor: pointer; display: flex; align-items: center; gap: 5px; color: #1F2937; font-weight: 600;">
            <input type="radio" name="map_mode" value="store" checked onclick="switchMapMode('store')"> 微观记录点位
        </label>
        <label style="cursor: pointer; display: flex; align-items: center; gap: 5px; color: #1F2937; font-weight: 600;">
            <input type="radio" name="map_mode" value="boro" onclick="switchMapMode('boro')"> 宏观行政区
        </label>
    </div>
    <div id="legend-grid" style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px;">
        <div class="legend-item" onclick="highlightGrade('A', this)" style="display: flex; align-items: center; cursor: pointer; opacity: 1; transition: opacity 0.2s;">
            <span style="width:12px; height:12px; background:#86EFAC; border-radius:3px; margin-right:6px;"></span><span style="font-size:12px; color:#374151;">A 级</span>
        </div>
        <div class="legend-item" onclick="highlightGrade('B', this)" style="display: flex; align-items: center; cursor: pointer; opacity: 1; transition: opacity 0.2s;">
            <span style="width:12px; height:12px; background:#FDE68A; border-radius:3px; margin-right:6px;"></span><span style="font-size:12px; color:#374151;">B 级</span>
        </div>
        <div class="legend-item" onclick="highlightGrade('C', this)" style="display: flex; align-items: center; cursor: pointer; opacity: 1; transition: opacity 0.2s;">
            <span style="width:12px; height:12px; background:#FDA4AF; border-radius:3px; margin-right:6px;"></span><span style="font-size:12px; color:#374151;">C 级</span>
        </div>
        <div class="legend-item" onclick="highlightGrade('Closed', this)" style="display: flex; align-items: center; cursor: pointer; opacity: 1; transition: opacity 0.2s;">
            <span style="width:12px; height:12px; background:#94A3B8; border-radius:3px; margin-right:6px;"></span><span style="font-size:12px; color:#374151;">Closed / 其他</span>
        </div>
    </div>
    <div id="macro-legend" style="display: none; grid-template-columns: 1fr 1fr; gap: 8px;">
        <div style="grid-column: 1 / -1; font-size: 12px; color: #6B7280; margin-bottom: 2px;">按 A 级占比排名</div>
        {macro_items}
    </div>
</div>
"""

js_script = """
<script>
    var plotly_div = document.querySelector('.plotly-graph-div');
    var currentMode = 'store'; 
    var currentHighlight = null;

    function switchMapMode(mode) {
        currentMode = mode;
        if (mode === 'store') {
            document.getElementById('legend-grid').style.display = 'grid';
            document.getElementById('macro-legend').style.display = 'none';
            updateChart();
        } else {
            document.getElementById('legend-grid').style.display = 'none'; 
            document.getElementById('macro-legend').style.display = 'grid';
            Plotly.update(plotly_div, {'visible': [false, false, false, false, true]}); 
        }
    }

    function highlightGrade(grade, el) {
        if (currentHighlight === grade) {
            currentHighlight = null;
        } else {
            currentHighlight = grade;
        }

        document.querySelectorAll('.legend-item').forEach(item => {
            if (currentHighlight === null) {
                item.style.opacity = 1; 
            } else {
                var text = item.innerText.trim();
                if (text.includes(currentHighlight) || (currentHighlight === 'Closed' && text.includes('Closed'))) {
                    item.style.opacity = 1; 
                } else {
                    item.style.opacity = 0.3; 
                }
            }
        });

        updateChart();
    }

    function updateChart() {
        var vis = [true, true, true, true, false];
        
        if (currentHighlight !== null) {
            if (currentHighlight === 'A') vis = [true, false, false, false, false];
            else if (currentHighlight === 'B') vis = [false, true, false, false, false];
            else if (currentHighlight === 'C') vis = [false, false, true, false, false];
            else if (currentHighlight === 'Closed') vis = [false, false, false, true, false];
        }
        
        Plotly.update(plotly_div, {'visible': vis});
    }
</script>
"""

final_html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>2-2 地理空间分布</title>
    <style>
        body {{ background-color: {BG}; margin: 0; padding: 30px; display: flex; justify-content: center; font-family: 'Inter', -apple-system, sans-serif; }}
        .dashboard-card {{ background: #FFFFFF; width: 100%; max-width: 1200px; border-radius: 24px; padding: 10px; box-shadow: 0 12px 40px rgba(0, 0, 0, 0.04); border: 1px solid rgba(255, 255, 255, 0.8); position: relative; overflow: hidden; }}
        input[type="radio"] {{ accent-color: #1F2937; width: 14px; height: 14px; }}
        .legend-item:hover {{ background-color: #F3F4F6; border-radius: 4px; padding: 2px; margin: -2px; }}
    </style>
</head>
<body>
    <div class="dashboard-card">
        {html_content}
        {controls_html}
    </div>
    {js_script}
</body>
</html>
"""

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write(final_html)

print(f"✅ 2-2 宏观 5 色强对比版生成成功: {OUT_FILE}")