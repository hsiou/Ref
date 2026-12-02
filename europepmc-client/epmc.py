"""Local deployment adapter: Europe PMC REST + official PMC Cloud PDFs."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import io
import json
from pathlib import Path
import re
import sys
import time
from urllib.parse import parse_qs, quote, urlsplit
import zipfile

from defusedxml import ElementTree as ET
from pyeuropepmc import FullTextClient, SearchClient
from pypdf import PdfReader
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parent
REST = 'https://www.ebi.ac.uk/europepmc/webservices/rest'
CLOUD = 'https://pmc-oa-opendata.s3.amazonaws.com'
NS = {'s': 'http://s3.amazonaws.com/doc/2006-03-01/'}
CONFIG = json.loads((ROOT / 'config.json').read_text(encoding='utf-8'))


def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


def identifier_query(value):
    value = value.strip()
    if re.fullmatch(r'PMC\d+', value, re.I):
        return 'PMCID:' + value.upper()
    if re.fullmatch(r'\d+', value):
        return f'EXT_ID:{value} AND SRC:MED'
    value = re.sub(r'^https?://(?:dx\.)?doi\.org/', '', value, flags=re.I)
    if re.fullmatch(r'10\.\d{4,9}/[^\s"\x00-\x1f]+', value):
        return f'DOI:"{value}"'
    raise ValueError('请输入 PMID、PMCID 或 DOI；关键词请使用 search 命令。')


def search(query, limit):
    with SearchClient(rate_limit_delay=CONFIG['request_delay_seconds']) as client:
        return client.search(query, pageSize=limit, resultType='core', format='json')


def resolve(value):
    data = search(identifier_query(value), 10)
    rows = data.get('resultList', {}).get('result', [])
    if not rows:
        raise ValueError(f'Europe PMC 未检出：{value}')
    # MED and PMC may contain the same article; only merge identical PMCIDs.
    pmcids = {r.get('pmcid') for r in rows if r.get('pmcid')}
    if len(pmcids) != 1:
        raise ValueError(f'{value} 无唯一 PMCID，不能确定可下载全文。')
    pmcid = next(iter(pmcids))
    row = next((r for r in rows if r.get('pmcid') == pmcid and r.get('source') == 'MED'), None)
    return row or next(r for r in rows if r.get('pmcid') == pmcid)


def session():
    s = requests.Session()
    retries = Retry(total=2, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504], allowed_methods=['GET'])
    s.mount('https://', HTTPAdapter(max_retries=retries))
    s.headers['User-Agent'] = 'EuropePMC-Local-Downloader/1.0'
    return s


def fetch(s, url, **kwargs):
    with s.get(url, timeout=(20, 90), stream=True, **kwargs) as response:
        response.raise_for_status()
        data = bytearray()
        for chunk in response.iter_content(65536):
            data.extend(chunk)
            if len(data) > CONFIG['max_file_mb'] * 1024 * 1024:
                raise ValueError('文件超过配置的大小上限。')
    time.sleep(CONFIG['request_delay_seconds'])
    return bytes(data)


def validate(data, kind):
    if kind == 'xml':
        root = ET.fromstring(data)
        if root.tag != 'article' or root.find('body') is None:
            raise ValueError('返回内容不是含正文的 JATS article XML。')
        return {'title': ''.join(root.find('front/article-meta/title-group/article-title').itertext())}
    if kind == 'pdf':
        if not data.startswith(b'%PDF'):
            raise ValueError('返回内容不是 PDF。')
        reader = PdfReader(io.BytesIO(data))
        if not reader.pages:
            raise ValueError('PDF 没有页面。')
        return {'pages': len(reader.pages)}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if len(z.namelist()) != len(set(z.namelist())):
            raise ValueError('ZIP 含重名成员，不能可靠核对。')
        # Bound expanded size before decompressing untrusted archives.
        if sum(i.file_size for i in z.infolist()) > CONFIG['max_file_mb'] * 1024 * 1024:
            raise ValueError('ZIP 解压后超过大小上限。')
        if z.testzip() is not None:
            raise ValueError('ZIP 校验失败。')
        return {'members': [{'name': i.filename, 'bytes': i.file_size} for i in z.infolist()]}


def save_file(path, data, kind, source, expected_md5=None):
    if len(data) > CONFIG['max_file_mb'] * 1024 * 1024:
        raise ValueError('文件超过配置的大小上限。')
    details = validate(data, kind)
    if expected_md5 and hashlib.md5(data).hexdigest() != expected_md5:
        raise ValueError('官方元数据的 MD5 与下载内容不一致。')
    reused = path.exists()
    if reused:
        existing = path.read_bytes()
        if existing != data and kind == 'zip':
            # supplementaryFiles regenerates ZIP timestamps on every request.
            # Compare member names and payloads, not volatile archive bytes.
            validate(existing, 'zip')
            with zipfile.ZipFile(io.BytesIO(existing)) as old, zipfile.ZipFile(io.BytesIO(data)) as new:
                fingerprints = lambda z: {i.filename: hashlib.sha256(z.read(i)).hexdigest() for i in z.infolist()}
                if fingerprints(old) == fingerprints(new):
                    data = existing
                    details = validate(data, 'zip')
        if existing != data:
            raise FileExistsError('已有同名文件且内容不同，已保留原文件；请使用新的 --out 目录。')
    path.parent.mkdir(parents=True, exist_ok=True)
    if not reused:
        temporary = path.with_name(path.name + '.part')
        temporary.write_bytes(data)
        temporary.replace(path)
    return {'kind': kind, 'path': str(path), 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'source': source, 'reused_existing': reused, **details}


def cloud_pdf(s, pmcid):
    raw = fetch(s, CLOUD + '/', params={'list-type': '2', 'prefix': pmcid + '.', 'max-keys': 1000})
    listing = ET.fromstring(raw)
    if listing.findtext('s:IsTruncated', namespaces=NS) == 'true':
        raise ValueError('该文云文件清单超过 1000 条，需要单独处理。')
    keys = [n.text for n in listing.findall('s:Contents/s:Key', NS)]
    versions = []
    for key in keys:
        if re.fullmatch(re.escape(pmcid) + r'\.\d+/' + re.escape(pmcid) + r'\.\d+\.json', key):
            meta = json.loads(fetch(s, CLOUD + '/' + quote(key, safe='/')))
            if meta.get('is_pmc_openaccess') is True and meta.get('pdf_url'):
                versions.append(meta)
    if not versions:
        raise ValueError('官方 PMC 云中没有可下载的开放获取 PDF。')
    # Prefer the published article over an author manuscript; then version number.
    versions.sort(key=lambda m: (str(m.get('is_manuscript')).lower() in ('true', 'yes'), -int(m.get('version', 0))))
    meta = versions[0]
    url = urlsplit(meta['pdf_url'])
    if url.scheme != 's3' or url.netloc != 'pmc-oa-opendata' or not url.path.startswith('/' + pmcid + '.'):
        raise ValueError('PDF 来源不在该文的官方 PMC 云目录。')
    source = CLOUD + quote(url.path, safe='/')
    expected = parse_qs(url.query).get('md5', [None])[0]
    return fetch(s, source), source, expected, meta


def download(value, output, include_si):
    record = resolve(value)
    if record.get('isOpenAccess') != 'Y':
        raise ValueError('Europe PMC 未将此文标记为开放获取；本工具不下载该记录。')
    pmcid = record['pmcid']
    folder = output / pmcid
    folder.mkdir(parents=True, exist_ok=True)
    dump(folder / 'metadata.json', record)
    report = {'identifier': value, 'pmcid': pmcid, 'title': record['title'], 'timestamp_utc': datetime.now(timezone.utc).isoformat(), 'si_requested': include_si, 'files': [], 'errors': []}
    with session() as s:
        xml_bytes = None
        for kind in ('xml', 'pdf', 'supplementary'):
            if kind == 'supplementary' and not include_si:
                report['si_status'] = 'not_requested'
                continue
            if kind == 'supplementary' and record.get('hasSuppl') == 'N':
                report['si_status'] = 'not_listed_in_europepmc'
                continue
            try:
                if kind == 'xml':
                    # Avoid upstream download_xml fallback to a very large FTP archive.
                    source = REST + '/' + pmcid + '/fullTextXML'
                    with FullTextClient(enable_cache=False, rate_limit_delay=CONFIG['request_delay_seconds']) as client:
                        xml_bytes = client.get_fulltext_content(pmcid).encode('utf-8')
                    ids = ET.fromstring(xml_bytes).findall('front/article-meta/article-id')
                    article_pmcids = [re.sub(r'^PMC', '', ''.join(e.itertext()), flags=re.I).strip() for e in ids if e.get('pub-id-type') in ('pmc', 'pmcid')]
                    if article_pmcids and pmcid[3:] not in article_pmcids:
                        raise ValueError('XML 中的 PMCID 与目标论文不一致。')
                    data, name, md5 = xml_bytes, pmcid + '.xml', None
                elif kind == 'pdf':
                    data, source, md5, cloud = cloud_pdf(s, pmcid)
                    dump(folder / 'cloud-metadata.json', cloud)
                    report['license'] = cloud.get('license_code')
                    name = pmcid + '.pdf'
                else:
                    source = REST + '/' + pmcid + '/supplementaryFiles'
                    data, name, md5 = fetch(s, source), pmcid + '_supplementary.zip', None
                info = save_file(folder / name, data, 'zip' if kind == 'supplementary' else kind, source, md5)
                info['kind'] = kind
                report['files'].append(info)
                if kind == 'supplementary':
                    report['si_status'] = 'downloaded'
                    # Extract only files explicitly linked as supplements in JATS.
                    xlink = '{http://www.w3.org/1999/xlink}href'
                    refs = set()
                    if xml_bytes:
                        for element in ET.fromstring(xml_bytes).findall('.//supplementary-material'):
                            for child in element.iter():
                                if child.get(xlink):
                                    refs.add(Path(child.get(xlink)).name)
                    with zipfile.ZipFile(io.BytesIO(data)) as z:
                        report['extracted_supplements'] = []
                        for item in z.infolist():
                            safe_name = item.filename.replace('\\', '/').rsplit('/', 1)[-1]
                            if safe_name in refs and safe_name not in ('.', '..'):
                                target = folder / 'SupportingInformation' / safe_name
                                target.parent.mkdir(exist_ok=True)
                                payload = z.read(item)
                                if target.exists() and target.read_bytes() != payload:
                                    raise FileExistsError('已有补充文件被修改，已保留；请使用新的 --out 目录。')
                                if not target.exists():
                                    target.write_bytes(payload)
                                report['extracted_supplements'].append(str(target))
            except Exception as error:
                report['errors'].append({'kind': kind, 'message': str(error)[:500]})
                if kind == 'supplementary':
                    report['si_status'] = 'unavailable_or_failed'
    kinds = {f['kind'] for f in report['files']}
    report['status'] = 'complete' if {'xml', 'pdf'} <= kinds and (not include_si or report.get('si_status') in ('downloaded', 'not_listed_in_europepmc')) else 'partial' if kinds & {'xml', 'pdf'} else 'failed'
    dump(folder / 'manifest.json', report)
    return report


def main():
    parser = argparse.ArgumentParser(description='Europe PMC 开放获取文献检索与下载；默认包含补充材料。')
    subs = parser.add_subparsers(dest='command', required=True)
    subs.add_parser('doctor', help='检查安装和检索接口')
    sp = subs.add_parser('search', help='检索元数据，不自动下载')
    sp.add_argument('query')
    sp.add_argument('--limit', type=int, default=20, choices=range(1, 1001), metavar='1..1000')
    sp.add_argument('--out', type=Path)
    dp = subs.add_parser('download', help='按 PMID、PMCID 或 DOI 下载正文 PDF、XML 和补充材料')
    dp.add_argument('identifiers', nargs='+')
    dp.add_argument('--out', type=Path, default=ROOT / CONFIG['download_dir'])
    si = dp.add_mutually_exclusive_group()
    si.add_argument('--si', dest='include_si', action='store_true')
    si.add_argument('--no-si', dest='include_si', action='store_false')
    dp.set_defaults(include_si=CONFIG['include_supplementary'])
    args = parser.parse_args()
    if args.command == 'doctor':
        data = search('EXT_ID:41575444 AND SRC:MED', 1)
        print(json.dumps({'python': sys.version.split()[0], 'pyeuropepmc': importlib.metadata.version('pyeuropepmc'), 'api_hits': data.get('hitCount'), 'include_supplementary': CONFIG['include_supplementary'], 'default_download_dir': str(ROOT / CONFIG['download_dir'])}, ensure_ascii=False, indent=2))
        return 0
    if args.command == 'search':
        data = search(args.query, args.limit)
        if args.out:
            dump(args.out, data)
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    results = []
    for value in args.identifiers:
        try:
            report = download(value, args.out.resolve(), args.include_si)
        except Exception as error:
            report = {'identifier': value, 'status': 'failed', 'error': str(error)[:500]}
        results.append(report)
        print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    return 0 if all(r['status'] == 'complete' for r in results) else 2


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
