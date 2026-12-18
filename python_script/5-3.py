# python_script/5-3.py
# 运行：python python_script/5-3.py

import os
import math
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.io as pio
from scipy.stats import chi2_contingency

# ---------------------------------------------------------
# 0. 路径
# ---------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)

DATA_XLSX = os.path.join(PROJECT_ROOT, 'data_source', 'restaurant.xlsx')
# HTML 文件名为 5-3.html
OUT_HTML = os.path.join(PROJECT_ROOT, 'page', '5-3.html')

print("读取 Excel:", DATA_XLSX)
df = pd.read_excel(DATA_XLSX)
print(f"原始记录数: {len(df)}")

# ---------------------------------------------------------
# 1. 字段名兼容与清洗
# ---------------------------------------------------------
df.columns = [str(c).strip() for c in df.columns]

RENAME_MAP = {}
for c in df.columns:
    cu = c.upper()
    if cu == 'BORO':
        RENAME_MAP[c] = 'BORO'
    elif cu in ('CUISINE DESCRIPTION', 'CUISINE'):
        RENAME_MAP[c] = 'CUISINE DESCRIPTION'
    elif cu == 'GRADE':
        RENAME_MAP[c] = 'GRADE'
df = df.rename(columns=RENAME_MAP)

required = ['BORO', 'CUISINE DESCRIPTION', 'GRADE']
missing = [c for c in required if c not in df.columns]
if missing:
    raise KeyError(f"缺少必要字段: {missing}。实际列名: {df.columns.tolist()}")

df['BORO'] = df['BORO'].astype(str).str.strip()
# 与 5-1 / 5-2 统一菜系命名口径
df['CUISINE DESCRIPTION'] = df['CUISINE DESCRIPTION'].astype(str).str.strip().str.title()

GRADE_ORDER = ['A', 'B', 'C', 'Closed', 'Others']
GRADE_COLORS = {
    'A': '#10B981',
    'B': '#FDE68A',
    'C': '#FDA4AF',
    'Closed': '#EF4444',
    'Others': '#94A3B8'
}

def clean_grade(g):
    if pd.isna(g):
        return 'Others'
    g = str(g).strip()
    if g in ('A', 'B', 'C', 'Closed'):
        return g
    return 'Others'

df['GRADE_CLEAN'] = df['GRADE'].apply(clean_grade)

def display_grade(g):
    # Others 实为 N/Z/P 等行政状态，不是卫生等级
    return '待评级/其他（非等级）' if g == 'Others' else g

df = df[~df['BORO'].isin(['', 'nan', 'None'])]
df = df[~df['CUISINE DESCRIPTION'].isin(['', 'nan', 'None'])]

BORO_ORDER = ['Manhattan', 'Brooklyn', 'Queens', 'Bronx', 'Staten Island']
existing = [b for b in BORO_ORDER if b in df['BORO'].unique()]
others = [b for b in df['BORO'].unique() if b not in BORO_ORDER]
BORO_ORDER = existing + sorted(others)

# ---------------------------------------------------------
# 2. 选取 Top 20 菜系
# ---------------------------------------------------------
TOP_N = 20
cuisine_counts = df['CUISINE DESCRIPTION'].value_counts()
total_cuisines = len(cuisine_counts)
top_cuisines = cuisine_counts.head(TOP_N).index.tolist()
df_top = df[df['CUISINE DESCRIPTION'].isin(top_cuisines)].copy()

# ---------------------------------------------------------
# 3. 逐菜系卡方检验 + FDR 校正
# ---------------------------------------------------------
def cuisine_chi2(sub):
    if len(sub) < 30:
        return None
    table = pd.crosstab(sub['BORO'], sub['GRADE_CLEAN'])
    for g in GRADE_ORDER:
        if g not in table.columns:
            table[g] = 0
    table = table[GRADE_ORDER]
    table = table[table.sum(axis=1) > 0]
    if table.shape[0] < 2:
        return None
    try:
        chi2, p, dof, expected = chi2_contingency(table)
    except ValueError:
        return None
    n_cell = table.values.sum()
    cramers_v = math.sqrt(chi2 / (n_cell * (min(table.shape) - 1))) if n_cell > 0 else 0
    sparse = bool((expected < 5).any())
    return {'p': p, 'cramers_v': cramers_v, 'sparse': sparse}

chi_results = {}
for cuisine, sub in df_top.groupby('CUISINE DESCRIPTION'):
    res = cuisine_chi2(sub)
    if res is not None:
        chi_results[cuisine] = res

if chi_results:
    cuisines_tested = list(chi_results.keys())
    pvals = np.array([chi_results[c]['p'] for c in cuisines_tested])
    order = np.argsort(pvals)
    ranked = pvals[order]
    m = len(ranked)
    qvals = np.empty(m)
    prev = 1.0
    for i in range(m - 1, -1, -1):
        val = min(prev, ranked[i] * m / (i + 1))
        qvals[i] = val
        prev = val
    qvals_original = np.empty(m)
    qvals_original[order] = qvals
    for c, q in zip(cuisines_tested, qvals_original):
        chi_results[c]['q'] = q

# ---------------------------------------------------------
# 4. 分面堆叠条形图
# ---------------------------------------------------------
cuisines = top_cuisines
n_cuisines = len(cuisines)

COLS = 2
ROWS = math.ceil(n_cuisines / COLS)
SUBPLOT_HEIGHT = 320

v_spacing = min(0.05, 0.8 / max(ROWS - 1, 1))
h_spacing = 0.08

subplot_titles = []
for c in cuisines:
    label = f"{c} (n={cuisine_counts[c]})"
    if c in chi_results:
        label += f", V={chi_results[c]['cramers_v']:.3f}"
    if c in chi_results and chi_results[c].get('q', 1.0) < 0.05:
        label += " *"
    subplot_titles.append(label)

fig = make_subplots(
    rows=ROWS, cols=COLS,
    subplot_titles=subplot_titles,
    vertical_spacing=v_spacing,
    horizontal_spacing=h_spacing
)

legend_shown = set()

for i, cuisine in enumerate(cuisines):
    r = i // COLS + 1
    c = i % COLS + 1

    sub = df_top[df_top['CUISINE DESCRIPTION'] == cuisine]
    table = pd.crosstab(sub['BORO'], sub['GRADE_CLEAN'])
    for g in GRADE_ORDER:
        if g not in table.columns:
            table[g] = 0
    table = table[GRADE_ORDER]
    table = table.reindex(BORO_ORDER, fill_value=0)
    totals = table.sum(axis=1).replace(0, np.nan)
    ratios = table.div(totals, axis=0).fillna(0)

    for g in GRADE_ORDER:
        show_legend = g not in legend_shown
        if show_legend:
            legend_shown.add(g)
        fig.add_trace(
            go.Bar(
                x=ratios.index.tolist(),
                y=ratios[g].tolist(),
                name=display_grade(g),
                marker=dict(color=GRADE_COLORS[g], line=dict(width=0)),
                legendgroup=g,
                showlegend=show_legend,
                hovertemplate=(
                    f"<b>{cuisine}</b><br>"
                    "%{x}<br>"
                    f"{display_grade(g)}: %{{y:.1%}}<extra></extra>"
                )
            ),
            row=r, col=c
        )

# ---------------------------------------------------------
# 5. 布局 (优化图例对齐与间距)
# ---------------------------------------------------------
fig.update_layout(
    barmode='stack',
    height=max(ROWS * SUBPLOT_HEIGHT, 600),
    paper_bgcolor='#FFFBEB',
    plot_bgcolor='#FFFFFF',
    font=dict(family='Inter, sans-serif', color='#1F2937', size=11),
    
    # 重点修改：图例布局
    legend=dict(
        orientation='h',
        yanchor='bottom', y=1.01,
        xanchor='center', x=0.5,
        title=None, # 去掉了原来的 'Grade' 标题，避免不居中和占位
        font=dict(size=12, family='Inter, sans-serif'),
        itemsizing='constant', # 保证所有色块大小一致
        itemwidth=30,          # 如果觉得太挤，可以将 30 改大（如 40）
        traceorder='normal',
        bgcolor='rgba(255,255,255,0)' # 去除图例自带的背景框
    ),
    margin=dict(l=40, r=40, t=80, b=40), # t 调小一点，因为去掉了图例标题
    hoverlabel=dict(
        bgcolor='#FFFFFF',
        font=dict(family='Inter, sans-serif', size=12, color='#1F2937'),
        bordercolor='#E2E8F0'
    )
)

fig.update_xaxes(tickfont=dict(size=10), showgrid=False, zeroline=False)
fig.update_yaxes(tickformat='.0%', tickfont=dict(size=10),
                 gridcolor='#F1F5F9', zeroline=False, range=[0, 1])

for ann in fig.layout.annotations:
    ann.font = dict(family='Inter, sans-serif', size=11, color='#334155')

# ---------------------------------------------------------
# 6. 生成 HTML
# ---------------------------------------------------------
plotly_html = pio.to_html(
    fig,
    include_plotlyjs="../assets/plotly.min.js",
    full_html=False,
    config={
        'displayModeBar': True,
        'displaylogo': False,
        'modeBarButtonsToRemove': ['lasso2d', 'select2d']
    }
)

n_sig = sum(1 for c in chi_results if chi_results[c].get('q', 1) < 0.05) if chi_results else 0
n_tested = len(chi_results)

html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>5-3 同一菜系在不同区的评级构成是否一致</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Playfair+Display:wght@600;700&display=swap" rel="stylesheet">
<style>
    * {{ box-sizing: border-box; }}
    body {{
        margin: 0;
        padding: 32px 24px;
        background: #FFFBEB;
        font-family: 'Inter', sans-serif;
        color: #1F2937;
    }}
    .page-wrap {{ max-width: 1400px; margin: 0 auto; }}
    .card {{
        background: #FFFFFF;
        border-radius: 24px;
        box-shadow: 0 4px 24px rgba(0, 0, 0, 0.06);
        padding: 28px 28px;
        margin-bottom: 24px;
    }}
    h1 {{
        font-family: 'Playfair Display', serif;
        font-size: 24px;
        font-weight: 700;
        margin: 0 0 20px;
        color: #1F2937;
        text-align: center;
    }}
    
    .meta-badges {{
        display: flex;
        justify-content: center;
        flex-wrap: wrap;
        gap: 12px;
        margin-bottom: 28px;
    }}
    .meta-badge {{
        display: inline-flex;
        align-items: center;
        padding: 8px 16px;
        border-radius: 999px;
        font-size: 13px;
        font-weight: 500;
        line-height: 1;
    }}
    .badge-total {{ background: #EFF6FF; color: #1D4ED8; }}
    .badge-top {{ background: #F0FDF4; color: #15803D; }}
    .badge-sig {{ background: #FEF2F2; color: #B91C1C; }}

    .chart-scroll {{
        max-height: 80vh;
        overflow-y: auto;
        overflow-x: hidden;
        border-radius: 16px;
        background: #FFFFFF;
        padding: 8px;
    }}
    .chart-scroll::-webkit-scrollbar {{ width: 8px; }}
    .chart-scroll::-webkit-scrollbar-track {{ background: #F8FAFC; border-radius: 8px; }}
    .chart-scroll::-webkit-scrollbar-thumb {{ background: #CBD5E1; border-radius: 8px; }}
    .chart-scroll::-webkit-scrollbar-thumb:hover {{ background: #94A3B8; }}
</style>
</head>
<body>
<div class="page-wrap">
    <div class="card">
        <h1>不同行政区下的菜系差异</h1>
        
        <div class="meta-badges">
            <span class="meta-badge badge-top">展示违规记录数 Top {TOP_N}</span>
        </div>
        
        <div class="chart-scroll">
            {plotly_html}
        </div>
    </div>
</div>
</body>
</html>
"""

os.makedirs(os.path.dirname(OUT_HTML), exist_ok=True)
with open(OUT_HTML, 'w', encoding='utf-8') as f:
    f.write(html)

print(f"已生成：{OUT_HTML}")