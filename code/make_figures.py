#!/Users/daizhensheng/.hermes/heavens-net-venv/bin/python
# -*- coding: utf-8 -*-
"""生成论文图（matplotlib, heavens-net-venv）"""
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

CSV = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/结果/nhc_paper_mill_clean.csv'
FIG = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/结果/'

plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False,
                     'font.family': 'DejaVu Sans'})

df = pd.read_csv(CSV)
pub = df[df['status_cat'].isin(['retracted','not_retracted'])].copy()

# ---- Figure 1: 出版商撤稿转化率 ----
pub['publisher'] = pub['doi'].apply(lambda d: 'other')
def pubname(doi):
    if pd.isna(doi): return 'other'
    doi = str(doi)
    m = {'/10.1016/':'Elsevier','/10.1111/':'Wiley','/10.1002/':'Wiley',
         '/10.1186/':'BMC/Springer','/10.1007/':'Springer','/10.1080/':'Taylor&Francis',
         '/10.1155/':'Hindawi(Wiley)','/10.2174/':'Bentham'}
    for k,v in m.items():
        if k in doi: return v
    return 'other'
pub['publisher'] = pub['doi'].apply(pubname)

g = pub.groupby('publisher').agg(total=('status_cat','size'),
                                 retracted=('status_cat', lambda s:(s=='retracted').sum()))
g['rate'] = g['retracted']/g['total']*100
g = g[g['total']>=2].sort_values('rate')

fig, ax = plt.subplots(figsize=(7, 4.2))
y = np.arange(len(g))
ax.barh(y, g['rate'], color='#d1495b', alpha=0.85)
ax.set_yticks(y); ax.set_yticklabels([f"{i} (n={r['total']})" for i,r in g.iterrows()])
ax.set_xlabel('Retraction conversion rate (%)')
ax.set_title('Retraction response by publisher (published paper-mill articles)')
for yi, (_, r) in zip(y, g.iterrows()):
    ax.text(r['rate']+1, yi, f"{r['rate']:.0f}%", va='center', fontsize=9)
ax.set_xlim(0, 115)
plt.tight_layout(); plt.savefig(FIG+'fig1_publisher.png', dpi=300); plt.close()

# ---- Figure 2: 批次 × 状态堆叠 ----
df['batch_label'] = df['batch'].map({1:'Apr 9',2:'May 15',3:'Jun 12',4:'Jul 10',5:'Jul 30',6:'Nov 5'})
st = df.groupby('batch_label')['status_cat'].value_counts().unstack(fill_value=0)
cols = {'retracted':'#d1495b','not_retracted':'#6d6d6d','not_published':'#c9c9c9'}
order = [c for c in cols if c in st.columns]
fig, ax = plt.subplots(figsize=(7, 4.2))
bottom = np.zeros(len(st))
for c in order:
    ax.bar(range(len(st)), st[c], bottom=bottom, label=c.replace('_',' '), color=cols[c])
    bottom += st[c].values
ax.set_xticks(range(len(st))); ax.set_xticklabels(st.index)
ax.set_ylabel('Number of records')
ax.set_xlabel('NHC notice batch (2026)')
ax.set_title('Retraction status by notice batch')
ax.legend(frameon=False, fontsize=9)
plt.tight_layout(); plt.savefig(FIG+'fig2_batch.png', dpi=300); plt.close()
print("figures saved:", FIG+'fig1_publisher.png', FIG+'fig2_batch.png')
