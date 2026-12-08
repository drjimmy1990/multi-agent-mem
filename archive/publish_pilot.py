"""Publish completed pilot summaries to a dedicated local memory wing."""
import json
import sqlite3
from pathlib import Path
from urllib.request import Request, urlopen

from jsonschema import validate

ROOT = Path(__file__).resolve().parent
WING = 'archive-pilot'


def load(path):
    return json.loads(path.read_text(encoding='utf8'))


def tool(name, **arguments):
    body = {'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':name,'arguments':arguments}}
    req = Request('http://127.0.0.1:8765/mcp',json.dumps(body).encode(),{'Content-Type':'application/json','Accept':'application/json, text/event-stream'})
    with urlopen(req, timeout=120) as response:
        result = json.load(response)['result']
    if result.get('isError'):
        raise RuntimeError(name+' returned an MCP error')
    data = result.get('structuredContent') or json.loads(result['content'][0]['text'])
    if data.get('error') or data.get('success') is False:
        raise RuntimeError(name+' failed: '+str(data.get('error','unknown')))
    return data


def main():
    rows = load(ROOT/'pilot-manifest.json')
    schema = load(ROOT.parent/'memory-kit/session-summary.schema.json')
    results = [s for i in range(1,4) for s in load(ROOT/f'result-{i}.json')]
    samples = {s['key']:{t['turn'] for t in s['excerpts']} for i in range(1,4) for s in load(ROOT/f'worker-{i}.json')}
    by_key = {s['key']:s for s in results}
    assert len(rows)==len(results)==len(by_key)==25 and set(by_key)=={r['key'] for r in rows}
    db = sqlite3.connect(ROOT/'pilot.sqlite')
    db.execute('CREATE TABLE IF NOT EXISTS sessions (session_key TEXT PRIMARY KEY, source TEXT, title TEXT, title_source TEXT, started_at TEXT, last_activity TEXT, project TEXT, summary TEXT, transcript TEXT, drawer_id TEXT)')
    lines = ['# أرشيف عينة السيشنز','', 'الملخصات مبنية على مقتطفات من الرسائل الظاهرة. التاريخ المعروض هو تاريخ أول رسالة مستخرجة.','','| المصدر | التاريخ | السيشن | العنوان |','|---|---|---|---|']
    for row in rows:
        key = row['key']
        s = by_key[key]
        refs = s['source_turns']
        assert refs and set(refs) <= samples[key], key
        title = row['title'] or s['title']
        origin = 'أصلي' if row['title'] else 'مولّد'
        normalized = dict(session_key=key,suggested_title=None if row['title'] else s['title'],summary=s['summary'],outcomes=[],decisions=[],open_items=[],source_turns=[str(i) for i in refs])
        validate(normalized,schema)
        directory = Path(row['path'])
        transcript = directory/'transcript.json'
        assert transcript.is_file()
        (directory/'summary.json').write_text(json.dumps(normalized,ensure_ascii=False,indent=2),encoding='utf8')
        md = directory/'summary.md'
        md.write_text(f"# {title}\n\n{s['summary']}\n\n- المصدر: {row['source']}\n- نوع العنوان: {origin}\n- أول وآخر رسالة: {row['start']} — {row['end']}\n- رسائل الاستدلال: {', '.join(map(str,refs))}\n- [الرسائل المحلية](transcript.json)\n",encoding='utf8')
        content = f"{title}\n{s['summary']}\n{key}\n{row['start']}\n{md}"
        reply = tool('mempalace_add_drawer',wing=WING,room='sessions',content=content,source_file=str(md),added_by='codex')
        drawer_id = reply['drawer_id']
        with db:
            db.execute('INSERT OR REPLACE INTO sessions VALUES (?,?,?,?,?,?,?,?,?,?)',(key,row['source'],title,origin,row['start'],row['end'],row['project'],s['summary'],str(transcript),drawer_id))
        label = ' '.join(title.split()).replace('|',' ').replace('[','(').replace(']',')')
        lines.append(f"| {row['source']} | {str(row['start'])[:10]} | [{label}]({md.relative_to(ROOT).as_posix()}) | {origin} |")
    (ROOT/'PILOT.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    hits = 0
    for title, drawer_id in db.execute('SELECT title,drawer_id FROM sessions'):
        found = tool('mempalace_search',wing=WING,room='sessions',query=title[:230],limit=5)
        hits += drawer_id in json.dumps(found)
    print('Title recall at five:',hits,'of',len(rows))
    print('Catalog:',db.execute('SELECT source,count(*) FROM sessions GROUP BY source').fetchall())
    db.close()


if __name__=='__main__':
    main()
