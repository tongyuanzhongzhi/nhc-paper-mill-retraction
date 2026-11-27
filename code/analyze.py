#!/opt/homebrew/bin/python3
# -*- coding: utf-8 -*-
"""NHC 论文工厂通报 → 撤稿响应 分析脚本 v2（论著 B）"""
import pandas as pd
from datetime import datetime, timedelta

PATH = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/原始数据/NHC_paper_mill_V2_20261105.xlsx'
OUT  = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/结果/'

df = pd.read_excel(PATH, engine='openpyxl')
df.columns = [str(c).strip() for c in df.columns]
df = df.rename(columns={'Notification Date':'notice_serial','Status':'status',
                        'Publication Date':'pub_year','Retraction Date':'retract_year',
                        'DOI':'doi','Original Notice':'notice_url','Title':'title'})

# 通知日期：兼容 datetime / Timestamp / 序列号
def excel_date(s):
    try:
        if isinstance(s, (datetime, pd.Timestamp)):
            return pd.Timestamp(s).date()
        return (datetime(1899,12,30) + timedelta(days=int(float(s)))).date()
    except Exception:
        return None
df['notice_date'] = df['notice_serial'].apply(excel_date)
print("notice_serial dtype:", df['notice_serial'].dtype, "样例:", df['notice_serial'].head(3).tolist())
print("notice_date 样例:", df['notice_date'].head(3).tolist())

batch_map = {datetime(2026,4,9).date():1, datetime(2026,5,15).date():2,
             datetime(2026,6,12).date():3, datetime(2026,7,10).date():4,
             datetime(2026,7,30).date():5, datetime(2026,11,5).date():6}
df['batch'] = df['notice_date'].map(batch_map)
print("batch 分布:", df['batch'].value_counts(dropna=False).sort_index().to_dict())

def categorize(s):
    s = str(s)
    if s.startswith('Not Published'): return 'not_published'
    if s == 'Retracted': return 'retracted'
    if s == 'Not Retracted': return 'not_retracted'
    return 'other'
df['status_cat'] = df['status'].apply(categorize)

# 出版商分层（先加到 df，再切 published）
def publisher(doi):
    if pd.isna(doi): return 'no_doi'
    doi = str(doi)
    m = {'/10.1016/':'Elsevier','/10.1111/':'Wiley','/10.1002/':'Wiley',
         '/10.1186/':'BMC/Springer','/10.1007/':'Springer','/10.1080/':'Taylor&Francis',
         '/10.1155/':'Hindawi(Wiley)','/10.3389/':'Frontiers','/10.1371/':'PLOS',
         '/10.2174/':'Bentham','/10.18632/':'ImpactJournals','/10.1515/':'DeGruyter',
         '/10.1166/':'ASP','/10.31083/':'IMR','/10.18388/':'ActaBiochimPol',
         '/10.1536/':'IntHeartJ','/10.4149/':'AEPress','/10.3803/':'EnM',
         '/10.55782/':'ActaNeurobiol','/10.20945/':'AEM','/10.46497/':'ArchRheumatol',
         '/10.5603/':'ViaMedica','/10.2131/':'JpnToxicol','/10.4196/':'KJPP',
         '/10.3727/':'Cognizant','/10.1177/':'SAGE','/10.5213/':'KAMJE',
         '/10.1097/':'LWW','/10.1093/':'OUP'}
    for k,v in m.items():
        if k in doi: return v
    return 'other'
df['publisher'] = df['doi'].apply(publisher)

print("\n=== 批次 × 状态 ===")
print(pd.crosstab(df['batch'], df['status_cat'], margins=True).to_string())

published = df[df['status_cat'].isin(['retracted','not_retracted'])]
retracted  = df[df['status_cat']=='retracted']
print("\n=== 撤稿转化率 ===")
print(f"已发表 {len(published)} / 已撤稿 {len(retracted)} / 未撤稿 {len(published)-len(retracted)} / 转化率 {len(retracted)/len(published)*100:.1f}%")

rd = retracted.copy()
rd['pub'] = pd.to_numeric(rd['pub_year'], errors='coerce')
rd['ret'] = pd.to_numeric(rd['retract_year'], errors='coerce')
rd['lag'] = rd['ret'] - rd['pub']
print(f"撤稿时滞(年): 中位 {rd['lag'].median()}  IQR {rd['lag'].quantile(.25)}-{rd['lag'].quantile(.75)}  范围 {rd['lag'].min()}-{rd['lag'].max()}")

print("\n=== 出版商 × 撤稿状态（仅已发表）===")
pt = pd.crosstab(published['publisher'], published['status_cat'])
pt['total'] = pt.sum(axis=1)
pt['retract_rate_%'] = (pt.get('retracted',0)/pt['total']*100).round(1)
print(pt.sort_values('total', ascending=False).to_string())

print("\n=== 各批撤稿转化率 ===")
for b in sorted(df['batch'].dropna().unique()):
    sub = df[df['batch']==b]
    p = sub[sub['status_cat'].isin(['retracted','not_retracted'])]
    r = sub[sub['status_cat']=='retracted']
    print(f"批{b}(n={len(sub)}): 已发表{len(p)} 撤稿{len(r)} 转化率{len(r)/len(p)*100:.0f}%" if len(p) else f"批{b}(n={len(sub)}): 无已发表")

df.to_csv(OUT+'nhc_paper_mill_clean.csv', index=False)
print(f"\n已保存 → {OUT}nhc_paper_mill_clean.csv")
