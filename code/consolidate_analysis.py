#!/opt/homebrew/bin/python3
# -*- coding: utf-8 -*-
"""整合分析：合并元数据 + 撤稿日期 + 学科分类，输出核心统计量。
结果：结果/analysis_enriched.csv
"""
import pandas as pd, numpy as np

BASE = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/'
clean = pd.read_csv(BASE + '结果/nhc_paper_mill_clean.csv')
meta = pd.read_csv(BASE + '结果/doi_metadata.csv')
cv = pd.read_csv(BASE + '结果/crossref_verification.csv')

# ---- 撤稿日期（精确到日来自 RW/Crossref，年份级用 mid-year 约定并标注 precision）----
# 值格式 (y, m, d, precision)  precision: exact / year
retraction_dates = {
 "10.1371/journal.pone.0293447":              (2025, 8, 12, 'exact'),
 "10.1016/j.archoralbio.2020.104814":         (2026, 6, 15, 'year'),   # 就地撤稿，日不可得
 "10.1016/j.archoralbio.2019.104630":         (2026, 6, 15, 'year'),   # 就地撤稿，日不可得
 "10.55782/ane-2025-2719":                    (2025, 6, 15, 'year'),
 "10.2174/0109298673333784240819063118":      (2025, 6, 15, 'year'),
 "10.1007/s10565-026-10231-x":                (2026, 7, 30, 'exact'),  # 撤稿通知日期
 "10.1536/ihj.22-283":                        (2025, 6, 15, 'year'),
 "10.2131/jts.46.477":                        (2025, 7, 1,  'exact'),
 "10.4196/kjpp.2023.27.2.167":                (2025, 6, 15, 'year'),
 "10.1155/2023/4256116":                      (2025, 6, 15, 'year'),
 "10.1007/s10147-022-02122-y":                (2026, 8, 10, 'exact'),
 "10.1155/2021/9931885":                      (2024, 1, 9,  'exact'),
 "10.1155/2021/9924549":                      (2024, 1, 9,  'exact'),
 "10.3727/096504017X14878536973557":          (2024, 6, 15, 'year'),
 "10.1016/j.heliyon.2024.e27079":             (2025, 10, 3, 'exact'),
 "10.1155/2022/2199262":                      (2024, 1, 24, 'exact'),
}

def normdoi(x):
    return str(x).replace('https://doi.org/', '').strip().lower()

clean['_doi'] = clean['doi'].apply(normdoi)
meta['_doi'] = meta['doi'].apply(normdoi)
cv['_doi'] = cv['doi'].apply(normdoi)

df = clean.merge(meta.drop(columns=['doi','batch','publisher','zenodo_status'], errors='ignore'),
                 on='_doi', how='left', suffixes=('','_meta'))

# 补撤稿日期
def rd_tuple(row):
    if row['status_cat'] != 'retracted':
        return None
    t = retraction_dates.get(row['_doi'])
    if t is None:
        y = row['retract_year']
        y = int(float(y)) if pd.notna(y) else None
        return (y, 6, 15, 'year') if y else None
    return t
df['retract_y'] = df.apply(lambda r: rd_tuple(r)[0] if rd_tuple(r) else None, axis=1)
df['retract_m'] = df.apply(lambda r: rd_tuple(r)[1] if rd_tuple(r) else None, axis=1)
df['retract_d'] = df.apply(lambda r: rd_tuple(r)[2] if rd_tuple(r) else None, axis=1)
df['retract_precision'] = df.apply(lambda r: rd_tuple(r)[3] if rd_tuple(r) else None, axis=1)

# 发表日期转 (y,m,d)
def pub_tuple(row):
    v = row.get('pub_date')
    if pd.isna(v):
        return None
    s = str(v).strip('()').replace(' ', '')
    parts = s.split(',')
    y = int(float(parts[0])); m = int(float(parts[1])) if len(parts)>1 else 6; d = int(float(parts[2])) if len(parts)>2 else 15
    return (y, m, d)
df['pub_y'] = df.apply(lambda r: pub_tuple(r)[0] if pub_tuple(r) else None, axis=1)
df['pub_m'] = df.apply(lambda r: pub_tuple(r)[1] if pub_tuple(r) else None, axis=1)

# ---- 通报前后判定（用通报日期 2026-xx-xx vs 撤稿日期）----
import datetime
notice_dates = {1:'2026-04-09',2:'2026-05-15',3:'2026-06-12',4:'2026-07-10',5:'2026-07-30',6:'2026-11-05'}
def temporal(row):
    if row['status_cat'] != 'retracted':
        return None
    ry, rm, rd, prec = rd_tuple(row)
    if ry < 2026:
        return 'pre-notice'
    if ry > 2026:
        return 'post-notice'
    # ry == 2026
    nd = notice_dates[int(row['batch'])]
    notice_dt = datetime.date(2026, *[int(x) for x in nd.split('-')[1:]])
    if prec == 'year':
        return 'indeterminate'
    retract_dt = datetime.date(ry, rm, rd)
    return 'pre-notice' if retract_dt < notice_dt else 'post-notice'
df['temporal'] = df.apply(temporal, axis=1)

# ---- 学科分类（标题关键词）----
def subspecialty(title):
    t = str(title).lower()
    if any(k in t for k in ['osteosarcoma','osteogenic','chondrocyte','osteoarthritis','periodontal','bone','femoral','facet joint','cartilage','osteonecrosis','dental pulp','periodontitis','skeletal']):
        return 'Orthopedics/Dental'
    if any(k in t for k in ['myocardial','cardiomyocyte','cardiac','heart','atherosclerosis','aneurysm','vascular','ischemia-reperfusion','restenosis','coronary','aortic']):
        return 'Cardiovascular'
    if any(k in t for k in ['cancer','carcinoma','tumor','tumour','melanoma','glioma','leukemia','leukaemia','osteosarcoma','glioblastoma','hepatocellular','colorectal','lung','breast','gastric','ovarian','cervical','cholangiocarcinoma','esophageal','gallbladder','laryngeal','pancreatic','sarcoma','oncogene','metastasis','neoplasm']):
        return 'Oncology'
    if any(k in t for k in ['diabetic','diabetes','glucose','insulin','obesity','metabolic','nonalcoholic','fatty liver','nafld']):
        return 'Endocrinology/Metabolism'
    if any(k in t for k in ['neuron','neuropathic','cognitive','brain','spinal cord','glioma','neuroinflammation','alzheimer','ischemic stroke','neuroprotective','glioblastoma','cerebral']):
        return 'Neurology'
    if any(k in t for k in ['renal','kidney','nephropathy','urologic','prostate','lupus nephritis']):
        return 'Renal/Urology'
    if any(k in t for k in ['trophoblast','preeclampsia','polycystic ovary','ovarian reserve','endometriosis','placenta','reproductive','cervical cancer','cervical']):
        return 'Reproductive/Gynecology'
    if any(k in t for k in ['hepatic','liver','hepatitis','cirrhosis','gallbladder']):
        return 'Gastroenterology/Hepatology'
    if any(k in t for k in ['pulmonary','lung','bronchopulmonary','asthma','copd','respiratory','airway']):
        return 'Respiratory'
    if any(k in t for k in ['inflammation','macrophage','immune','immun','inflammasome','cytokine','t cell','b cell']):
        return 'Immunology/Inflammation'
    return 'Basic/Molecular Biology'
df['subspecialty'] = df['title'].apply(subspecialty)

# ---- 引用数合并（OpenAlex 优先，Crossref 兜底）----
def citation_count(row):
    oa = row.get('openalex_citations'); cr = row.get('crossref_citations')
    oa = oa if pd.notna(oa) else None
    cr = cr if pd.notna(cr) else None
    if oa is not None and oa >= 0:
        return int(oa)
    if cr is not None and cr >= 0:
        return int(cr)
    return 0
df['citations'] = df.apply(citation_count, axis=1)

# ---- 时滞（年）----
def lag_years(row):
    if row['status_cat'] != 'retracted':
        return None
    p = pub_tuple(row); t = rd_tuple(row)
    if not p or not t:
        return None
    from datetime import date
    d0 = date(p[0], p[1], p[2]); d1 = date(t[0], t[1], t[2])
    return round((d1 - d0).days / 365.25, 2)
df['lag_years'] = df.apply(lag_years, axis=1)

df.to_csv(BASE + '结果/analysis_enriched.csv', index=False)

# ============ 核心统计 ============
pub = df[df['status_cat'].isin(['retracted','not_retracted'])].copy()
ret = df[df['status_cat']=='retracted'].copy()
print("="*60)
print(f"总记录 {len(df)} | 已发表 {len(pub)} | 撤稿 {len(ret)} | 未撤稿 {len(pub)-len(ret)} | 未发表 {len(df)-len(pub)}")
print(f"撤稿转化率 {len(ret)/len(pub)*100:.1f}%")
print(f"中位时滞 {ret['lag_years'].median():.1f} 年 (IQR {ret['lag_years'].quantile(.25):.1f}–{ret['lag_years'].quantile(.75):.1f}; 范围 {ret['lag_years'].min():.1f}–{ret['lag_years'].max():.1f})")
print("\n=== 通报前后时序 ===")
print(ret['temporal'].value_counts(dropna=False).to_string())
print("\n=== 各撤稿文章时序明细 ===")
print(ret[['title','publisher','batch','pub_y','retract_y','retract_precision','temporal','lag_years']].to_string(index=False))
print("\n=== 引用负担 ===")
print(f"未撤稿 {len(pub)-len(ret)} 篇累计被引 {df[df['status_cat']=='not_retracted']['citations'].sum()} 次")
print(f"撤稿 {len(ret)} 篇累计被引 {ret['citations'].sum()} 次")
print(f"全部已发表 86 篇累计被引 {pub['citations'].sum()} 次")
print(f"未撤稿论文被引中位数 {df[df['status_cat']=='not_retracted']['citations'].median()}，最高 {df[df['status_cat']=='not_retracted']['citations'].max()}")
print("\n=== 学科分布（已发表 86 篇）===")
print(pub['subspecialty'].value_counts().to_string())
print("\n=== 学科 × 撤稿 ===")
print(pd.crosstab(pub['subspecialty'], pub['status_cat']).to_string())
print("\n=== 出版商转化率（含引用负担）===")
pt = pub.groupby('publisher').agg(
    total=('status_cat','size'),
    retracted=('status_cat', lambda s:(s=='retracted').sum()),
)
pt['rate'] = pt['retracted']/pt['total']*100
# 引用负担单独算
ub = pub[pub['status_cat']=='not_retracted'].groupby('publisher')['citations'].agg(['sum','count'])
pt = pt.join(ub.rename(columns={'sum':'unretracted_citations','count':'unretracted_n'}))
print(pt.sort_values('total', ascending=False).round(1).to_string())

print("\n=== 敏感性：早期批次(1-4) vs 全批次 ===")
for label, sub in [('批次1-4', pub[pub['batch'].isin([1,2,3,4])]), ('全批次', pub)]:
    r = (sub['status_cat']=='retracted').sum()
    print(f"{label}: 已发表 {len(sub)}, 撤稿 {r}, 转化率 {r/len(sub)*100:.1f}%")
EOF