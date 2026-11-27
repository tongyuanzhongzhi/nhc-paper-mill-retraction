#!/opt/homebrew/bin/python3
# -*- coding: utf-8 -*-
"""循证污染检查 v2：Semantic Scholar citations 端点（publicationTypes 直接标 Review）。"""
import pandas as pd, json, urllib.request, urllib.error, time, os

BASE = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/'
UA = 'ResearchIntegrityAudit/1.0 (mailto:tongyuanzhongzhi@outlook.com)'

def get(url, t=30, retries=5):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    for a in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=t) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503):
                time.sleep(min(4 ** (a + 1), 30))
                continue
            return {'_http_error': e.code}
        except Exception as ex:
            time.sleep(2 ** a)
    return {'_error': 'retry_exhausted'}

clean = pd.read_csv(BASE + '结果/nhc_paper_mill_clean.csv')
def normdoi(x): return str(x).replace('https://doi.org/','').strip().lower()
clean['_doi'] = clean['doi'].apply(normdoi)
pub = clean[clean['status_cat'].isin(['retracted','not_retracted'])].copy()

meta = pd.read_csv(BASE + '结果/doi_metadata.csv')
meta['_doi'] = meta['doi'].apply(normdoi)
def ccount(doi):
    row = meta[meta['_doi'] == doi]
    if len(row) == 0: return 0
    r = row.iloc[0]
    oa = r['openalex_citations']; cr = r['crossref_citations']
    oa = oa if pd.notna(oa) else None; cr = cr if pd.notna(cr) else None
    if oa is not None and oa >= 0: return int(oa)
    if cr is not None and cr >= 0: return int(cr)
    return 0

JL = BASE + '结果/citation_contamination.csv.jsonl'
done = {}
if os.path.exists(JL):
    for line in open(JL):
        try:
            o = json.loads(line); done[o['doi']] = o
        except Exception: pass

SRMA_KEYS = ['systematic review', 'meta-analysis', 'meta analysis', 'metaanalysis', 'meta-analysis']
rows = list(done.values())
print(f"续跑：已 {len(done)}/{len(pub)}", flush=True)

for i, r in pub.iterrows():
    doi = r['_doi']
    if doi in done: continue
    rec = {'doi': doi, 'status': r['status_cat'], 'cited_by_count': ccount(doi),
           'n_review_citing': 0, 'n_srma_citing': 0, 'srma_titles': [], 's2_total_citations': None}
    d = get(f"https://api.semanticscholar.org/graph/v1/paper/DOI:{doi}/citations?fields=title,publicationTypes&limit=100")
    if '_http_error' in d or '_error' in d:
        rec['error'] = str(d.get('_http_error', d.get('_error')))
    else:
        cites = d.get('data', [])
        reviews = [c for c in cites if 'Review' in (c.get('citingPaper', {}).get('publicationTypes') or [])]
        rec['n_review_citing'] = len(reviews)
        srma = [c['citingPaper'].get('title') for c in cites
                if c.get('citingPaper', {}).get('title')
                and any(k in c['citingPaper']['title'].lower() for k in SRMA_KEYS)]
        rec['n_srma_citing'] = len(srma)
        rec['srma_titles'] = sorted(set(srma))[:5]
    rows.append(rec)
    done[doi] = rec
    with open(JL, 'a') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    if (len(rows)) % 15 == 0:
        print(f"  进度 {len(rows)}/{len(pub)}", flush=True)
    time.sleep(1.2)

cc = pd.DataFrame(rows)
cc.to_csv(BASE + '结果/citation_contamination.csv', index=False)
print(f"\n完成 {len(cc)} 条", flush=True)

nr = cc[cc['status'] == 'not_retracted']
rt = cc[cc['status'] == 'retracted']
print("\n=== 循证污染结果（Semantic Scholar）===")
for lab, s in [('未撤稿', nr), ('已撤稿', rt)]:
    print(f"{lab} {len(s)} 篇：被综述(Review)引用≥1 的 {int((s['n_review_citing']>0).sum())} 篇；被 SR/MA 引用≥1 的 {int((s['n_srma_citing']>0).sum())} 篇")
print(f"未撤稿累计被引 {int(nr['cited_by_count'].sum())} 次")
print(f"未撤稿中被综述引用的论文累计被引 {int(nr[nr['n_review_citing']>0]['cited_by_count'].sum())} 次")
print(f"\n未撤稿中被 SR/MA 引用的 {int((nr['n_srma_citing']>0).sum())} 篇：")
for _, x in nr[nr['n_srma_citing']>0].sort_values('cited_by_count', ascending=False).iterrows():
    print(f"  {x['doi'][:40]:42} 被引{x['cited_by_count']:4d}  综述{x['n_review_citing']:3d}  SR/MA={x['n_srma_citing']}")
print(f"\n未撤稿中被 Review 引用≥1 的 {int((nr['n_review_citing']>0).sum())} 篇（共 {len(nr)}）")
