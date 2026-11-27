#!/Users/daizhensheng/.hermes/heavens-net-venv/bin/python
# -*- coding: utf-8 -*-
"""Figure 1（STROBE 流程图）+ Figure 3（双面板：撤稿转化率 + 未撤稿引用负担）。"""
import pandas as pd, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

BASE = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/'
df = pd.read_csv(BASE + '结果/analysis_enriched.csv')
pub = df[df['status_cat'].isin(['retracted','not_retracted'])].copy()

# ================= Figure 1: STROBE 流程图 =================
fig, ax = plt.subplots(figsize=(7.5, 6.5))
ax.set_xlim(0, 10); ax.set_ylim(0, 12); ax.axis('off')

def box(x, y, w, h, text, fc='#eef3fa', ec='#2b4c7e', fs=10, weight='normal'):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02",
                 fc=fc, ec=ec, lw=1.5))
    ax.text(x+w/2, y+h/2, text, ha='center', va='center', fontsize=fs, fontweight=weight)

def arrow(x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle='-|>',
                 mutation_scale=16, lw=1.5, color='#333'))

# 顶部：94 条记录
box(2.0, 10.6, 6.0, 1.0, '94 article records named in 6 NHC notice batches\n(9 April – 5 November 2026)', fc='#dbe4f0')
arrow(5.0, 10.6, 5.0, 9.9)
ax.text(5.15, 10.25, 'Excluded: 8 records never published\n(1 ambiguous title match)', fontsize=8.5, color='#555', ha='left')

# 86 篇已发表
box(2.0, 8.7, 6.0, 0.95, '86 published articles', fc='#eef3fa')
arrow(5.0, 8.7, 5.0, 7.9)

# 双源核验
box(1.2, 6.7, 7.6, 0.95, 'Dual-source verification (Zenodo + Crossref)\n79 concordant  ·  7 discordant → adjudicated on publisher landing pages',
    fc='#f5f5f5', ec='#777')

# 结果
arrow(3.4, 6.7, 3.4, 5.9)
arrow(6.6, 6.7, 6.6, 5.9)
box(1.6, 4.9, 3.6, 1.0, '16 retracted\n(18.6%)', fc='#f7dcdc', ec='#D55E00', fs=11, weight='bold')
box(4.8, 4.9, 3.6, 1.0, '70 not retracted\n(81.4%)', fc='#dcdcdc', ec='#444', fs=11, weight='bold')

ax.text(5.0, 4.4, 'As of 5 November 2026 (observation date)', fontsize=8.5, ha='center', color='#555', style='italic')
ax.text(0.1, 0.15, 'STROBE-style cohort flow', fontsize=10, fontweight='bold', color='#333')
plt.tight_layout()
plt.savefig(BASE + '结果/Figure1_flowchart.png', dpi=300, bbox_inches='tight', facecolor='white', pad_inches=0.15)
plt.savefig(BASE + '结果/Figure1_flowchart.pdf', dpi=300, bbox_inches='tight', facecolor='white', pad_inches=0.15)
plt.close()
print("Figure1 已保存")

# ================= Figure 3: 双面板 =================
major = {'Elsevier','Wiley','Taylor&Francis','Springer','Bentham','BMC/Springer','Hindawi(Wiley)'}
pub['grp'] = pub['publisher'].apply(lambda p: p if p in major else 'Other')

# 分组统计
g = pub.groupby('grp').agg(total=('status_cat','size'),
                           retracted=('status_cat', lambda s:(s=='retracted').sum()),
                           unretracted_citations=('citations', lambda c: int(c[pub.loc[c.index,'status_cat']=='not_retracted'].sum())),
                           unretracted_n=('status_cat', lambda s:(s=='not_retracted').sum()))
g['rate'] = g['retracted']/g['total']*100

# 出版商显示名统一（与 Table 2 一致）
display = {'Hindawi(Wiley)':'Hindawi (Wiley)', 'Taylor&Francis':'Taylor & Francis',
           'BMC/Springer':'BMC / Springer Nature', 'Elsevier':'Elsevier', 'Wiley':'Wiley',
           'Springer':'Springer', 'Bentham':'Bentham', 'Other':'Other'}

# 排序：按撤稿率（Panel A），按引用负担（Panel B）
order_a = g.sort_values('rate', ascending=True).index
order_b = g.sort_values('unretracted_citations', ascending=True).index

fig, (axA, axB) = plt.subplots(1, 2, figsize=(12, 4.5))

# Panel A: 撤稿转化率
ga = g.loc[order_a]
y = np.arange(len(ga))
bars = axA.barh(y, ga['rate'], color='#D55E00', alpha=0.85)
axA.set_yticks(y); axA.set_yticklabels([f"{display.get(p,p)}\n(n={int(ga.loc[p,'total'])})" for p in order_a], fontsize=8.5)
def pct(x):
    s = f"{x:.1f}"
    return s.rstrip('0').rstrip('.') + '%'

for yi, p in zip(y, order_a):
    axA.text(ga.loc[p,'rate']+1.5, yi, pct(ga.loc[p,'rate']), va='center', fontsize=9)
axA.set_xlabel('Retraction conversion rate (%)', fontsize=10)
axA.set_title('A. Retraction response by publisher', fontsize=11, fontweight='bold', loc='left')
axA.set_xlim(0, 110)
axA.spines['top'].set_visible(False); axA.spines['right'].set_visible(False)
axA.grid(alpha=0.2, axis='x')

# Panel B: 未撤稿引用负担
gb = g.loc[order_b]
y = np.arange(len(gb))
bars = axB.barh(y, gb['unretracted_citations'], color='#0072B2', alpha=0.85)
axB.set_yticks(y); axB.set_yticklabels([f"{display.get(p,p)}\n(n={int(gb.loc[p,'unretracted_n'])})" for p in order_b], fontsize=8.5)
for yi, p in zip(y, order_b):
    axB.text(gb.loc[p,'unretracted_citations']+8, yi, f"{int(gb.loc[p,'unretracted_citations'])}", va='center', fontsize=9)
axB.set_xlabel('Cumulative citations to unretracted articles', fontsize=10)
axB.set_title('B. Citation burden of unretracted articles', fontsize=11, fontweight='bold', loc='left')
axB.spines['top'].set_visible(False); axB.spines['right'].set_visible(False)
axB.grid(alpha=0.2, axis='x')

plt.tight_layout()
plt.savefig('/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/投稿包/Figure3_dual.png', dpi=300, bbox_inches='tight', facecolor='white', pad_inches=0.15)
plt.savefig('/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/投稿包/Figure3_dual.pdf', dpi=300, bbox_inches='tight', facecolor='white', pad_inches=0.15)
plt.close()
print("Figure3 已保存（命名统一 + Elsevier 4/14）")
print("\n=== 出版商分组统计 ===")
print(g.sort_values('total', ascending=False).round(1).to_string())
