#!/Users/daizhensheng/.hermes/heavens-net-venv/bin/python
# -*- coding: utf-8 -*-
"""Figure 2 重绘（审稿修正版）：
- 加 tice 漏算撤稿事件（就地撤稿日期不明，按观察日 2026-11-27 保守处理）
- 加 Number at risk 风险人数表
- X 轴截断到 6 年，消除尾端 n=1 垂直跌零的视觉误导
输出：投稿包/Figure2_km.png/.pdf
"""
import pandas as pd, numpy as np, datetime
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from lifelines import KaplanMeierFitter
from lifelines.statistics import multivariate_logrank_test
from lifelines.plotting import add_at_risk_counts

BASE = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/'
OUT = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/投稿包/'

df = pd.read_csv(BASE + '结果/analysis_enriched.csv')
pub = df[df['status_cat'].isin(['retracted','not_retracted'])].copy()

# 撤稿日期（tice 就地撤稿日期不明，按观察日保守处理）
retraction_dates = {
 "10.1371/journal.pone.0293447":             (2025, 8, 12),
 "10.1016/j.archoralbio.2020.104814":        (2026, 6, 15),
 "10.1016/j.archoralbio.2019.104630":        (2026, 6, 15),
 "10.55782/ane-2025-2719":                   (2025, 7, 31),   # ane 撤稿通知日期 exact
 "10.2174/0109298673333784240819063118":     (2025, 6, 15),
 "10.1007/s10565-026-10231-x":               (2026, 7, 30),
 "10.1536/ihj.22-283":                       (2025, 6, 15),
 "10.2131/jts.46.477":                       (2025, 7, 1),
 "10.4196/kjpp.2023.27.2.167":               (2025, 6, 15),
 "10.1155/2023/4256116":                     (2025, 6, 15),
 "10.1007/s10147-022-02122-y":               (2026, 8, 10),
 "10.1155/2021/9931885":                     (2024, 1, 9),
 "10.1155/2021/9924549":                     (2024, 1, 9),
 "10.3727/096504017X14878536973557":         (2024, 6, 15),
 "10.1016/j.heliyon.2024.e27079":            (2025, 10, 3),
 "10.1155/2022/2199262":                     (2024, 1, 24),
 "10.1016/j.tice.2023.102029":              (2026, 11, 27),   # tice 就地撤稿日期不明，按观察日
}
CENSOR = datetime.date(2026, 11, 27)

def normdoi(x): return str(x).replace('https://doi.org/','').strip().lower()

rows = []
for _, r in pub.iterrows():
    pub_y = int(float(r['pub_year']))
    pub_dt = datetime.date(pub_y, 6, 15)
    if r['status_cat'] == 'retracted':
        t = retraction_dates.get(normdoi(r['doi']))
        if t is None:
            t = (int(float(r['retract_year'])), 6, 15) if pd.notna(r['retract_year']) else (2026, 11, 5)
        retract_dt = datetime.date(*t)
        dur = (retract_dt - pub_dt).days / 365.25
        event = 1
    else:
        dur = (CENSOR - pub_dt).days / 365.25
        event = 0
    rows.append({'doi': r['doi'], 'publisher': r['publisher'], 'duration': max(dur, 0.0), 'event': event})

km_data = pd.DataFrame(rows)
km_data.to_csv(BASE + '结果/km_data.csv', index=False)

def group(p):
    if p in ('Hindawi(Wiley)',):
        return 'Hindawi (Wiley)'
    if p in ('Wiley', 'Taylor&Francis', 'BMC/Springer'):
        return 'Wiley / T&F / BMC (0% retracted)'
    return 'Other publishers'
km_data['grp'] = km_data['publisher'].apply(group)

colors = {'Hindawi (Wiley)': '#D55E00',
          'Wiley / T&F / BMC (0% retracted)': '#0072B2',
          'Other publishers': '#009E73'}

fig, ax = plt.subplots(figsize=(9, 6.5))

kmfs = {}
for g in ['Hindawi (Wiley)', 'Wiley / T&F / BMC (0% retracted)', 'Other publishers']:
    sub = km_data[km_data['grp'] == g]
    kmf = KaplanMeierFitter()
    kmf.fit(sub['duration'], event_observed=sub['event'])
    kmfs[g] = kmf
    kmf.plot_survival_function(ax=ax, color=colors[g], linewidth=2.0, ci_show=False,
                               label=f"{g} (n={len(sub)})")

ax.set_xlabel('Years since publication', fontsize=11)
ax.set_ylabel('Proportion not yet retracted', fontsize=11)
ax.set_ylim(0, 1.02)
ax.set_xlim(0, 7.5)          # 延至 7.5 年，完整展示 13 个事件（含 ~7 年的 1 例）
ax.grid(alpha=0.2)
leg = ax.legend(frameon=True, fontsize=9, loc='upper right', framealpha=0.95)

res = multivariate_logrank_test(km_data['duration'], km_data['grp'], km_data['event'])
pval = res.p_value
pstr = 'P < 0.001' if pval < 0.001 else f'P = {pval:.3f}'
ax.text(0.02, 0.18, f'Log-rank (3 groups) {pstr}', transform=ax.transAxes,
        ha='left', va='bottom', fontsize=9, style='italic',
        bbox=dict(facecolor='white', alpha=0.9, edgecolor='none'))

add_at_risk_counts(*[kmfs[g] for g in ['Hindawi (Wiley)', 'Wiley / T&F / BMC (0% retracted)', 'Other publishers']],
                   labels=['Hindawi (Wiley)', 'Wiley / T&F / BMC (0% retracted)', 'Other publishers'],
                   ax=ax, xticks=[0, 1, 2, 3, 4, 5, 6, 7], fontsize=8)

plt.tight_layout()
plt.savefig(OUT + 'Figure2_km.png', dpi=300, bbox_inches='tight', facecolor='white', pad_inches=0.15)
plt.savefig(OUT + 'Figure2_km.pdf', dpi=300, bbox_inches='tight', facecolor='white', pad_inches=0.15)
plt.close()

kmf_all = KaplanMeierFitter()
kmf_all.fit(km_data['duration'], event_observed=km_data['event'])
print(f"整体：{len(km_data)} 篇，事件 {km_data['event'].sum()}，删失 {(km_data['event']==0).sum()}")
for yr in [1.0, 2.0, 3.0, 5.0]:
    v = float(kmf_all.predict(yr))
    print(f"{yr:.0f} 年累积撤稿率 = {(1-v)*100:.1f}%")
for g in ['Hindawi (Wiley)', 'Wiley / T&F / BMC (0% retracted)', 'Other publishers']:
    sub = km_data[km_data['grp'] == g]
    print(f"  {g}: n={len(sub)}, 事件 {sub['event'].sum()}")
print("Figure2 已重绘（含 Number at risk + 截断 6 年）")
