#!/Users/daizhensheng/.hermes/heavens-net-venv/bin/python
# -*- coding: utf-8 -*-
"""Figure 1: STROBE 流程图 v3（精确边到边坐标）"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

BASE = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/'

fig, ax = plt.subplots(figsize=(8, 7.2))
ax.set_xlim(0, 11); ax.set_ylim(0, 13); ax.axis('off')

# 框：(cx, cy, w, h) -> 边界 top/bottom
boxes = {}

def box(cx, cy, w, h, text, fc='#eef3fa', ec='#2b4c7e', fs=10, weight='normal'):
    x, y = cx - w/2, cy - h/2
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03",
                 fc=fc, ec=ec, lw=1.5))
    ax.text(cx, cy, text, ha='center', va='center', fontsize=fs, fontweight=weight)
    boxes[text.split('\n')[0]] = (cx, cy, w, h)

def arrow(x1, y1, x2, y2, color='#333'):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle='-|>',
                 mutation_scale=15, lw=1.5, color=color, shrinkA=0, shrinkB=0))

# 顶部框
box(5.5, 12.0, 6.4, 1.15, '94 article records named in\n6 NHC notice batches\n(9 April – 5 November 2026)', fc='#dbe4f0')
top_bottom = 12.0 - 1.15/2   # 11.425

# 86 框
box(5.5, 9.55, 4.4, 1.0, '86 published articles')
top86 = 9.55 + 1.0/2         # 10.05
bot86 = 9.55 - 1.0/2         # 9.05

# 核验框
box(5.5, 7.45, 7.4, 1.15, 'Independent verification (source dataset vs Crossref + Retraction Watch)\n79 concordant  ·  7 discordant → adjudicated on publisher landing pages',
    fc='#f5f5f5', ec='#777', fs=9)
top_v = 7.45 + 1.15/2        # 8.025
bot_v = 7.45 - 1.15/2        # 6.875

# 结果框
box(3.2, 4.9, 3.3, 1.05, '17 retracted\n(19.8%)', fc='#f7dcdc', ec='#D55E00', fs=11, weight='bold')
box(7.8, 4.9, 3.3, 1.05, '69 not retracted\n(80.2%)', fc='#e0e0e0', ec='#444', fs=11, weight='bold')
top_res = 4.9 + 1.05/2       # 5.425

# 箭头（边到边）
arrow(5.5, top_bottom, 5.5, top86)     # 94 → 86
arrow(5.5, bot86, 5.5, top_v)          # 86 → 核验
arrow(3.9, bot_v, 3.2, top_res)        # 核验 → 16
arrow(7.1, bot_v, 7.8, top_res)        # 核验 → 70

# Excluded 侧支（在 94→86 过渡上）
ax.plot([5.5, 9.3], [10.74, 10.74], color='#555', lw=1.1)
ax.text(9.45, 10.74, 'Excluded: 8 records\nnever published\n(1 ambiguous title match)',
        fontsize=8, color='#555', va='center', ha='left')

ax.text(5.5, 3.95, 'As of 27 November 2026 (observation date)', fontsize=8.5, ha='center', color='#555', style='italic')

plt.tight_layout()
plt.savefig('/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/投稿包/Figure1_flowchart.png', dpi=300, bbox_inches='tight', facecolor='white', pad_inches=0.15)
plt.savefig('/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/投稿包/Figure1_flowchart.pdf', dpi=300, bbox_inches='tight', facecolor='white', pad_inches=0.15)
plt.close()
print("Figure1 v3 完成（17/69 修正版）")
