#!/opt/homebrew/bin/python3
# -*- coding: utf-8 -*-
"""审稿修正：tice 漏算撤稿修正 + subspecialty 分类修正 + 重新生成 S1/S2。
1. tice.2023.102029: not_retracted → retracted（Crossref RETRACTED: 就地撤稿）
2. subspecialty 修正（record 17 风湿、25 心肌、49 卵巢储备）
3. 重生成 analysis_enriched.csv / citation_contamination.csv / S1 / S2
"""
import pandas as pd, numpy as np, os

BASE = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/'
OUT = BASE + '结果/'
SUPP = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/投稿包/补充材料/'

TICE = '10.1016/j.tice.2023.102029'

# ============ 1. 修正 subspecialty（精确关键词 + 心血管前置）============
def subspecialty_v2(title):
    t = str(title).lower()
    if any(k in t for k in ['myocardial','cardiomyocyte','cardiac','cardio','heart','atherosclerosis','aneurysm','vascular','ischemia','ischaemia','reperfusion','restenosis','coronary','aortic','myocardium','infarct','cardiotoxicity','doxorubicin-induced myocardial']):
        return 'Cardiovascular'
    if any(k in t for k in ['osteosarcoma','osteogenic','osteoblast','osteoclast','chondrocyte','osteoarthritis','periodontal','periodontitis','dental','dentin','femoral','facet joint','cartilage','osteonecrosis','skeletal','tendon','fracture','orthopedic','ligament','intervertebral','nucleus pulposus','bone defect','bone regeneration','bone marrow stromal','osteoporosis','rheumatoid','osteoinductive']):
        return 'Orthopedics/Dental'
    if any(k in t for k in ['cancer','carcinoma','tumor','tumour','melanoma','glioma','leukemia','leukaemia','glioblastoma','hepatocellular','colorectal','lung cancer','breast cancer','gastric cancer','ovarian cancer','ovarian tumor','ovarian carcinoma','cervical cancer','cholangiocarcinoma','esophageal','gallbladder','laryngeal','pancreatic','sarcoma','oncogene','metastasis','neoplasm','lymphoma','myeloma','adenocarcinoma','squamous cell','carcinogenesis']):
        return 'Oncology'
    if any(k in t for k in ['trophoblast','preeclampsia','polycystic ovary','ovarian reserve','ovarian function','ovarian','endometriosis','placenta','reproductive','endometrial','oocyte','follicle','granulosa','cervical','uterus','uterine','sperm','testicular']):
        return 'Reproductive/Gynecology'
    if any(k in t for k in ['diabetic','diabetes','glucose','insulin','obesity','metabolic','nonalcoholic','fatty liver','nafld','thyroid','hormone']):
        return 'Endocrinology/Metabolism'
    if any(k in t for k in ['neuron','neuropathic','cognitive','brain','spinal cord','neuroinflammation','alzheimer','ischemic stroke','neuroprotective','cerebral','glioma']):
        return 'Neurology'
    if any(k in t for k in ['renal','kidney','nephropathy','urologic','prostate','lupus nephritis','bladder']):
        return 'Renal/Urology'
    if any(k in t for k in ['hepatic','liver','hepatitis','cirrhosis','gallbladder','gastric','colitis','intestinal','pancreatitis']):
        return 'Gastroenterology/Hepatology'
    if any(k in t for k in ['pulmonary','bronchopulmonary','asthma','copd','respiratory','airway','lung']):
        return 'Respiratory'
    if any(k in t for k in ['inflammation','macrophage','immune','immun','inflammasome','cytokine','t cell','b cell','lupus']):
        return 'Immunology/Inflammation'
    return 'Basic/Molecular Biology'

# ============ 2. 修正 analysis_enriched.csv ============
ae = pd.read_csv(OUT + 'analysis_enriched.csv')
def nd(x): return str(x).replace('https://doi.org/','').strip().lower()
ae['_doi'] = ae['doi'].apply(nd)

# tice 修正
ae.loc[ae['_doi']==TICE, 'status_cat'] = 'retracted'
ae.loc[ae['_doi']==TICE, 'temporal'] = 'indeterminate'
ae.loc[ae['_doi']==TICE, 'retract_precision'] = 'in-place (date unknown)'
# tice 的 retract_year 保持 nan，lag_year 保持 None

# subspecialty 全部重分类
ae['subspecialty'] = ae['title'].apply(subspecialty_v2)

ae.to_csv(OUT + 'analysis_enriched.csv', index=False)
print("analysis_enriched.csv 已修正")

# ============ 3. 修正 citation_contamination.csv（tice status）============
cc = pd.read_csv(OUT + 'citation_contamination.csv')
cc['_doi'] = cc['doi'].apply(nd)
cc.loc[cc['_doi']==TICE, 'status'] = 'retracted'
cc.to_csv(OUT + 'citation_contamination.csv', index=False)
print("citation_contamination.csv 已修正")

# ============ 4. 重新生成 S1 ============
batch_date = {1:'2026-04-09',2:'2026-05-15',3:'2026-06-12',4:'2026-07-10',5:'2026-07-30',6:'2026-11-05'}
status_label = {'retracted':'Retracted','not_retracted':'Not retracted','not_published':'Not published','other':'Other'}

s1 = pd.DataFrame({
    'record_no': range(1, len(ae)+1),
    'title': ae['title'],
    'batch': ae['batch'].map({1:'1 (9 Apr)',2:'2 (15 May)',3:'3 (12 Jun)',4:'4 (10 Jul)',5:'5 (30 Jul)',6:'6 (5 Nov)'}),
    'notice_date': ae['batch'].map(batch_date),
    'status': ae['status_cat'].map(status_label),
    'publication_year': ae['pub_year'],
    'retraction_year': ae['retract_year'],
    'doi': ae['doi'],
    'publisher': ae['publisher'],
    'journal': ae['journal'],
    'citations': ae.apply(lambda r: '' if r['status_cat']=='not_published' else r['citations'], axis=1),
    'subspecialty': ae['subspecialty'],
})
s1.loc[s1['status']=='Not published', ['doi','publisher','journal']] = ''
s1.to_csv(SUPP + 'S1_full_records.csv', index=False, encoding='utf-8-sig')
s1.to_excel(SUPP + 'S1_full_records.xlsx', index=False)
print(f"S1 已重新生成：{len(s1)} 条")

# ============ 5. 重新生成 S2（17 篇撤稿）============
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
 TICE:                                       {"date": "unknown (in-place retraction)", "src": "Crossref (in-place retraction, date not recoverable)"},
}
retraction_sources = {nd(k): v for k, v in retraction_sources.items()}

ret = ae[ae['status_cat']=='retracted'].copy()
rows = []
for _, r in ret.iterrows():
    info = retraction_sources.get(r['_doi'], {"date": "", "src": "Unknown"})
    tlabel = {'pre-notice':'Pre-notice','post-notice':'Post-notice','indeterminate':'Indeterminate'}[r['temporal']]
    rows.append({
        'doi': r['doi'], 'title': r['title'], 'publisher': r['publisher'],
        'batch': int(r['batch']), 'notice_date': batch_date[int(r['batch'])],
        'publication_year': int(float(r['pub_year'])) if pd.notna(r['pub_year']) else None,
        'retraction_year': int(float(r['retract_year'])) if pd.notna(r['retract_year']) else None,
        'retraction_date_reported': info['date'], 'date_source': info['src'],
        'lag_years': r['lag_year'], 'temporal_relation_to_notice': tlabel,
    })
s2 = pd.DataFrame(rows).sort_values(['batch','publication_year'])
s2.to_csv(SUPP + 'S2_retraction_dates.csv', index=False, encoding='utf-8-sig')
s2.to_excel(SUPP + 'S2_retraction_dates.xlsx', index=False)

md = s2[['doi','publisher','batch','retraction_date_reported','date_source','temporal_relation_to_notice','lag_years']].to_markdown(index=False)
with open(SUPP + 'S2_retraction_dates.md', 'w') as f:
    f.write("# Supplementary Table S2. Retraction-date source and temporality (17 retracted articles)\n\n")
    f.write(md)
    f.write("\n\nAbbreviations: RW = Retraction Watch database; CR = Crossref. "
            "\"Year-precision\" denotes retractions for which the publisher signals retraction "
            "(e.g., a \"RETRACTED:\" title prefix) but no exact public retraction date is available. "
            "\"In-place retraction, date not recoverable\" denotes an article marked \"RETRACTED:\" by the publisher "
            "with no retraction date in Crossref or Retraction Watch metadata (classified as indeterminate).\n")
print(f"S2 已重新生成：{len(s2)} 篇")

print("\n=== S2 时序分布 ===")
print(s2['temporal_relation_to_notice'].value_counts().to_string())
