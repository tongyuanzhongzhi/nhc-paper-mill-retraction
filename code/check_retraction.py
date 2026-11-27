#!/opt/homebrew/bin/python3
# -*- coding: utf-8 -*-
"""Crossref 独立复核撤稿状态（验证 Zenodo 数据集）"""
import pandas as pd, json, urllib.request, time

CSV = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/结果/nhc_paper_mill_clean.csv'
OUT = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/结果/crossref_verification.csv'

df = pd.read_csv(CSV)
pub = df[df['status_cat'].isin(['retracted','not_retracted'])].copy()
print(f"待核 DOIs: {len(pub)}", flush=True)

def check(doi):
    url = f"https://api.crossref.org/works/{doi}"
    try:
        req = urllib.request.Request(url, headers={
            'User-Agent': 'ResearchIntegrityAudit/1.0 (mailto:tongyuanzhongzhi@outlook.com)'})
        with urllib.request.urlopen(req, timeout=25) as r:
            d = json.load(r)
        msg = d.get('message', {})
        rel = msg.get('relation', {})
        if rel.get('is-retracted-by'):
            return 'retracted'
        for u in msg.get('update-to', []) or []:
            lbl = str(u.get('label','')) + str(u.get('DOI',''))
            if 'retract' in lbl.lower() or 'withdraw' in lbl.lower():
                return 'retracted'
        title = str(msg.get('title','')).lower()
        if 'retract' in title or 'withdraw' in title or 'withdrawn' in title:
            return 'retracted'
        return 'not_retracted'
    except urllib.error.HTTPError as e:
        return 'not_found' if e.code == 404 else f'error:{e.code}'
    except Exception as e:
        return f'error:{type(e).__name__}'

rows = []
for i, r in pub.iterrows():
    doi = r['doi']
    st = check(doi)
    rows.append({'doi': doi, 'zenodo': r['status_cat'], 'crossref': st})
    if (i+1) % 10 == 0:
        print(f"  进度 {i+1}/{len(pub)}", flush=True)
    time.sleep(0.4)

rdf = pd.DataFrame(rows)
rdf.to_csv(OUT, index=False)
conc = rdf[rdf['crossref'].isin(['retracted','not_retracted'])]
agree = (conc['zenodo'] == conc['crossref']).sum()
print(f"\n=== 复核结果 ===", flush=True)
print(f"可判定: {len(conc)}/{len(rdf)}  一致: {agree}/{len(conc)} ({agree/len(conc)*100:.0f}%)", flush=True)
print(rdf['crossref'].value_counts().to_string(), flush=True)
# 不一致的明细
disc = conc[conc['zenodo'] != conc['crossref']]
print(f"\n不一致 {len(disc)} 条:", flush=True)
print(disc.to_string(), flush=True)
