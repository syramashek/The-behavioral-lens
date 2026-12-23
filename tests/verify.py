"""Verify build output with standard library; run after build.py."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
import json,re,xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1]; dist=root/'dist'
class Page(HTMLParser):
 def __init__(self):
  super().__init__();self.h1=0;self.refs=[];self.ids=set();self.dupes=[];self.title=False;self.meta=False
 def handle_starttag(self,t,attrs):
  a=dict(attrs)
  if t=='title':self.title=True
  if t=='h1':self.h1+=1
  if t=='meta' and a.get('name')=='description':self.meta=True
  for k in ('href','src'):
   if a.get(k):self.refs.append(a[k])
  if 'id' in a:
   if a['id'] in self.ids:self.dupes.append(a['id'])
   self.ids.add(a['id'])
files=[f for f in dist.rglob('*.html') if not (f.parent==dist and re.fullmatch(r'google[a-zA-Z0-9]+\.html',f.name))]
for f in files:
 p=Page();p.feed(f.read_text())
 assert p.h1==1 and p.title and p.meta,(f,p.h1,p.title,p.meta)
 assert not p.dupes,(f,p.dupes)
 for u in p.refs:
  x=urlsplit(u)
  if u.startswith('/') and not u.startswith('//'):
   target=dist/x.path.lstrip('/')
   if x.path.endswith('/'):target=target/'index.html'
   assert target.is_file(),(f,u)
  elif u.startswith('#') and u!='#':
   assert u[1:] in p.ids,(f,u)
arts=[json.loads(x.read_text()) for x in (root/'content/articles').glob('*.json')]
for file in (root/'content/articles').glob('*.json'):
 a=json.loads(file.read_text());p=dist/'articles'/file.stem/'index.html'
 assert p.is_file()!=bool(a.get('draft')),file
 if p.exists():
  assert len(a.get('body',''))>0
  b=p.read_text();assert 'BlogPosting' in b and 'In this essay' in b
if (dist/'sitemap.xml').exists():
 tree=ET.parse(dist/'sitemap.xml')
 assert len(tree.getroot())==4+sum(not a.get('draft') for a in arts)
 assert not any('/editor/' in ET.tostring(node).decode() for node in tree.getroot())
 ET.parse(dist/'feed.xml')
print('Verified',len(files),'HTML documents, internal links, anchor IDs, title/description metadata, article output, draft exclusion, and available XML.')
