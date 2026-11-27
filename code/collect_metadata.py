#!/opt/homebrew/bin/python3
# -*- coding: utf-8 -*-
"""全量抓取 86 篇 DOI 的发表日期/期刊/引用数，16 篇撤稿的撤稿通知日期。
数据源：Crossref (元数据+引用数) + OpenAlex (独立引用数)。
输出：结果/doi_metadata.jsonl（逐条落盘，抗超时）+ 结果/doi_metadata.csv
"""
import pandas as pd, json, urllib.request, time, os

BASE = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/'
CSV = BASE + '结果/nhc_paper_mill_clean.csv'
OUTJL = BASE + '结果/doi_metadata.jsonl'
OUTCSV = BASE + '结果/doi_metadata.csv'

UA = 'ResearchIntegrityAudit/1.0 (mailto:tongyuanzhongzhi@outlook.com)'

def get(url, timeout=30):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)

def first_date(m, keys):
    """取最早的非空 date-parts，返回 (y, m, d) 元组，越早越好"""
    best = None
    for k in keys:
        v = m.get(k)
        if not v:
            continue
        dp = v.get('date-parts') or [[]]
        if not dp or not dp[0]:
            continue
        p = dp[0]
        if not p or p[0] is None:
            continue
        y, mo, d = p[0], (p[1] if len(p) > 1 else None), (p[2] if len(p) > 2 else None)
        cand = (y, mo or 1, d or 1)
        if best is None or cand < best:
            best = cand
    return best

def find_retraction_notice(m):
    """从 Crossref message 里找撤稿通知的 DOI（优先独立 DOI，其次自指就地撤稿）"""
    rel = m.get('relation') or {}
    for k in ('is-retracted-by', 'retraction'):
        v = rel.get(k)
        if isinstance(v, list):
            for item in v:
                if isinstance(item, dict):
                    doi = item.get('id')
                    if doi:
                        return doi, 'relation'
    for u in (m.get('update-to') or []):
        if isinstance(u, dict):
            typ = str(u.get('type', '')).lower()
            lbl = str(u.get('label', '')).lower()
            if 'retract' in typ or 'retract' in lbl or 'withdraw' in lbl:
                doi = u.get('DOI')
                return doi, 'update-to'
    return None, None

df = pd.read_csv(CSV)
pub = df[df['status_cat'].isin(['retracted', 'not_retracted'])].copy()

# 断点续跑
done = {}
if os.path.exists(OUTJL):
    for line in open(OUTJL):
        try:
            o = json.loads(line)
            done[o['doi']] = o
        except Exception:
            pass
print(f"已有 {len(done)} 条落盘，共 {len(pub)} 篇", flush=True)

rows = []
for i, r in pub.iterrows():
    doi = str(r['doi']).replace('https://doi.org/', '')
    if doi in done:
        rows.append(done[doi])
        continue
    rec = {'doi': doi, 'batch': int(r['batch']), 'publisher': r['publisher'],
           'zenodo_status': r['status_cat'], 'retract_year_zenodo': r.get('retract_year', '')}
    try:
        m = get(f"https://api.crossref.org/works/{doi}")['message']
        rec['title'] = (m.get('title') or [''])[0][:200]
        rec['journal'] = (m.get('container-title') or [''])[0] if m.get('container-title') else ''
        fd = first_date(m, ['published-online', 'published-print', 'published', 'issued', 'created'])
        rec['pub_date'] = fd
        rec['crossref_citations'] = m.get('is-referenced-by-count')
        nd, src = find_retraction_notice(m)
        rec['retraction_notice_doi'] = nd
        rec['retraction_notice_src'] = src
        rec['crossref_title_retracted_flag'] = ('retract' in (m.get('title') or [''])[0].lower()
                                                or 'withdraw' in (m.get('title') or [''])[0].lower())
    except Exception as e:
        rec['crossref_error'] = f'{type(e).__name__}:{e}'
    try:
        oa = get(f"https://api.openalex.org/works/doi:{doi}")
        rec['openalex_citations'] = oa.get('cited_by_count')
        rec['openalex_pub_date'] = oa.get('publication_date')
        rec['openalex_type'] = oa.get('type')
    except Exception as e:
        rec['openalex_error'] = f'{type(e).__name__}:{e}'
    # 撤稿通知日期（若找到独立通知 DOI）
    if rec.get('retraction_notice_doi') and rec['retraction_notice_doi'].replace('https://doi.org/','') != doi:
        try:
            ndoi = rec['retraction_notice_doi'].replace('https://doi.org/', '')
            nm = get(f"https://api.crossref.org/works/{ndoi}")['message']
            rec['retraction_notice_date'] = first_date(nm, ['published', 'published-online', 'published-print', 'issued', 'created'])
            rec['retraction_notice_title'] = (nm.get('title') or [''])[0][:120]
        except Exception as e:
            rec['retraction_notice_date_error'] = f'{type(e).__name__}:{e}'
    rows.append(rec)
    with open(OUTJL, 'a') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    if (i + 1) % 10 == 0:
        print(f"  进度 {i+1}/{len(pub)}", flush=True)
    time.sleep(0.35)

# 合并 done + rows
allrows = list(done.values()) + [r for r in rows if r['doi'] not in done]
out = pd.DataFrame(allrows)
out.to_csv(OUTCSV, index=False)
print(f"\n完成 {len(out)} 条 → {OUTCSV}", flush=True)

# 简要汇总
ret = out[out['zenodo_status'] == 'retracted']
print(f"\n撤稿 {len(ret)} 篇，其中有独立撤稿通知 DOI 的 {ret['retraction_notice_doi'].notna().sum()} 篇，")
print(f"有撤稿通知日期的 {ret['retraction_notice_date'].notna().sum()} 篇")
print("\n撤稿通知日期明细：")
for _, x in ret.iterrows():
    print(f"  {x['doi'][:38]:40} zenodo_year={x['retract_year_zenodo']}  notice_date={x.get('retraction_notice_date')}")
