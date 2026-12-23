"""Dependency-free static website build. Run python3 build.py."""
from pathlib import Path
from html import escape, unescape
from html.parser import HTMLParser
from urllib.parse import urlsplit
from datetime import datetime
from email.utils import format_datetime
import json,re,shutil,os
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'dist'
SITE=json.loads((ROOT/'content/settings/site.json').read_text())
ARTICLES=[]
for p in sorted((ROOT/'content/articles').glob('*.json')):
 a=json.loads(p.read_text())
 if a.get('draft'):continue
 a['slug']=p.stem
 if not re.fullmatch(r'[a-zA-Z0-9-]+',a['slug']):raise ValueError(f'Invalid article filename {p.name}: use letters, numbers and dashes.')
 ARTICLES.append(a)
ARTICLES.sort(key=lambda a:(a.get('date',''),a['slug']),reverse=True)
def esc(s):return escape(str(s or ''),quote=True)
def S(key,fallback=''):return SITE.get(key) or fallback
def safe_url(s):
 s=str(s or '')
 if not s:return ''
 u=urlsplit(s)
 if s.startswith('/') and not s.startswith('//'):return s
 if u.scheme in ('http','https') and u.netloc:return s
 if u.scheme=='mailto' and u.path:return s
 return ''
BASE=str(S('site_url') or os.environ.get('URL','')).rstrip('/')
if BASE and not (urlsplit(BASE).scheme in ('http','https') and urlsplit(BASE).netloc):raise ValueError('Set site_url to the full published URL, including https://.')
def absolute(s):return BASE+s if BASE and s.startswith('/') else s
def dformat(s):
 try:return datetime.fromisoformat(s[:10]).strftime('%B %d, %Y').replace(' 0',' ')
 except Exception:return str(s)
def slugify(s):return re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-') or 'section'
def clean_text(s):return re.sub(r'\s+',' ',unescape(re.sub('<[^>]+>',' ',s))).strip()
class Sanitizer(HTMLParser):
 allowed={'p','h2','h3','h4','h5','h6','strong','b','em','i','u','s','del','a','ul','ol','li','blockquote','img','figure','figcaption','br','hr','table','thead','tbody','tfoot','tr','th','td','caption','div','span','sub','sup','code','pre','dl','dt','dd'}
 void={'img','br','hr'}
 def __init__(self):
  super().__init__(convert_charrefs=True);self.parts=[];self.skip=0
 def handle_starttag(self,t,attrs):
  if t in ('script','style','iframe','object','embed'):self.skip+=1;return
  if self.skip or t not in self.allowed:return
  a=[]
  for k,v in attrs:
   if v is None:continue
   if k in ('href','src'):
    v=safe_url(v)
    if not v:continue
   elif k not in ('alt','title','class','colspan','rowspan','scope','width','height','id','loading'):continue
   if k=='class' and not re.fullmatch(r'[A-Za-z0-9_ -]+',v):continue
   a.append(f' {k}="{esc(v)}"')
  self.parts.append('<'+t+''.join(a)+'>')
 def handle_endtag(self,t):
  if t in ('script','style','iframe','object','embed'):
   if self.skip:self.skip-=1
  elif not self.skip and t in self.allowed and t not in self.void:self.parts.append(f'</{t}>')
 def handle_data(self,s):
  if not self.skip:self.parts.append(esc(s))
 def handle_startendtag(self,t,attrs):
  self.handle_starttag(t,attrs)
  if t not in self.void:self.handle_endtag(t)
def clean_html(s):
 x=Sanitizer();x.feed(s or '');x.close();return ''.join(x.parts)
def img(path,alt,classes='',lazy=True):
 path=safe_url(path)
 if not path:return ''
 return f'<img src="{esc(path)}" alt="{esc(alt)}" class="{esc(classes)}" {"loading=lazy" if lazy else "fetchpriority=high"} decoding="async">'
def href(s):return esc(safe_url(s) or '#')
def article_url(a):return '/articles/'+a['slug']+'/'
def header(nav):
 title=S('site_title','The Behavioral Lens')
 def n(path,label,key):
  return f'<a href="{path}"'+(' aria-current="page"' if key==nav else '')+f'>{label}</a>'
 return f'<a class="skip-link" href="#main">Skip to content</a><header class="masthead"><div class="container masthead-inner"><a class="brand" href="/"><span class="brand-mark" aria-hidden="true">✺</span><span class="brand-text">{esc(title)}</span></a><nav class="navigation" aria-label="Main navigation">{n("/","Home","home")}{n("/articles/","The Writing","articles")}{n("/about/","About","about")}{n("/connect/","Connect","connect")}<a href="{href(S("portfolio_url"))}">Portfolio ↗</a></nav></div></header>'
def footer():
 return f'<footer class="footer"><div class="container"><h2>{esc(S("footer_message","Stay curious. Keep questioning."))}</h2><nav aria-label="Footer"><a href="{href(S("portfolio_url"))}">Professional portfolio ↗</a><a href="{href(S("instagram_url"))}">Instagram ↗</a><a href="{href(S("tiktok_url"))}">TikTok ↗</a><a href="/connect/">Connect</a>'+('<a href="/feed.xml">RSS</a>' if BASE else '')+f'</nav><p>© 2026 {esc(S("author","Syra Mashek"))} • Educational writing, not individualized clinical advice</p></div></footer>'
def schema_json(d):
 return json.dumps(d,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
def layout(title,desc,path,main,nav='',cover='',structured=None,typ='website',noindex=False):
 desc=desc or S('site_description')
 meta=f'<meta name="description" content="{esc(desc)}"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:type" content="{typ}"><meta property="og:site_name" content="{esc(S("site_title"))}"><meta name="twitter:card" content="summary_large_image">'
 if BASE:
  meta+=f'<link rel="canonical" href="{esc(absolute(path))}"><meta property="og:url" content="{esc(absolute(path))}">'
  if cover:meta+=f'<meta property="og:image" content="{esc(absolute(cover))}">'
  meta+='<link rel="alternate" type="application/rss+xml" title="The Behavioral Lens RSS" href="/feed.xml">'
 if noindex:meta+='<meta name="robots" content="noindex,follow">'
 else:meta+='<meta name="robots" content="index,follow,max-image-preview:large">'
 if structured:meta+=f'<script type="application/ld+json">{schema_json(structured)}</script>'
 return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title>{meta}<link rel="icon" href="/uploads/lens-eye.svg" type="image/svg+xml"><link rel="stylesheet" href="/styles/main.css"><link rel="stylesheet" href="/styles/theme.css"></head><body>{header(nav)}<main id="main">{main}</main>{footer()}</body></html>'
def output(path,source):
 p=OUT / (path.strip('/')+'/index.html' if path!="/" else 'index.html')
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(source,encoding='utf-8')
def button(link,label,secondary=False):return f'<a class="btn{" secondary" if secondary else ""}" href="{href(link)}">{esc(label)}</a>'
def meta(a):return f'<p class="meta">{esc(a.get("category"))} · {esc(dformat(a.get("date","")))}</p>'
def card(a):
 search=' '.join(str(a.get(k,'')) for k in ['title','category','summary','subtitle','body']);search=clean_text(search).lower()
 url=article_url(a)
 picture=img(a.get('cover'),a.get('cover_alt'))
 return f'<article class="article-card" data-category="{esc(a.get("category"))}" data-search="{esc(search)}">{picture}<div class="card-info">{meta(a)}<h3><a href="{url}">{esc(a.get("title"))}</a></h3><p>{esc(a.get("summary"))}</p><a class="section-link" href="{url}">Read the essay ↗</a></div></article>'
def art():return f'<div class="art-frame"><p class="art-label">The art of looking closer</p>{img(S("hero_art"),S("hero_alt"),lazy=False)}</div>'
def callout():return '<aside class="callout"><span class="spark" aria-hidden="true">✦</span><p>Good questions don’t always lead to simple answers.<br><em>That’s the interesting part.</em></p></aside>'
def base_schema(path,typ,name,description):
 d={"@context":"https://schema.org","@type":typ,"name":name,"description":description}
 if BASE:d['url']=absolute(path)
 return d

if OUT.exists():shutil.rmtree(OUT)
shutil.copytree(ROOT/'public',OUT)
(OUT/'styles/theme.css').write_text(':root{'+''.join('--'+css+':'+col+';' for key,css in [('color_ink','ink'),('color_background','paper'),('color_blush','blush'),('color_accent','accent'),('color_button','button'),('color_footer','footer')] if re.fullmatch(r'#[0-9A-Fa-f]{6}',col:=str(S(key))))+'}')
site_title=S('site_title','The Behavioral Lens')
desc=S('site_description')
site_schema=base_schema('/','WebSite',site_title,desc)
site_schema['author']={'@type':'Person','name':S('author')}
feature=next((a for a in ARTICLES if a['slug']==S('featured_slug')),ARTICLES[0] if ARTICLES else None)
home=f'<section class="hero"><div class="container hero-grid"><div><p class="eyebrow">✧ A publication by {esc(S("author"))} ✧</p><h1>{esc(S("hero_line_one"))}<em>{esc(S("hero_line_two"))}</em></h1><p class="lead">{esc(desc)}</p><div class="actions">{button("/articles/","Read the writing ↗")}{button(S("portfolio_url"),"Explore my portfolio",True)}</div><p class="hero-note">✷ Independent writing at the intersection of people &amp; systems.</p></div>{art()}</div></section>'
if feature:
 home+=f'<section class="section container"><p class="eyebrow">In focus</p><div class="section-heading"><h2>The featured <em>read.</em></h2></div><article class="featured-card">{img(feature.get("cover"),feature.get("cover_alt"))}<div>{meta(feature)}<h3>{esc(feature["title"])}</h3><p>{esc(feature["summary"])}</p>{button(article_url(feature),"Read the essay ↗")}</div></article></section>'
if ARTICLES:
 home+='<section class="section container"><div class="section-heading"><h2>From the <em>notebook.</em></h2><a class="section-link" href="/articles/">Browse all writing ↗</a></div><div class="cards">'+''.join(card(a) for a in ARTICLES[:3])+'</div></section>'
home+=callout()
output('/',layout(site_title+' | Psychology, Society & Mental Health',desc,'/',home,'home',S('hero_art'),site_schema))
categories=sorted({a.get('category','') for a in ARTICLES if a.get('category')})
lib=f'<section class="library-top"><div class="container"><p class="eyebrow">From the notebook</p><h1>Ideas worth <em>exploring.</em></h1><p class="lead">Psychology • History • Identity • Power • Society</p></div></section><section class="section container"><div class="library-controls"><div><label for="article-search">Search the writing</label><input id="article-search" type="search" placeholder="Try autism, media, Medicaid…" autocomplete="off"></div><div><label for="article-category">Topic</label><select id="article-category"><option value="">All topics</option>'+''.join(f'<option value="{esc(c)}">{esc(c)}</option>' for c in categories)+f'</select></div></div><small id="article-count" aria-live="polite">{len(ARTICLES)} articles</small><div class="cards">'+''.join(card(a) for a in ARTICLES)+'</div><p id="empty" class="empty" hidden>No articles match. Try another search or topic.</p></section><script src="/scripts/library.js" defer></script>'
output('/articles/',layout('The Writing | '+site_title,'Explore the article library: psychology, mental health, history, society and identity.','/articles/',lib,'articles'))
about=f'<section class="simple-top"><div class="container"><p class="eyebrow">Behind the lens</p><h1>{esc(S("about_title"))}</h1></div></section><section class="section container about-grid">{art()}<div class="prose">{clean_html(S("about_body"))}{button(S("portfolio_url"),"My professional portfolio ↗")}</div></section>'
output('/about/',layout('About '+S('author')+' | '+site_title,'Meet the author of The Behavioral Lens, '+S('author')+'.','/about/',about,'about',S('hero_art'),base_schema('/about/','AboutPage','About '+S('author'),desc)))
contact=[('Professional portfolio','Counseling, education & academic work',S('portfolio_url')),('Instagram','@syramashekpsychology',S('instagram_url')),('TikTok','@syramashekpsychology',S('tiktok_url')),('Email',S('email'),'mailto:'+S('email'))]
con='<section class="simple-top"><div class="container"><p class="eyebrow">Find me here</p><h1>All the <em>connections.</em></h1><p class="lead">Research lives in conversation. Here’s where to read, connect, and explore more.</p></div></section><section class="section container"><div class="connect-grid">'+''.join(f'<a class="contact-card" href="{href(u)}"><h3>{esc(t)} ↗</h3><p>{esc(d)}</p></a>' for t,d,u in contact if u)+'</div></section>'
output('/connect/',layout('Connect | '+site_title,'Connect with The Behavioral Lens and Syra Mashek.','/connect/',con,'connect'))
for a in ARTICLES:
 path=article_url(a); title=a.get('title') or 'Untitled';body=clean_html(a.get('body'))
 toc=[];used=set()
 def head_anchor(match):
  inner=match.group(1);label=clean_text(inner);sid=slugify(label);base=sid;n=2
  while sid in used:sid=f'{base}-{n}';n+=1
  used.add(sid);toc.append((sid,label));return f'<h2 id="{sid}">{inner}</h2>'
 body=re.sub(r'<h2(?:\s[^>]*)?>(.*?)</h2>',head_anchor,body,flags=re.S)
 words=len(clean_text(body).split());minutes=max(1,round(words/220))
 head=f'<section class="article-head"><div class="article-head-inner"><a class="back" href="/articles/">← All articles</a>{meta(a)}<h1>{esc(title)}</h1>'+ (f'<p class="subtitle">{esc(a["subtitle"])}</p>' if a.get('subtitle') else f'<p class="subtitle">{esc(a.get("summary"))}</p>')+f'<p class="byline">By {esc(a.get("author") or S("author"))} · {minutes} min read</p></div></section>{img(a.get("cover"),a.get("cover_alt"),"article-image",False)}'
 side='<aside class="toc" aria-label="Article contents"><h2>In this essay</h2>'+''.join(f'<a href="#{sid}">{esc(label)}</a>' for sid,label in toc)+'</aside>' if toc else ''
 bodywrap=f'<div class="article-layout"><article class="prose">{body}<div class="article-bottom"><p>Educational writing, not individualized clinical advice.</p><a class="section-link" href="/articles/">← Back to all writing</a></div></article>{side}</div>'
 seo=a.get('seo_description') or a.get('summary') or desc
 article_schema=base_schema(path,'BlogPosting',title,seo)
 article_schema.update({'headline':title,'author':{'@type':'Person','name':a.get('author') or S('author')},'datePublished':a.get('date','')[:10],'publisher':{'@type':'Organization','name':site_title},'articleSection':a.get('category')})
 if BASE and a.get('cover'):article_schema['image']=absolute(a['cover']);article_schema['mainEntityOfPage']=absolute(path)
 output(path,layout((a.get('seo_title') or title)+' | '+site_title,seo,path,head+bodywrap,'articles',a.get('cover',''),article_schema,'article'))
# A private editing service requires GitHub authorization. No public writing endpoints are exposed by this site.
editor='<section class="simple-top"><div class="container"><h1>Editorial dashboard</h1><p class="lead">Manage articles and site settings through your private Pages CMS workspace.</p><div class="actions">'+button('https://app.pagescms.org/','Open Pages CMS ↗')+'</div></div></section><section class="section container"><h2>How to publish</h2><p>Sign in with GitHub, open your Behavioral Lens repository, select an article, and save. Netlify automatically rebuilds the site when the repository is connected. Keep Draft switched on until you are ready to publish.</p></section>'
output('/editor/',layout('Editor | '+site_title,'Private editing sign-in instructions.','/editor/',editor,noindex=True))
(OUT/'404.html').write_text(layout('Page not found | '+site_title,'Page not found.','/404.html','<section class="section container"><h1>Page not found.</h1><p>That page may have moved.</p>'+button('/articles/','Browse all writing')+'</section>',noindex=True))
urls=['/','/articles/','/about/','/connect/']+[article_url(a) for a in ARTICLES]
robots='User-agent: *\nAllow: /\n'
if BASE:
 robots+='Sitemap: '+BASE+'/sitemap.xml\n'
 (OUT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+esc(absolute(u))+'</loc></url>' for u in urls)+'</urlset>')
 items=[]
 for a in ARTICLES:
  try:pub=format_datetime(datetime.fromisoformat(a['date'][:10]).astimezone())
  except Exception:pub=''
  items.append(f'<item><title>{esc(a["title"])}</title><link>{esc(absolute(article_url(a)))}</link><guid>{esc(absolute(article_url(a)))}</guid><description>{esc(a["summary"])}</description><pubDate>{esc(pub)}</pubDate></item>')
 (OUT/'feed.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>'+esc(site_title)+'</title><link>'+esc(BASE)+'</link><description>'+esc(desc)+'</description>'+''.join(items)+'</channel></rss>')
(OUT/'robots.txt').write_text(robots)
print(f'Built {len(ARTICLES)} public articles and {len(urls)} indexable pages in {OUT}.')
print('Canonical base: '+(BASE or '(not set; Netlify automatically supplies URL at build time)'))
