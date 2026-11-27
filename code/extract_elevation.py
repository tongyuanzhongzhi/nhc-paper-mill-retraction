#!/opt/homebrew/bin/python3
# -*- coding: utf-8 -*-
"""从本地原始数据一次性提取全部可落地的拔高指标。"""
import json, ast, re, pandas as pd
from collections import Counter

BASE = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/'
RES = BASE + '结果/'
RAW = BASE + '原始数据/'
def nd(x): return str(x).replace('https://doi.org/','').strip().lower()

# ---- 加载 ----
ae = pd.read_csv(RES + 'analysis_enriched.csv')
ae['_doi'] = ae['doi'].apply(nd)
cc = pd.read_csv(RES + 'citation_contamination.csv')
cc['_doi'] = cc['doi'].apply(nd)

openalex = {}
with open(RAW + 'openalex_works_raw_20261127.jsonl') as f:
    for line in f:
        w = json.loads(line)['work']
        openalex[nd(w['doi'])] = w

rw = pd.read_csv(RAW + 'RetractionWatch_database_20261127.csv',
                 usecols=['OriginalPaperDOI','RetractionDOI','Reason','RetractionNature','RetractionDate'])
rw['opd'] = rw['OriginalPaperDOI'].apply(nd); rw['rd'] = rw['RetractionDOI'].apply(nd)

# ---- 拔高 2：2026 年新增引用 + 撤稿前/后拆分 ----
def cyb(doi):
    w = openalex.get(nd(doi), {})
    c = w.get('counts_by_year') or []
    return {x['year']: x['cited_by_count'] for x in c}

ret = ae[ae['status_cat']=='retracted']
nr  = ae[ae['status_cat']=='not_retracted']

# 69 篇未撤稿的 2026 新增
nr2026 = 0; nr_total = 0
for _, r in nr.iterrows():
    c = cyb(r['_doi'])
    nr2026 += c.get(2026, 0); nr_total += sum(c.values())
print(f"[拔高2] 未撤稿 69 篇：2026 年新增引用 = {nr2026}，历年累计(OpenAlex counts_by_year) = {nr_total}")

# 17 篇撤稿的撤稿前/后（年份粒度）
pre = post = post_exact = 0; indeterminate = 0
pre_articles = []
for _, r in ret.iterrows():
    ry = r['retract_year']
    if pd.isna(ry):
        indeterminate += 1; continue
    c = cyb(r['_doi'])
    pre_c = sum(v for y,v in c.items() if y < int(ry))
    post_c = sum(v for y,v in c.items() if y >= int(ry))
    pre += pre_c; post += post_c
    if post_c > 0:
        pre_articles.append((r['_doi'], pre_c, post_c))
print(f"[拔高2] 撤稿 17 篇：撤稿前引用 = {pre}，撤稿年及以后引用 = {post}（就地撤稿 indeterminate = {indeterminate} 篇）")
print(f"        撤稿后仍有引用的论文 {len(pre_articles)} 篇，示例: {pre_articles[:3]}")

# ---- 拔高 3：OA vs 订阅制 ----
oa = []; sub = []
for _, r in ae.iterrows():
    w = openalex.get(r['_doi'], {})
    is_oa = w.get('open_access',{}).get('is_oa')
    if is_oa is True: oa.append(r)
    elif is_oa is False: sub.append(r)
def conv(df): 
    if not df: return None
    return sum(1 for x in df if x['status_cat']=='retracted')/len(df)
print(f"\n[拔高3] OA 期刊: {len(oa)} 篇，撤稿 {sum(1 for x in oa if x['status_cat']=='retracted')} ({conv(oa):.1%})")
print(f"[拔高3] 订阅制: {len(sub)} 篇，撤稿 {sum(1 for x in sub if x['status_cat']=='retracted')} ({conv(sub):.1%})")

# 期刊名清单（看有无高分期刊）
jrnl = Counter()
for _, r in ae.iterrows():
    w = openalex.get(r['_doi'], {})
    j = w.get('primary_location',{}).get('source',{}).get('display_name')
    if j: jrnl[j] += 1
print(f"\n[拔高3] 86 篇分布的期刊（前 15）：")
for j, n in jrnl.most_common(15): print(f"  {n:3d}  {j}")

# ---- 拔高 1：14 篇 SR/MA 施引标题 + 独立总数 ----
nr_cc = cc[cc['status']=='not_retracted'].copy()
nr_cc['srma_list'] = nr_cc['srma_titles'].apply(lambda s: ast.literal_eval(s) if isinstance(s,str) and s.startswith('[') else [])
srma14 = nr_cc[nr_cc['srma_list'].apply(len)>0]
all_srma = set()
for _, r in srma14.iterrows():
    for t in r['srma_list']: all_srma.add(t)
print(f"\n[拔高1] 被 SR/MA 引用的未撤稿论文 {len(srma14)} 篇；独立施引 SR/MA 共 {len(all_srma)} 篇（去重）")
print("施引 SR/MA 标题清单（全部）：")
for t in sorted(all_srma): print(f"  • {t}")

# 319 个案
big = nr[nr['citations']>=300]
for _, r in big.iterrows():
    c = cyb(r['_doi'])
    print(f"\n[拔高1] 高被引个案: {r['title'][:70]}")
    print(f"   DOI={r['doi']}  累计被引={r['citations']}  2026新增={c.get(2026,0)}")
    sl = nr_cc[nr_cc['_doi']==r['_doi']]['srma_list']
    if len(sl): print(f"   施引 SR/MA: {sl.iloc[0]}")

# ---- 拔高 4：Reason 溯源（用 original_doi + doi 双重匹配）----
print("\n[拔高4] RetractionWatch Reason 溯源（original_doi + doi 双匹配）：")
reason_counter = Counter(); matched = 0
for _, r in ret.iterrows():
    candidates = {nd(r['doi']), nd(r.get('original_doi',''))} - {''}
    m = rw[(rw['opd'].isin(candidates)) | (rw['rd'].isin(candidates))]
    if len(m):
        matched += 1
        reason = str(m.iloc[0]['Reason']) if pd.notna(m.iloc[0]['Reason']) else 'N/A'
        nature = str(m.iloc[0]['RetractionNature']) if pd.notna(m.iloc[0]['RetractionNature']) else 'N/A'
        # 拆分多原因
        for part in re.split(r'[;,]', reason):
            part = part.strip()
            if part and part != 'N/A':
                reason_counter[part] += 1
print(f"  匹配到 Reason 的撤稿论文: {matched}/17")
print("  撤稿原因分布（多原因拆分）：")
for k, v in reason_counter.most_common(): print(f"    {v:2d}  {k}")
