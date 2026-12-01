"""Build docs/data/enrich.js from the local-model review store data/raw/enrich/tags.json.
Shown on article pages as an AI-generated 'What it argues' + tags block."""
import json
src = json.load(open('data/raw/enrich/tags.json', encoding='utf-8'))
out = {k: [v['tags'][:6], v['argues']] for k, v in src.items() if v and v.get('tags') and v.get('argues')}
open('docs/data/enrich.js', 'w', encoding='utf-8').write('window.ENRICH=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';')
print(len(out), 'articles')
