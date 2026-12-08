"""Create the fixed 25-session pilot from the locally available message streams."""
import hashlib
import json
import re
import sqlite3
from compression import zstd
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
UUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", re.I)


def clean(text):
    text = re.sub(r"<(system-reminder|environment_context|INSTRUCTIONS|user_instructions|permissions instructions)[^>]*>.*?</\1>", "", text, flags=re.S | re.I)
    text = re.sub(r"```.*?(?:```|$)", "[code omitted]", text, flags=re.S)
    text = re.sub(r"(?i)(?:https?://|[a-z]:[\\/]|/Users/|/home/)\S+|[\w.+-]+@[\w.-]+\.[a-zA-Z]+|[A-Za-z0-9_+/=-]{24,}", "[redacted]", text)
    return "\n".join(line for line in text.splitlines() if not re.search(r"(?i)password|passwd|api.?key|secret|bearer|authorization|private.key|access.token|cookie|كلمة السر|كلمة المرور|-----BEGIN|^\s*[<{\[]|\b\d{7,}\b", line)).strip()


def read(source, path, index):
    match = UUID.search(str(path.name if source in ('codex','claude') else path.parents[2].name))
    if not match:
        return
    sid = match.group()
    title, project = index.get(sid, ('', ''))
    turns = []
    with (zstd.open if path.suffix == '.zst' else open)(path, 'rt', encoding='utf-8-sig') as file:
        for line in file:
            d = json.loads(line)
            date = d.get('timestamp') or d.get('created_at')
            if source.startswith('antigravity'):
                role = {'USER_INPUT':'user','PLANNER_RESPONSE':'assistant'}.get(d.get('type'))
                body = d.get('content')
            else:
                m = d.get('message') if source == 'claude' else d.get('payload')
                if d.get('type') == 'custom-title':
                    title = d.get('customTitle') or title
                if not isinstance(m, dict):
                    continue
                project = d.get('cwd') or m.get('cwd') or project
                role, body = m.get('role'), m.get('content')
                if isinstance(body, list):
                    body = '\n'.join(b['text'] for b in body if isinstance(b,dict) and b.get('type') in ('text','input_text','output_text') and isinstance(b.get('text'),str))
            if role in ('user','assistant') and isinstance(body,str) and body.strip():
                turns.append({'role':role,'text':body,'time':date})
    if len({t['role'] for t in turns}) != 2:
        return
    excerpts = []
    for i,t in enumerate(turns):
        snippet = clean(t['text'])
        if len(snippet) >= 12:
            excerpts.append({'turn':i+1,'role':t['role'],'text':snippet[:450]})
    if not any(e['role']=='user' for e in excerpts):
        return
    selection = sorted({round(i*(len(excerpts)-1)/min(8,max(1,len(excerpts)-1))) for i in range(min(9,len(excerpts)))})
    key = source+'_'+sid
    folder = ROOT/'pilot'/source/sid
    folder.mkdir(parents=True,exist_ok=True)
    (folder/'transcript.json').write_text(json.dumps(turns,ensure_ascii=False),encoding='utf8')
    dates = [t['time'] for t in turns if t['time']]
    return dict(key=key,source=source,title=title or '',project=project or '',start=dates[0] if dates else None,end=dates[-1] if dates else None,path=str(folder),source_file=str(path)),dict(key=key,excerpts=[excerpts[i] for i in selection])


def main():
    if (ROOT/'pilot-manifest.json').exists():
        print('The fixed pilot already exists. Its original selection is preserved.')
        return
    records, batches = [], []
    for source in ('antigravity','antigravity-ide','antigravity-cli','codex','claude'):
        index = {}
        if source.startswith('antigravity'):
            root = HOME/'.gemini'/source
            files = list((root/'brain').glob('*/.system_generated/logs/transcript.jsonl'))
            files = [p.with_name('transcript_full.jsonl') if p.with_name('transcript_full.jsonl').exists() and p.with_name('transcript_full.jsonl').stat().st_size else p for p in files]
            db = root/'conversation_summaries.db'
            if db.exists():
                with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as c:
                    index = {sid:(title,workspace) for sid,title,workspace in c.execute('select conversation_id,title,workspace_uris from conversation_summaries')}
        elif source=='codex':
            files = [p for directory in ['sessions','archived_sessions'] for p in (HOME/'.codex'/directory).rglob('*') if p.suffix in ('.jsonl','.zst')]
            for line in (HOME/'.codex/session_index.jsonl').read_text(encoding='utf8').splitlines():
                d = json.loads(line)
                index[d['id']] = (d.get('thread_name'),'')
        else:
            files = list((HOME/'.claude/projects').glob('*/*.jsonl'))
        count = 0
        for p in sorted(files,key=lambda p:hashlib.sha256(str(p).encode()).digest()):
            if not 0 < p.stat().st_size < 12_000_000:
                continue
            try:
                entry = read(source,p,index)
            except (ValueError,OSError):
                continue
            if entry:
                records.append(entry[0])
                batches.append(entry[1])
                count+=1
            if count==5:
                break
        print(source,count)
    (ROOT/'pilot-manifest.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
    for i in range(3):
        (ROOT/f'worker-{i+1}.json').write_text(json.dumps(batches[i::3],ensure_ascii=False),encoding='utf8')


if __name__=='__main__':
    main()
