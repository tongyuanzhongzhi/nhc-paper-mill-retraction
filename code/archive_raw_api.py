#!/opt/homebrew/bin/python3
# -*- coding: utf-8 -*-
"""补存 86 篇 DOI 的三个 API 完整 JSON 原文（备查）。
输出（工作文件/原始数据/）：
  crossref_works_raw_20261127.jsonl          — Crossref works 完整响应
  openalex_works_raw_20261127.jsonl          — OpenAlex works 完整对象
  semanticscholar_citations_raw_20261127.jsonl — Semantic Scholar citations 完整响应（limit=1000）
断点续跑 + 限流退避重试。
"""
import pandas as pd, json, urllib.request, urllib.error, time, os

BASE = '/Users/daizhensheng/Desktop/学术文章发表/在写文章/NHC论文工厂撤稿/工作文件/'
UA = 'ResearchIntegrityAudit/1.0 (mailto:tongyuanzhongzhi@outlook.com)'
MAIL = 'tongyuanzhongzhi@outlook.com'

def get(url, t=40, retries=5, backoff_base=3):
    if '?' in url:
        url = url + f'&mailto={MAIL}' if 'mailto=' not in url else url
    else:
        url = url + f'?mailto={MAIL}'
    for a in range(retries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=t) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503):
                time.sleep(min(backoff_base ** (a + 1), 30))
                continue
            raise
        except Exception:
            time.sleep(min(backoff_base ** (a + 1), 20))
    raise RuntimeError('retry exhausted: ' + url)

def normdoi(x): return str(x).replace('https://doi.org/','').strip().lower()

# 86 篇已发表 DOI
clean = pd.read_csv(BASE + '结果/nhc_paper_mill_clean.csv')
clean['_doi'] = clean['doi'].apply(normdoi)
dois = clean[clean['status_cat'].isin(['retracted','not_retracted'])]['_doi'].tolist()
print(f"待补存 {len(dois)} 篇 DOI", flush=True)

outs = {
    'crossref': BASE + '原始数据/crossref_works_raw_20261127.jsonl',
    'openalex': BASE + '原始数据/openalex_works_raw_20261127.jsonl',
    's2':       BASE + '原始数据/semanticscholar_citations_raw_20261127.jsonl',
}

# 断点续跑
done = {k: set() for k in outs}
for k, p in outs.items():
    if os.path.exists(p):
        for line in open(p):
            try:
                o = json.loads(line); done[k].add(o['doi'])
            except Exception:
                pass
print(f"已续跑: crossref {len(done['crossref'])}, openalex {len(done['openalex'])}, s2 {len(done['s2'])}", flush=True)

fh = {k: open(p, 'a') for k, p in outs.items()}

for i, doi in enumerate(dois):
    # 1. Crossref 完整
    if doi not in done['crossref']:
        try:
            d = get(f"https://api.crossref.org/works/{doi}")
            fh['crossref'].write(json.dumps({'doi': doi, 'response': d}, ensure_ascii=False) + '\n')
            done['crossref'].add(doi)
        except Exception as e:
            print(f"  ⚠️ crossref {doi}: {e}", flush=True)
        time.sleep(0.4)
    # 2. OpenAlex 完整
    if doi not in done['openalex']:
        try:
            d = get(f"https://api.openalex.org/works/doi:{doi}")
            fh['openalex'].write(json.dumps({'doi': doi, 'work': d}, ensure_ascii=False) + '\n')
            done['openalex'].add(doi)
        except Exception as e:
            print(f"  ⚠️ openalex {doi}: {e}", flush=True)
        time.sleep(1.0)
    # 3. Semantic Scholar citations 完整（limit=1000，不筛字段）
    if doi not in done['s2']:
        try:
            d = get(f"https://api.semanticscholar.org/graph/v1/paper/DOI:{doi}/citations?limit=1000")
            fh['s2'].write(json.dumps({'doi': doi, 'response': d}, ensure_ascii=False) + '\n')
            done['s2'].add(doi)
        except Exception as e:
            print(f"  ⚠️ s2 {doi}: {e}", flush=True)
        time.sleep(1.5)
    if (i + 1) % 15 == 0:
        print(f"  进度 {i+1}/{len(dois)}  crossref {len(done['crossref'])} openalex {len(done['openalex'])} s2 {len(done['s2'])}", flush=True)

for f in fh.values():
    f.close()

print("\n=== 补存完成 ===", flush=True)
for k, p in outs.items():
    n = sum(1 for _ in open(p))
    sz = os.path.getsize(p)
    print(f"{k}: {n} 条, {sz:,} bytes", flush=True)
