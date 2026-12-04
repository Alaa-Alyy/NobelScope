"""Cache-first Wikipedia reader. Network refresh is explicit and opt-in."""
import argparse, hashlib, json, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.robotparser import RobotFileParser
import pandas as pd
import requests
from bs4 import BeautifulSoup
from .regex_features import remove_wikipedia_footnotes, parse_laureate_and_prize_counts
ROOT=Path(__file__).resolve().parents[1]
URL='https://en.wikipedia.org/wiki/List_of_Nobel_laureates_by_country'
ROBOTS='https://en.wikipedia.org/robots.txt'
CACHE=ROOT/'data/raw/wikipedia_cache'
OUT=ROOT/'data/interim'
def sha(b): return hashlib.sha256(b).hexdigest()
def prepare_cache():
    manifest=pd.read_csv(ROOT/'data/raw/MANIFEST.csv', dtype=str, keep_default_na=False)
    rows=manifest[manifest.source_name.eq('wikipedia') & manifest.file.str.startswith('wikipedia/')]
    rows=rows[rows.snapshot_id.eq(rows.snapshot_id.max())]
    rows=rows[rows.file.map(lambda name: Path(name).name in {'robots.txt','laureates_by_country.html'})]
    if len(rows)!=2 or set(rows.file.map(lambda name: Path(name).name)) != {'robots.txt','laureates_by_country.html'}:
        raise ValueError('Expected one HTML and one robots.txt in latest snapshot')
    CACHE.mkdir(parents=True,exist_ok=True)
    metadata={}
    for _,r in rows.iterrows():
        p=ROOT/'data/raw'/r.file; b=p.read_bytes()
        if sha(b)!=r.sha256: raise ValueError('Original snapshot hash mismatch')
        target=CACHE/p.name
        if target.exists() and target.read_bytes()!=b: raise ValueError('Cache differs; use original or separate refresh directory')
        target.write_bytes(b)
        metadata[p.name]={'source_url':r.source_url,'retrieved_at_utc':r.retrieved_at_utc,'sha256':r.sha256,'original_path':r.file}
    (CACHE/'cache_metadata.json').write_text(json.dumps(metadata,indent=2),encoding='utf8')
    # Register derived cache copies so Person 1's strict manifest verification still passes.
    additions=[]
    for name in [*metadata,'cache_metadata.json']:
        target=CACHE/name; b=target.read_bytes(); info=metadata.get(name,{})
        additions.append(dict(file=target.relative_to(ROOT/'data/raw').as_posix(),source_url=info.get('source_url',''),retrieved_at_utc=info.get('retrieved_at_utc',''),sha256=sha(b),rows='',notes='Person 3 cache copy or derived metadata; original retrieval timestamp retained',source_name='person3_cache',download_method='local copy/metadata',size_bytes=len(b),snapshot_id=rows.snapshot_id.max()))
    manifest=manifest[~manifest.file.isin([r['file'] for r in additions])]
    combined=pd.concat([manifest,pd.DataFrame(additions)],ignore_index=True)
    # Preserve integer counts and blank values across repeated cache runs.
    from decimal import Decimal
    def integer_string(value):
        if value == '': return ''
        number=Decimal(str(value))
        if not number.is_finite() or number != number.to_integral_value():
            raise ValueError(f'Invalid manifest integer: {value}')
        return str(int(number))
    for column in ('rows','size_bytes'):
        combined[column]=combined[column].map(integer_string)
    combined.to_csv(ROOT/'data/raw/MANIFEST.csv',index=False)
    return CACHE

def refresh_cache(contact,delay=1.0):
    if not contact or '@' not in contact: raise ValueError('Provide real team contact email')
    agent=f'NobelStudentProject/1.0 ({contact})'
    headers={'User-Agent':agent}
    r=requests.get(ROBOTS,headers=headers,timeout=25); r.raise_for_status()
    robots_time=datetime.now(timezone.utc).isoformat()
    parser=RobotFileParser(); parser.parse(r.text.splitlines())
    if not parser.can_fetch(agent,URL): raise PermissionError('robots.txt disallows page')
    time.sleep(max(1,delay,parser.crawl_delay(agent) or 0))
    page=requests.get(URL,headers=headers,timeout=25); page.raise_for_status()
    page_time=datetime.now(timezone.utc).isoformat()
    dest=OUT/'wikipedia_refresh'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'); dest.mkdir(parents=True)
    meta={}
    for name,response,stamp in [('robots.txt',r,robots_time),('laureates_by_country.html',page,page_time)]:
        (dest/name).write_bytes(response.content); meta[name]={'source_url':response.url,'retrieved_at_utc':stamp,'sha256':sha(response.content)}
    (dest/'cache_metadata.json').write_text(json.dumps(meta,indent=2)); return dest

def parse_html(html):
    soup=BeautifulSoup(html,'html.parser'); matches=[]
    for table in soup.find_all('table'):
        headers=[h.get_text(' ',strip=True).lower() for h in table.find_all('th')[:2]]
        if len(headers)==2 and headers[0]=='country' and 'number of nobel laureates' in headers[1]: matches.append(table)
    if len(matches)!=1: raise ValueError(f'Expected one country summary table, got {len(matches)}')
    rows=[]
    for i,tr in enumerate(matches[0].find_all('tr')):
        cells=tr.find_all(['td','th'],recursive=False)
        if len(cells)!=2 or all(c.name=='th' for c in cells): continue
        country,count=[c.get_text(' ',strip=True) for c in cells]
        rows.append({'source_row':i,'country_as_displayed':country,'count_as_displayed':count})
    raw=pd.DataFrame(rows); clean=raw.copy()
    clean['country']=clean.country_as_displayed.map(remove_wikipedia_footnotes)
    clean=clean[clean.country.ne('')].copy()
    clean=pd.concat([clean,clean.count_as_displayed.apply(parse_laureate_and_prize_counts)],axis=1)
    for col in ['laureate_count','prize_count','count_min','count_max']: clean[col]=clean[col].astype('Int64')
    clean['wikipedia_count']=clean.laureate_count
    clean['wikipedia_count_raw']=clean.count_as_displayed
    return raw,clean

def run(cache=None):
    cache=Path(cache) if cache else prepare_cache()
    b=(cache/'laureates_by_country.html').read_bytes()
    meta=json.loads((cache/'cache_metadata.json').read_text())
    if sha(b)!=meta['laureates_by_country.html']['sha256']: raise ValueError('Cache hash mismatch')
    raw,clean=parse_html(b); OUT.mkdir(parents=True,exist_ok=True)
    raw.to_csv(OUT/'wikipedia_country_counts_raw.csv',index=False)
    for name in ['wikipedia_country_counts_cleaned.csv','wikipedia_country_counts.csv']: clean.to_csv(OUT/name,index=False)
    return raw,clean
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--refresh',action='store_true'); p.add_argument('--contact'); a=p.parse_args(); run(refresh_cache(a.contact) if a.refresh else None)
