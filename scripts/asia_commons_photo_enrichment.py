#!/usr/bin/env python3
"""Add only strongly matched, commercially reusable Wikimedia Commons photos."""
import html,json,mimetypes,re,time,urllib.parse,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SITE="https://wildsaporia-ship-it.github.io/wild-saporia/"
API="https://commons.wikimedia.org/w/api.php"
UA="WildSaporiaPhotoEnrichment/1.0 (https://wildsaporia-ship-it.github.io/wild-saporia/)"
REGIONS=("central-asia","west-asia","north-asia")
ALIASES={
"kazakhstan":["Kazakhstan","Kazakh"],"kyrgyzstan":["Kyrgyzstan","Kyrgyz"],"tajikistan":["Tajikistan","Tajik"],
"turkmenistan":["Turkmenistan","Turkmen"],"uzbekistan":["Uzbekistan","Uzbek"],"russia":["Russia","Russian","Siberia","Siberian"],
"armenia":["Armenia","Armenian"],"azerbaijan":["Azerbaijan","Azerbaijani"],"bahrain":["Bahrain","Bahraini"],
"cyprus":["Cyprus","Cypriot"],"georgia":["Georgia","Georgian"],"iraq":["Iraq","Iraqi"],"israel":["Israel","Israeli"],
"jordan":["Jordan","Jordanian"],"kuwait":["Kuwait","Kuwaiti"],"lebanon":["Lebanon","Lebanese"],"oman":["Oman","Omani"],
"palestine":["Palestine","Palestinian"],"qatar":["Qatar","Qatari"],"saudi-arabia":["Saudi Arabia","Saudi"],
"syria":["Syria","Syrian"],"turkiye":["Türkiye","Turkey","Turkish"],"united-arab-emirates":["United Arab Emirates","Emirati","UAE"],
"yemen":["Yemen","Yemeni"]}
STOP={"and","the","with","from","traditional","recipe","food","dish","style","home","cooked","cooking","of","in","on","for"}
GENERIC={"rice","soup","bread","flatbread","salad","curry","dumpling","dumplings","meat","chicken","fish","cake","pastry","plov","pilaf","noodles","stew","porridge","kebab","harissa","manti","manty","samsa","dolma","sarma","khash"}
def plain(s):return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>"," ",s or ""))).strip()
def norm(s):
 s=plain(s).lower().translate(str.maketrans({"ı":"i","ş":"s","ğ":"g","ü":"u","ö":"o","ç":"c"}))
 return re.sub(r"[^a-z0-9]+"," ",s).strip()
def slug(s):return re.sub(r"-+","-",re.sub(r"[^a-z0-9]+","-",norm(s))).strip("-")
def api(params):
 req=urllib.request.Request(API+"?"+urllib.parse.urlencode(params),headers={"User-Agent":UA,"Accept":"application/json"})
 with urllib.request.urlopen(req,timeout=35) as res:return json.loads(res.read().decode("utf-8"))
def val(meta,key):
 x=meta.get(key,{})
 return plain(x.get("value","")) if isinstance(x,dict) else ""
def allowed(lic):
 x=(lic or "").lower()
 if any(v in x for v in ("noncommercial","non-commercial","cc by-nc","cc by-nd","no derivatives")):return False
 return any(v in x for v in ("cc0","public domain","cc by ","cc by-sa","gfdl"))
def commons_files(country,dishes):
 aliases=ALIASES.get(country,[country.replace("-"," ")])
 terms=list(dict.fromkeys(d.split("(")[0].strip() for d in dishes if d.strip()))
 q="("+" OR ".join('"'+x.replace('"',"")+'"' for x in terms)+") "+" OR ".join('"'+x+'"' for x in aliases)
 try:
  data=api({"action":"query","generator":"search","gsrsearch":q,"gsrnamespace":6,"gsrlimit":50,"prop":"imageinfo","iiprop":"url|extmetadata","iiurlwidth":1200,"format":"json","formatversion":2})
  pages=data.get("query",{}).get("pages",[])
  return pages if isinstance(pages,list) else list(pages.values())
 except Exception as e:
  print("Commons search failed:",country,str(e));return []
def score(dish,country,page):
 info=(page.get("imageinfo") or [{}])[0];meta=info.get("extmetadata",{})
 combined=norm(page.get("title","")+" "+val(meta,"ImageDescription"));title=norm(page.get("title",""))
 aliases=ALIASES.get(country,[country.replace("-"," ")])
 cm=any(norm(a) in combined for a in aliases)
 tokens=[x for x in norm(dish.split("(")[0]).split() if x not in STOP and len(x)>2]
 if not tokens:return 0
 matches=[x for x in tokens if x in combined];titles=[x for x in tokens if x in title]
 if len(tokens)==1:
  if not titles or (tokens[0] in GENERIC and not cm):return 0
  return 7 if cm else (4 if tokens[0] not in GENERIC else 0)
 if len(matches)==len(tokens):return 8 if cm else 6
 if titles and cm and matches:return 6
 if len(matches)>=2 and cm:return 5
 return 0
def fetch_photo(page,country,recipe_path,dish):
 info=(page.get("imageinfo") or [{}])[0];meta=info.get("extmetadata",{})
 lic=val(meta,"LicenseShortName")
 if not allowed(lic):return None
 url=info.get("thumburl") or info.get("url")
 if not url:return None
 try:
  req=urllib.request.Request(url,headers={"User-Agent":UA})
  with urllib.request.urlopen(req,timeout=45) as res:data=res.read();mime=res.headers.get("Content-Type","").split(";")[0].lower()
  if not data or len(data)>8_000_000 or mime not in ("image/jpeg","image/png","image/webp"):return None
  if int(info.get("thumbwidth",0))<480 or int(info.get("thumbheight",0))<320:return None
  ext=mimetypes.guess_extension(mime) or Path(urllib.parse.urlparse(url).path).suffix or ".jpg"
  if ext==".jpe":ext=".jpg"
  rel=Path("assets/images/asia")/country/(slug(Path(recipe_path).stem)+ext)
  dest=ROOT/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
  return {"url":SITE+rel.as_posix(),"source":info.get("descriptionurl","https://commons.wikimedia.org/wiki/"+urllib.parse.quote(page.get("title","").replace(" ","_"))),
   "license":lic,"license_url":val(meta,"LicenseUrl") or "https://commons.wikimedia.org/wiki/Commons:Licensing",
   "author":(val(meta,"Artist") or val(meta,"Credit") or "Wikimedia Commons contributor")[:180],
   "width":int(info.get("thumbwidth",0)),"height":int(info.get("thumbheight",0)),"alt":dish+" from "+country.replace("-"," ")}
 except Exception as e:print("Download failed:",page.get("title"),str(e));return None
CSS="""
.recipe-photo{max-width:980px;margin:18px auto 28px;padding:0 20px}
.recipe-photo img,.recipe-card-photo img{display:block;width:100%;height:auto;max-height:560px;object-fit:cover;border-radius:14px}
.recipe-photo figcaption,.recipe-card-photo figcaption{font:13px/1.5 Arial,sans-serif;color:#5b665e;margin-top:8px}
.recipe-card-photo{margin:14px 0}.recipe-card-photo img{max-height:260px}
.recipe-photo a,.recipe-card-photo a{color:inherit}
"""
def add_css(doc):
 if CSS.strip() in doc:return doc
 return doc.replace("</style>",CSS+"</style>",1) if "</style>" in doc else doc.replace("</head>","<style>"+CSS+"</style></head>",1)
def figure(p,cls):
 return ('<figure class="'+cls+'"><img src="'+html.escape(p["url"],quote=True)+'" alt="'+html.escape(p["alt"],quote=True)+'" loading="lazy" decoding="async"'
 +( ' width="'+str(p["width"])+'"' if p["width"] else "")+( ' height="'+str(p["height"])+'"' if p["height"] else "")+'>'
 +'<figcaption>Photo by '+html.escape(p["author"])+' via <a href="'+html.escape(p["source"],quote=True)+'" target="_blank" rel="noopener noreferrer">Wikimedia Commons</a>; <a href="'+html.escape(p["license_url"],quote=True)+'" target="_blank" rel="noopener noreferrer">'+html.escape(p["license"])+'</a>.</figcaption></figure>')
def update_recipe(doc,p):
 fig=figure(p,"recipe-photo");hero=re.search(r'<section\b[^>]*class=["\'][^"\']*\bhero\b[^"\']*["\'][^>]*>[\s\S]*?</section>',doc,re.I)
 if hero:doc=doc[:hero.end()]+"\n"+fig+"\n"+doc[hero.end():]
 elif "<article" in doc:doc=doc.replace("<article",fig+"<article",1)
 else:doc=doc.replace("</body>",fig+"</body>",1)
 doc=add_css(doc)
 tags=[
 ('og:image','<meta property="og:image" content="'+html.escape(p["url"],quote=True)+'">'),
 ('og:image:alt','<meta property="og:image:alt" content="'+html.escape(p["alt"],quote=True)+'">'),
 ('twitter:image','<meta name="twitter:image" content="'+html.escape(p["url"],quote=True)+'">')]
 for key,tag in tags:
  pat=re.compile(r'<meta\s+(?:property|name)=["\']'+re.escape(key)+r'["\'][^>]*>',re.I)
  doc=pat.sub(tag,doc,count=1) if pat.search(doc) else doc.replace("</head>",tag+"</head>",1)
 pat=re.compile(r'(<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>)([\s\S]*?)(</script>)',re.I)
 for m in list(pat.finditer(doc)):
  try:d=json.loads(m.group(2))
  except Exception:continue
  changed=False
  if isinstance(d,dict) and d.get("@type")=="Recipe":d["image"]=[p["url"]];changed=True
  elif isinstance(d,dict) and isinstance(d.get("@graph"),list):
   for node in d["@graph"]:
    if isinstance(node,dict) and node.get("@type")=="Recipe":node["image"]=[p["url"]];changed=True
  if changed:
   doc=doc[:m.start()]+m.group(1)+json.dumps(d,ensure_ascii=False,separators=(",",":"))+m.group(3)+doc[m.end():];break
 return doc
def update_hub(doc,photos):
 def replace_section(m):
  sec=m.group(0);link=re.search(r'<a\b[^>]*href=["\']([^"\']+\.html)["\'][^>]*>',sec,re.I)
  if not link:return sec
  href=Path(urllib.parse.unquote(link.group(1))).name;p=photos.get(href)
  if not p or "recipe-card-photo" in sec:return sec
  h2=re.search(r'</h2>',sec,re.I)
  return sec[:h2.end()]+"\n"+figure(p,"recipe-card-photo")+sec[h2.end():] if h2 else sec
 doc=re.sub(r'<section\b[^>]*class=["\'][^"\']*\brecipe\b[^"\']*["\'][^>]*>[\s\S]*?</section>',replace_section,doc,flags=re.I)
 if photos:
  doc=add_css(doc);first=next(iter(photos.values()))
  tag='<meta property="og:image" content="'+html.escape(first["url"],quote=True)+'">'
  doc=re.sub(r'<meta\s+property=["\']og:image["\'][^>]*>',tag,doc,count=1,flags=re.I) if re.search(r'property=["\']og:image["\']',doc,re.I) else doc.replace("</head>",tag+"</head>",1)
 return doc
def main():
 report={"source":"Wikimedia Commons","license_filter":"CC0, public domain, CC BY, CC BY-SA and GFDL only; non-commercial and no-derivatives excluded","countries":[],"images_added":0,"recipes_without_verified_image":[]}
 for region in REGIONS:
  root=ROOT/"continents"/"regions"/region/"countries"
  if not root.exists():continue
  for hub_path in sorted(root.glob("*/*.html")):
   country=hub_path.parent.name
   if hub_path.name!=country+".html":continue
   hub=hub_path.read_text(encoding="utf-8");recipes=[]
   for m in re.finditer(r'<section\b[^>]*class=["\'][^"\']*\brecipe\b[^"\']*["\'][^>]*>[\s\S]*?</section>',hub,re.I):
    sec=m.group(0);h2=re.search(r'<h2[^>]*>([\s\S]*?)</h2>',sec,re.I);link=re.search(r'<a\b[^>]*href=["\']([^"\']+\.html)["\'][^>]*>',sec,re.I)
    if not h2 or not link:continue
    dish=plain(h2.group(1));href=Path(urllib.parse.unquote(link.group(1))).name;path=hub_path.parent/href
    if not path.exists():continue
    page=path.read_text(encoding="utf-8")
    if re.search(r'<img\b',page,re.I) or re.search(r'url\(\s*["\']?https?://',page,re.I):continue
    recipes.append({"dish":dish,"href":href,"path":path,"html":page})
   result={"country":country,"region":region,"candidates":len(recipes),"images_added":0,"skipped":[]}
   if not recipes:report["countries"].append(result);continue
   candidates=commons_files(country,[r["dish"] for r in recipes]);time.sleep(.3);used=set();photos={}
   for recipe in recipes:
    ranked=sorted(((score(recipe["dish"],country,p),p) for p in candidates),key=lambda x:x[0],reverse=True)
    candidate=next((p for s,p in ranked if s>=4 and p.get("title") not in used and allowed(val((p.get("imageinfo") or [{}])[0].get("extmetadata",{}),"LicenseShortName"))),None)
    photo=fetch_photo(candidate,country,str(recipe["path"].relative_to(ROOT)),recipe["dish"]) if candidate else None
    if not photo:
     reason="No confident dish-specific Commons image with an approved license"
     result["skipped"].append({"dish":recipe["dish"],"reason":reason});report["recipes_without_verified_image"].append({"country":country,"dish":recipe["dish"],"reason":reason});continue
    used.add(candidate.get("title",""));recipe["path"].write_text(update_recipe(recipe["html"],photo),encoding="utf-8")
    photos[recipe["href"]]=photo;result["images_added"]+=1;report["images_added"]+=1
   if photos:hub_path.write_text(update_hub(hub,photos),encoding="utf-8")
   report["countries"].append(result);print(country,":",result["images_added"],"photos added;",len(result["skipped"]),"skipped")
 report["recipes_without_verified_image_count"]=len(report["recipes_without_verified_image"])
 out=ROOT/"reports"/"asia-photo-enrichment.json";out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
 print("Total photos:",report["images_added"],"Missing verified photos:",report["recipes_without_verified_image_count"])
if __name__=="__main__":main()
