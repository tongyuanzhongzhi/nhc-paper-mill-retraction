#!/opt/homebrew/bin/python3
# -*- coding: utf-8 -*-
"""最终分析 v3：修正日期 + 循证污染（综述/SR/MA 引用）检查。
输出：结果/analysis_enriched.csv + 结果/citation_contamination.csv
"""
import pandas as pd, numpy as np, json, urllib.request, urllib.parse, time, os, datetime

BASE = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/'
UA = 'ResearchIntegrityAudit/1.0 (mailto:tongyuanzhongzhi@outlook.com)'

def get(url, t=30):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=t) as r:
        return json.load(r)

clean = pd.read_csv(BASE + '结果/nhc_paper_mill_clean.csv')
meta = pd.read_csv(BASE + '结果/doi_metadata.csv')

def normdoi(x): return str(x).replace('https://doi.org/','').strip().lower()
clean['_doi'] = clean['doi'].apply(normdoi)
meta['_doi'] = meta['doi'].apply(normdoi)
df = clean.merge(meta.drop(columns=['doi','batch','publisher','zenodo_status','title','retract_year_zenodo'], errors='ignore'),
                 on='_doi', how='left')

# ---- 撤稿日期（精确优先，年份级用约定）----
retraction_dates = {
 "10.1371/journal.pone.0293447":             (2025, 8, 12, 'exact'),
 "10.1016/j.archoralbio.2020.104814":        (2026, 6, 15, 'year'),
 "10.1016/j.archoralbio.2019.104630":        (2026, 6, 15, 'year'),
 "10.55782/ane-2025-2719":                   (2025, 12, 15, 'year'),
 "10.2174/0109298673333784240819063118":     (2025, 6, 15, 'year'),
 "10.1007/s10565-026-10231-x":               (2026, 7, 30, 'exact'),
 "10.1536/ihj.22-283":                       (2025, 6, 15, 'year'),
 "10.2131/jts.46.477":                       (2025, 7, 1,  'exact'),
 "10.4196/kjpp.2023.27.2.167":               (2025, 6, 15, 'year'),
 "10.1155/2023/4256116":                     (2025, 6, 15, 'year'),
 "10.1007/s10147-022-02122-y":               (2026, 8, 10, 'exact'),
 "10.1155/2021/9931885":                     (2024, 1, 9,  'exact'),
 "10.1155/2021/9924549":                     (2024, 1, 9,  'exact'),
 "10.3727/096504017X14878536973557":         (2024, 6, 15, 'year'),
 "10.1016/j.heliyon.2024.e27079":            (2025, 10, 3, 'exact'),
 "10.1155/2022/2199262":                     (2024, 1, 24, 'exact'),
}
def rd_tuple(row):
    if row['status_cat'] != 'retracted': return None
    t = retraction_dates.get(row['_doi'])
    if t: return t
    y = row['retract_year']
    return (int(float(y)), 6, 15, 'year') if pd.notna(y) else None

df['retract_precision'] = df.apply(lambda r: rd_tuple(r)[3] if rd_tuple(r) else None, axis=1)

# ---- 发表日期：用源数据 pub_year（可靠），不信任 Crossref 对"撤稿通知"的日期 ----
# 仅对 s10565 特殊情况：源数据 pub_year=2023 已是正确值，Crossref 抓到的是撤稿通知日期 2026，需忽略
df['pub_y'] = pd.to_numeric(df['pub_year'], errors='coerce')
df['pub_m'] = 6

# ---- 年份级时滞（retract_year - pub_year，主结果）----
df['lag_year'] = df.apply(lambda r: (int(float(r['retract_year'])) - int(float(r['pub_year'])))
                          if r['status_cat']=='retracted' and pd.notna(r['retract_year']) and pd.notna(r['pub_year']) else None, axis=1)

# ---- 通报前后时序 ----
notice_dates = {1:'2026-04-09',2:'2026-05-15',3:'2026-06-12',4:'2026-07-10',5:'2026-07-30',6:'2026-11-05'}
def temporal(row):
    if row['status_cat'] != 'retracted': return None
    t = rd_tuple(row); ry = t[0]
    if ry < 2026: return 'pre-notice'
    if ry > 2026: return 'post-notice'
    if t[3] == 'year': return 'indeterminate'
    nd = notice_dates[int(row['batch'])]
    notice_dt = datetime.date(2026, int(nd[5:7]), int(nd[8:10]))
    retract_dt = datetime.date(t[0], t[1], t[2])
    return 'pre-notice' if retract_dt < notice_dt else 'post-notice'
df['temporal'] = df.apply(temporal, axis=1)

# ---- 学科分类 ----
def subspecialty(title):
    t = str(title).lower()
    if any(k in t for k in ['osteosarcoma','osteogenic','chondrocyte','osteoarthritis','periodontal','bone','femoral','facet joint','cartilage','osteonecrosis','dental pulp','periodontitis','skeletal']): return 'Orthopedics/Dental'
    if any(k in t for k in ['myocardial','cardiomyocyte','cardiac','heart','atherosclerosis','aneurysm','vascular','ischemia-reperfusion','restenosis','coronary','aortic']): return 'Cardiovascular'
    if any(k in t for k in ['cancer','carcinoma','tumor','tumour','melanoma','glioma','leukemia','leukaemia','glioblastoma','hepatocellular','colorectal','lung','breast','gastric','ovarian','cervical','cholangiocarcinoma','esophageal','gallbladder','laryngeal','pancreatic','sarcoma','oncogene','metastasis','neoplasm']): return 'Oncology'
    if any(k in t for k in ['diabetic','diabetes','glucose','insulin','obesity','metabolic','nonalcoholic','fatty liver','nafld']): return 'Endocrinology/Metabolism'
    if any(k in t for k in ['neuron','neuropathic','cognitive','brain','spinal cord','neuroinflammation','alzheimer','ischemic stroke','neuroprotective','cerebral']): return 'Neurology'
    if any(k in t for k in ['renal','kidney','nephropathy','urologic','prostate','lupus nephritis']): return 'Renal/Urology'
    if any(k in t for k in ['trophoblast','preeclampsia','polycystic ovary','ovarian reserve','endometriosis','placenta','reproductive']): return 'Reproductive/Gynecology'
    if any(k in t for k in ['hepatic','liver','hepatitis','cirrhosis','gallbladder']): return 'Gastroenterology/Hepatology'
    if any(k in t for k in ['pulmonary','bronchopulmonary','asthma','copd','respiratory','airway']): return 'Respiratory'
    if any(k in t for k in ['inflammation','macrophage','immune','immun','inflammasome','cytokine','t cell','b cell']): return 'Immunology/Inflammation'
    return 'Basic/Molecular Biology'
df['subspecialty'] = df['title'].apply(subspecialty)

# ---- 引用数 ----
def ccount(row):
    oa = row.get('openalex_citations'); cr = row.get('crossref_citations')
    oa = oa if pd.notna(oa) else None; cr = cr if pd.notna(cr) else None
    if oa is not None and oa >= 0: return int(oa)
    if cr is not None and cr >= 0: return int(cr)
    return 0
df['citations'] = df.apply(ccount, axis=1)

df.to_csv(BASE + '结果/analysis_enriched.csv', index=False)

# ============ 循证污染：综述/SR/MA 引用检查 ============
pub = df[df['status_cat'].isin(['retracted','not_retracted'])].copy()
cc_file = BASE + '结果/citation_contamination.csv'
done = {}
if os.path.exists(cc_file):
    for line in open(cc_file):
        try:
            o = json.loads(line); done[o['doi']] = o
        except Exception: pass
print(f"循证污染检查：已 {len(done)}/{len(pub)}，", flush=True)

rows = []
for i, r in pub.iterrows():
    doi = r['_doi']
    if doi in done:
        rows.append(done[doi]); continue
    rec = {'doi': doi, 'status': r['status_cat'], 'cited_by_count': r['citations'],
           'n_review_citing': 0, 'n_srma_citing': 0, 'srma_titles': []}
    try:
        w = get(f"https://api.openalex.org/works/doi:{doi}")
        cbu = w.get('cited_by_api_url')
        if cbu:
            # 综述引用（filter 用逗号追加，不能用 &filter=）
            rv = get(cbu + ",type:review&per-page=200&select=title")
            reviews = rv.get('results', [])
            rec['n_review_citing'] = rv.get('meta', {}).get('count', len(reviews))
            # SR/MA：在综述标题里本地检索
            srma = [x.get('title') for x in reviews
                    if x.get('title') and any(k in x['title'].lower()
                    for k in ['systematic review','meta-analysis','meta analysis','metaanalysis'])]
            rec['n_srma_citing'] = len(srma)
            rec['srma_titles'] = sorted(set(srma))[:5]
    except Exception as e:
        rec['error'] = f'{type(e).__name__}'
    rows.append(rec)
    with open(cc_file, 'a') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    if (i+1) % 15 == 0:
        print(f"  进度 {i+1}/{len(pub)}", flush=True)
    time.sleep(0.3)

cc = pd.DataFrame(rows)
cc.to_csv(BASE + '结果/citation_contamination.csv', index=False)

print("\n=== 循证污染结果 ===")
for st, lab in [('not_retracted','未撤稿'), ('retracted','已撤稿')]:
    s = cc[cc['status']==st]
    print(f"{lab} {len(s)} 篇：被综述引用 ≥1 的 {int((s['n_review_citing']>0).sum())} 篇；被 SR/MA 引用 ≥1 的 {int((s['n_srma_citing']>0).sum())} 篇")
print(f"未撤稿论文累计被引 {int(cc[cc['status']=='not_retracted']['cited_by_count'].sum())} 次")
print(f"未撤稿中被综述引用的论文，其累计被引 {int(cc[(cc['status']=='not_retracted') & (cc['n_review_citing']>0)]['cited_by_count'].sum())} 次")

print("\n=== 未撤稿中被 SR/MA 引用的明细 ===")
sr = cc[(cc['status']=='not_retracted') & (cc['n_srma_citing']>0)]
for _, x in sr.iterrows():
    print(f"  {x['doi'][:40]:42} 被引{x['cited_by_count']:4d}  综述{x['n_review_citing']:3d}  SR/MA={x['n_srma_citing']}")
