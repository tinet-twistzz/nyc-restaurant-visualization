# 5-1.py
import os
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.io as pio

# ===== 1. 路径配置 =====
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(SCRIPT_DIR, "..", "data_source", "restaurant.xlsx")
OUT_FILE = os.path.join(SCRIPT_DIR, "..", "page", "5-1.html")

df = pd.read_excel(FILE, sheet_name=0)

# ===== 2. 数据处理 =====
df_valid = df[["CUISINE DESCRIPTION", "GRADE"]].copy()
df_valid["GRADE"] = df_valid["GRADE"].astype(str).str.strip().str.upper()
df_valid = df_valid.dropna(subset=["CUISINE DESCRIPTION", "GRADE"])
df_valid["CUISINE"] = df_valid["CUISINE DESCRIPTION"].astype(str).str.strip().str.title()

cuisine_counts = df_valid["CUISINE"].value_counts()
valid_cuisines = cuisine_counts[cuisine_counts > 100].head(15).index.tolist()

def simplify_grade(g):
    if g == "CLOSED": return "Closed"
    if g in ["A", "B", "C"]: return g
    return "Others"

df_valid["GRADE_SIMPLE"] = df_valid["GRADE"].apply(simplify_grade)
df_plot = df_valid[df_valid["CUISINE"].isin(valid_cuisines)]

count_df = pd.crosstab(df_plot["CUISINE"], df_plot["GRADE_SIMPLE"])
percent_df = pd.crosstab(df_plot["CUISINE"], df_plot["GRADE_SIMPLE"], normalize="index") * 100

for col in ["A", "B", "C", "Closed", "Others"]:
    if col not in count_df.columns: count_df[col] = 0
    if col not in percent_df.columns: percent_df[col] = 0.0

merged_df = count_df.add_suffix('_count').join(percent_df.add_suffix('_pct'))
merged_df["TOTAL"] = merged_df[[f"{c}_count" for c in ["A", "B", "C", "Closed", "Others"]]].sum(axis=1)
merged_df = merged_df.reset_index()
merged_df = merged_df.sort_values("A_pct", ascending=False).reset_index(drop=True)

cuisine_zh_dict = {
    "American": "美餐", "Chinese": "中餐", "Cafe/Coffee/Tea": "咖啡/茶饮", 
    "Pizza": "披萨", "Italian": "意餐", "Mexican": "墨西哥餐", 
    "Japanese": "日料", "Latin American": "拉美餐", "Caribbean": "加勒比餐",
    "Bakery": "烘焙", "Indian": "印度餐", "Korean": "韩餐", "Thai": "泰餐", 
    "Spanish": "西班牙餐", "French": "法餐", "Coffee/Tea": "咖啡/茶饮",
    "Bakery Products/Desserts": "烘焙/甜点", "Hamburgers": "汉堡", "Donuts": "甜甜圈",
    "Sandwiches": "三明治", "Chicken": "炸鸡", "Seafood": "海鲜",
    "Juice, Smoothies, Fruit Salads": "果汁/沙拉"
}

# ===== 3. 生成 HTML 行 =====
rows_html = ""
# 注入一段全局 CSS 来控制悬浮提示框
style_css = """
<style>
    .tooltip-container {
        position: relative;
        cursor: help;
    }
    .tooltip-container .tooltip-text {
        visibility: hidden;
        width: 120px;
        background-color: #1F2937;
        color: #fff;
        text-align: center;
        border-radius: 6px;
        padding: 6px 8px;
        position: absolute;
        z-index: 999;
        bottom: 125%; /* 显示在正上方 */
        left: 50%;
        margin-left: -60px;
        opacity: 0;
        transition: opacity 0.2s;
        font-size: 12px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        font-weight: normal;
    }
    .tooltip-container .tooltip-text::after {
        content: "";
        position: absolute;
        top: 100%;
        left: 50%;
        margin-left: -5px;
        border-width: 5px;
        border-style: solid;
        border-color: #1F2937 transparent transparent transparent;
    }
    .tooltip-container:hover .tooltip-text {
        visibility: visible;
        opacity: 1;
    }
</style>
"""

for _, row in merged_df.iterrows():
    c_en = row["CUISINE"]
    c_zh = cuisine_zh_dict.get(c_en, "其他")
    total = int(row["TOTAL"])
    
    a_val, b_val, c_val = row["A_pct"], row["B_pct"], row["C_pct"]
    closed_val, other_val = row["Closed_pct"], row["Others_pct"]
    
    a_cnt, b_cnt, c_cnt = int(row["A_count"]), int(row["B_count"]), int(row["C_count"])
    x_cnt, o_cnt = int(row["Closed_count"]), int(row["Others_count"])
    
    a_text = f"{a_val:.1f}%" if a_val >= 2 else ""
    b_text = f"{b_val:.1f}%" if b_val >= 2 else ""
    c_text = f"{c_val:.1f}%" if c_val >= 2 else ""
    x_text = f"{closed_val:.1f}%" if closed_val >= 2 else ""
    o_text = f"{other_val:.1f}%" if other_val >= 2 else ""
    
    def get_font_size(val):
        if val < 4: return "9px"
        if val < 6: return "11px"
        return "13px"

    base_style = "display: flex; align-items: center; justify-content: center; color: white; font-weight: 600; white-space: nowrap; overflow: hidden;"
    
    row_html = f"""
    <div style="display: flex; align-items: center; margin-bottom: 12px; min-height: 50px; border-radius: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.02); background: #F8FAFC;">
        
        <!-- 左侧悬停 -->
        <div class="tooltip-container" style="width: 240px; padding: 8px 20px; flex-shrink: 0; z-index: 10; display: flex; flex-direction: column; justify-content: center;">
            <div style="font-size: 14px; font-weight: 700; color: #1F2937; font-family: 'Inter'; word-break: break-word; line-height: 1.2;">
                {c_en}
            </div>
            <div style="font-size: 12px; color: #6B7280; font-weight: 500;">
                {c_zh}
            </div>
            <span class="tooltip-text">违规记录数 N = {total:,} 条</span>
        </div>
        
        <!-- 右侧悬停 -->
        <div style="flex-grow: 1; display: flex; height: 50px; border-radius: 0 12px 12px 0; overflow: hidden;">
            <div class="tooltip-container" style="{base_style} width: {a_val}%; background: linear-gradient(90deg, #10B981 0%, #34D399 100%); font-size: 13px;">
                {a_text}<span class="tooltip-text">A级: {a_cnt:,} 条 ({a_val:.1f}%)</span>
            </div>
            <div class="tooltip-container" style="{base_style} width: {b_val}%; background: #FDE68A; color: #92400E; font-size: {get_font_size(b_val)};">
                {b_text}<span class="tooltip-text">B级: {b_cnt:,} 条 ({b_val:.1f}%)</span>
            </div>
            <div class="tooltip-container" style="{base_style} width: {c_val}%; background: #FDA4AF; font-size: {get_font_size(c_val)};">
                {c_text}<span class="tooltip-text">C级: {c_cnt:,} 条 ({c_val:.1f}%)</span>
            </div>
            <div class="tooltip-container" style="{base_style} width: {closed_val}%; background: #EF4444; font-size: {get_font_size(closed_val)};">
                {x_text}<span class="tooltip-text">Closed: {x_cnt:,} 条 ({closed_val:.1f}%)</span>
            </div>
            <div class="tooltip-container" style="{base_style} width: {other_val}%; background: #CBD5E1; color: #475569; font-size: {get_font_size(other_val)};">
                {o_text}<span class="tooltip-text">待评级/其他: {o_cnt:,} 条 ({other_val:.1f}%)</span>
            </div>
        </div>
    </div>
    """
    rows_html += row_html

# ===== 4. 拼装最终 HTML =====
legend_html = """
<div style="display: flex; justify-content: center; gap: 20px; margin-bottom: 30px; font-size: 14px; color: #374151; font-family: 'Inter';">
    <div style="display: flex; align-items: center; gap: 6px;"><span style="width:12px; height:12px; background:#10B981; border-radius:2px;"></span>A</div>
    <div style="display: flex; align-items: center; gap: 6px;"><span style="width:12px; height:12px; background:#FDE68A; border-radius:2px;"></span>B</div>
    <div style="display: flex; align-items: center; gap: 6px;"><span style="width:12px; height:12px; background:#FDA4AF; border-radius:2px;"></span>C</div>
    <div style="display: flex; align-items: center; gap: 6px;"><span style="width:12px; height:12px; background:#EF4444; border-radius:2px;"></span>Closed</div>
    <div style="display: flex; align-items: center; gap: 6px;"><span style="width:12px; height:12px; background:#CBD5E1; border-radius:2px;"></span>待评级/其他（非等级）</div>
</div>
"""

final_html = f"""
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>5-1 菜系评级构成</title>
    <style>
        body {{ background-color: #FFFBEB; margin: 0; padding: 30px; display: flex; justify-content: center; font-family: 'Inter', -apple-system, sans-serif; }}
        .dashboard-card {{ background: #FFFFFF; width: 100%; max-width: 2400px; border-radius: 24px; padding: 30px; box-shadow: 0 12px 40px rgba(0, 0, 0, 0.04); border: 1px solid rgba(255, 255, 255, 0.8); }}
        .title {{ text-align: center; font-family: 'Playfair Display', serif; font-size: 24px; color: #1F2937; margin-bottom: 10px; font-weight: bold; }}
        .subtitle {{ text-align: center; font-size: 14px; color: #6B7280; margin-bottom: 30px; }}
    </style>
    {style_css}
</head>
<body>
    <div class="dashboard-card">
        <div class="title">各菜系卫生评级构成对比</div>
        <!-- 【修改点】：删掉了多余的话 -->
        <div class="subtitle">基于违规记录数最多的 Top 15 菜系</div>
        
        {legend_html}
        
        {rows_html}
        
    </div>
</body>
</html>
"""

with open(OUT_FILE, "w", encoding="utf-8") as f:
    f.write(final_html)

print(f"✅ 5-1 极速悬浮防遮挡版生成成功: {OUT_FILE}")