#!/opt/homebrew/bin/python3
# -*- coding: utf-8 -*-
"""生成补充材料 S1（94 条全记录表）与 S2（16 篇撤稿日期来源表）。
输出：结果/补充材料/S1_full_records.{xlsx,csv}、S2_retraction_dates.{xlsx,csv,md}
"""
import pandas as pd
import os

BASE = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/'
OUT = BASE + '结果/补充材料/'
os.makedirs(OUT, exist_ok=True)

df = pd.read_csv(BASE + '结果/analysis_enriched.csv')

# ---------- 撤稿日期来源（16 篇，逐篇追溯）----------
# 来源：RW=Retraction Watch 数据库；CR=Crossref 撤稿通知；YP=年份级（就地撤稿，公开元数据无精确日期）
retraction_sources = {
 "10.1371/journal.pone.0293447":            {"date": "2025-08-12", "src": "Retraction Watch"},
 "10.1016/j.archoralbio.2020.104814":       {"date": "2026 (year only)", "src": "Year-precision (in-place retraction)"},
 "10.1016/j.archoralbio.2019.104630":       {"date": "2026 (year only)", "src": "Year-precision (in-place retraction)"},
 "10.55782/ane-2025-2719":                  {"date": "2025 (year only)", "src": "Year-precision"},
 "10.2174/0109298673333784240819063118":    {"date": "2025 (year only)", "src": "Year-precision"},
 "10.1007/s10565-026-10231-x":              {"date": "2026-07-30", "src": "Crossref (retraction note)"},
 "10.1536/ihj.22-283":                      {"date": "2025 (year only)", "src": "Year-precision"},
 "10.2131/jts.46.477":                      {"date": "2025-07-01", "src": "Retraction Watch"},
 "10.4196/kjpp.2023.27.2.167":              {"date": "2025 (year only)", "src": "Year-precision"},
 "10.1155/2023/4256116":                    {"date": "2025 (year only)", "src": "Year-precision"},
 "10.1007/s10147-022-02122-y":              {"date": "2026-08-10", "src": "Retraction Watch"},
 "10.1155/2021/9931885":                    {"date": "2024-01-09", "src": "Retraction Watch + Crossref"},
 "10.1155/2021/9924549":                    {"date": "2024-01-09", "src": "Retraction Watch + Crossref"},
 "10.3727/096504017X14878536973557":        {"date": "2024 (year only)", "src": "Crossref (retraction notice, year-level)"},
 "10.1016/j.heliyon.2024.e27079":           {"date": "2025-10-03", "src": "Retraction Watch"},
 "10.1155/2022/2199262":                    {"date": "2024-01-24", "src": "Retraction Watch"},
}

def normdoi(x): return str(x).replace('https://doi.org/','').strip().lower()
df['_doi'] = df['doi'].apply(normdoi)

# 规范化撤稿来源字典的键（DOI 大小写不敏感）
retraction_sources = {normdoi(k): v for k, v in retraction_sources.items()}

# ---------- S1：94 条全记录表 ----------
batch_date = {1:'2026-04-09',2:'2026-05-15',3:'2026-06-12',4:'2026-07-10',5:'2026-07-30',6:'2026-11-05'}
status_label = {'retracted':'Retracted','not_retracted':'Not retracted','not_published':'Not published','other':'Other'}

s1 = pd.DataFrame({
    'record_no': range(1, len(df)+1),
    'title': df['title'],
    'batch': df['batch'].map({1:'1 (9 Apr)',2:'2 (15 May)',3:'3 (12 Jun)',4:'4 (10 Jul)',5:'5 (30 Jul)',6:'6 (5 Nov)'}),
    'notice_date': df['batch'].map(batch_date),
    'status': df['status_cat'].map(status_label),
    'publication_year': df['pub_year'],
    'retraction_year': df['retract_year'],
    'doi': df['doi'],
    'publisher': df['publisher'],
    'journal': df['journal'],
    'citations': df.apply(lambda r: '' if r['status_cat']=='not_published' else r['citations'], axis=1),
    'subspecialty': df['subspecialty'],
})
# 未发表的 DOI/期刊/出版商留空（源数据本就无）
s1.loc[s1['status']=='Not published', ['doi','publisher','journal']] = ''
s1.to_csv(OUT + 'S1_full_records.csv', index=False, encoding='utf-8-sig')
s1.to_excel(OUT + 'S1_full_records.xlsx', index=False)
print(f"S1 已生成：{len(s1)} 条")

# ---------- S2：16 篇撤稿日期来源表 ----------
ret = df[df['status_cat']=='retracted'].copy()
rows = []
for _, r in ret.iterrows():
    info = retraction_sources.get(r['_doi'], {"date": "", "src": "Unknown"})
    # 通报前后
    temporal = r['temporal']
    tlabel = {'pre-notice':'Pre-notice','post-notice':'Post-notice','indeterminate':'Indeterminate'}[temporal]
    rows.append({
        'doi': r['doi'],
        'title': r['title'],
        'publisher': r['publisher'],
        'batch': int(r['batch']),
        'notice_date': batch_date[int(r['batch'])],
        'publication_year': int(float(r['pub_year'])),
        'retraction_year': int(float(r['retract_year'])),
        'retraction_date_reported': info['date'],
        'date_source': info['src'],
        'lag_years': r['lag_year'],
        'temporal_relation_to_notice': tlabel,
    })
s2 = pd.DataFrame(rows)
s2 = s2.sort_values(['batch','publication_year'])
s2.to_csv(OUT + 'S2_retraction_dates.csv', index=False, encoding='utf-8-sig')
s2.to_excel(OUT + 'S2_retraction_dates.xlsx', index=False)

# Markdown 版（便于直接贴进补充材料附录）
md = s2[['doi','publisher','batch','retraction_date_reported','date_source','temporal_relation_to_notice','lag_years']].to_markdown(index=False)
with open(OUT + 'S2_retraction_dates.md', 'w') as f:
    f.write("# Supplementary Table S2. Retraction-date source and temporality (16 retracted articles)\n\n")
    f.write(md)
    f.write("\n\nAbbreviations: RW = Retraction Watch database; CR = Crossref. "
            "\"Year-precision\" denotes retractions for which the publisher signals retraction "
            "(e.g., a \"RETRACTED:\" title prefix) but no exact public retraction date is available.\n")
print(f"S2 已生成：{len(s2)} 篇")

# 汇总来源分布
print("\n=== S2 来源分布 ===")
print(s2['date_source'].value_counts().to_string())
print("\n=== 时序分布 ===")
print(s2['temporal_relation_to_notice'].value_counts().to_string())
