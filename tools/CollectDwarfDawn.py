"""Merge tested candidate entries into the release catalog; never publishes."""
import argparse,json,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--artifacts',type=Path,required=True);p.add_argument('--catalog',type=Path,required=True);a=p.parse_args()
entries={}
for file in sorted(a.artifacts.rglob('*.entry.json')):
 entry=json.loads(file.read_text());archive=file.with_name(entry['archive'])
 if not archive.is_file() or hashlib.sha256(archive.read_bytes()).hexdigest()!=entry['sha256']:raise SystemExit('Missing/corrupt archive: '+str(archive))
 if entry['key'] in entries:raise SystemExit('Duplicate profile: '+entry['key'])
 entries[entry['key']]=entry
if not entries:raise SystemExit('No candidate packages found')
a.catalog.write_text(json.dumps({'schema':1,'packages':[entries[k] for k in sorted(entries)]},indent=2)+'\n')
print('Catalog profiles:',*sorted(entries),sep='\n')
