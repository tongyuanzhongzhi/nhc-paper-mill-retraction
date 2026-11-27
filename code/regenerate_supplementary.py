#!/opt/homebrew/bin/python3
# -*- coding: utf-8 -*-
"""重新生成 S1（+notice_url +original_doi 列）与 S2（ane 升级 exact + original_doi 列）。"""
import pandas as pd, numpy as np, os

BASE = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/'
SUPP = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/投稿包/补充材料/'
TICE = '10.1016/j.tice.2023.102029'

ae = pd.read_csv(BASE + '结果/analysis_enriched.csv')
def nd(x): return str(x).replace('https://doi.org/','').strip().lower()
ae['_doi'] = ae['doi'].apply(nd)

# 原文 DOI 映射（确保 original_doi 列正确）
orig_map = {
 '10.1007/s10565-026-10231-x': '10.1007/s10565-021-09665-2',
 '10.55782/ane-2025-2719': '10.55782/ane-2022-030',
}
if 'original_doi' not in ae.columns:
    ae['original_doi'] = ''
ae['original_doi'] = ae['_doi'].apply(lambda d: orig_map.get(d, ae.loc[ae['_doi']==d,'original_doi'].iloc[0] if d in ae['_doi'].values else ''))

batch_date = {1:'2026-04-09',2:'2026-05-15',3:'2026-06-12',4:'2026-07-10',5:'2026-07-30',6:'2026-11-05'}
status_label = {'retracted':'Retracted','not_retracted':'Not retracted','not_published':'Not published','other':'Other'}

# === S1（+ notice_url + original_doi）===
s1 = pd.DataFrame({
    'record_no': range(1, len(ae)+1),
    'title': ae['title'],
    'batch': ae['batch'].map({1:'1 (9 Apr)',2:'2 (15 May)',3:'3 (12 Jun)',4:'4 (10 Jul)',5:'5 (30 Jul)',6:'6 (5 Nov)'}),
    'notice_date': ae['batch'].map(batch_date),
    'notice_url': ae['notice_url'],
    'status': ae['status_cat'].map(status_label),
    'publication_year': ae['pub_year'],
    'retraction_year': ae['retract_year'],
    'doi': ae['doi'],
    'original_doi': ae['original_doi'],
    'publisher': ae['publisher'],
    'journal': ae['journal'],
    'citations': ae.apply(lambda r: '' if r['status_cat']=='not_published' else r['citations'], axis=1),
    'subspecialty': ae['subspecialty'],
})
s1.loc[s1['status']=='Not published', ['doi','publisher','journal']] = ''
s1.to_csv(SUPP + 'S1_full_records.csv', index=False, encoding='utf-8-sig')
s1.to_excel(SUPP + 'S1_full_records.xlsx', index=False)
print(f"S1 已重新生成（含 notice_url + original_doi 列）：{len(s1)} 条")

# === S2（ane 升级 exact 2025-07-31 + original_doi）===
retraction_sources = {
 "10.1371/journal.pone.0293447":            {"date": "2025-08-12", "src": "Retraction Watch"},
 "10.1016/j.archoralbio.2020.104814":       {"date": "2026 (year only)", "src": "Year-precision (in-place retraction)"},
 "10.1016/j.archoralbio.2019.104630":       {"date": "2026 (year only)", "src": "Year-precision (in-place retraction)"},
 "10.55782/ane-2025-2719":                  {"date": "2025-07-31", "src": "Crossref (retraction notice)"},  # ane 升级 exact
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
 TICE:                                       {"date": "unknown (in-place retraction)", "src": "Crossref (in-place retraction, date not recoverable)"},
}
retraction_sources = {nd(k): v for k, v in retraction_sources.items()}

ret = ae[ae['status_cat']=='retracted'].copy()
rows = []
for _, r in ret.iterrows():
    info = retraction_sources.get(r['_doi'], {"date": "", "src": "Unknown"})
    tlabel = {'pre-notice':'Pre-notice','post-notice':'Post-notice','indeterminate':'Indeterminate'}[r['temporal']]
    rows.append({
        'doi': r['doi'], 'original_doi': r['original_doi'], 'title': r['title'], 'publisher': r['publisher'],
        'batch': int(r['batch']), 'notice_date': batch_date[int(r['batch'])],
        'publication_year': int(float(r['pub_year'])) if pd.notna(r['pub_year']) else None,
        'retraction_year': int(float(r['retract_year'])) if pd.notna(r['retract_year']) else None,
        'retraction_date_reported': info['date'], 'date_source': info['src'],
        'lag_years': r['lag_year'], 'temporal_relation_to_notice': tlabel,
    })
s2 = pd.DataFrame(rows).sort_values(['batch','publication_year'])
s2.to_csv(SUPP + 'S2_retraction_dates.csv', index=False, encoding='utf-8-sig')
s2.to_excel(SUPP + 'S2_retraction_dates.xlsx', index=False)

md = s2[['doi','original_doi','publisher','batch','retraction_date_reported','date_source','temporal_relation_to_notice','lag_years']].to_markdown(index=False)
with open(SUPP + 'S2_retraction_dates.md', 'w') as f:
    f.write("# Supplementary Table S2. Retraction-date source and temporality (17 retracted articles)\n\n")
    f.write(md)
    f.write("\n\nAbbreviations: RW = Retraction Watch database; CR = Crossref. "
            "\"Year-precision\" denotes retractions for which the publisher signals retraction "
            "(e.g., a \"RETRACTED:\" title prefix) but no exact public retraction date is available. "
            "original_doi is the original article; where the source-dataset DOI pointed to the retraction notice, "
            "both DOIs are listed.\n")
print(f"S2 已重新生成（ane 升级 exact + original_doi 列）：{len(s2)} 篇")
print(s2['temporal_relation_to_notice'].value_counts().to_dict())
