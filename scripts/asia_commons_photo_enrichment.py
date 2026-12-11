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
"turkmenistan":["Turkmenistan","Turkmen"],"uzbekistan":["Uzbekistan","Uzbek"],"russia":["Russia","Russian","Siberia","Siberian","Buryatia","Buryat"],
"armenia":["Armenia","Armenian"],"azerbaijan":["Azerbaijan","Azerbaijani"],"bahrain":["Bahrain","Bahraini"],
"cyprus":["Cyprus","Cypriot"],"georgia":["Georgia","Georgian"],"iraq":["Iraq","Iraqi"],"israel":["Israel","Israeli"],
"jordan":["Jordan","Jordanian"],"kuwait":["Kuwait","Kuwaiti"],"lebanon":["Lebanon","Lebanese"],"oman":["Oman","Omani"],
"palestine":["Palestine","Palestinian"],"qatar":["Qatar","Qatari"],"saudi-arabia":["Saudi Arabia","Saudi"],
"syria":["Syria","Syrian"],"turkiye":["Türkiye","Turkey","Turkish"],"united-arab-emirates":["United Arab Emirates","Emirati","UAE"],
"yemen":["Yemen","Yemeni"]}
STOP={"and","the","with","from","traditional","recipe","food","dish","style","home","cooked","cooking","of","in","on","for","kazakh","kyrgyz","tajik","turkmen","uzbek","armenian","azerbaijani","bahraini","cypriot","georgian","iraqi","israeli","jordanian","kuwaiti","lebanese","omani","palestinian","qatari","saudi","syrian","turkish","emirati","yemeni","russian","siberian"}
GENERIC={"rice","soup","bread","flatbread","salad","curry","dumpling","dumplings","meat","chicken","fish","cake","pastry","plov","pilaf","noodles","stew","porridge","kebab","harissa","manti","manty","samsa","dolma","sarma","khash","machboos","majboos","harees","thareed","tharid","falafel","baklava","kibbeh","maftoul","knafeh","kunafa","mishkak","shuwa","jareesh","shorbat","shorabet","adas","pirozhki","buuz","luqaimat","yabrak","yaprak","mujaddara","mujadara","mujaddarah","tabbouleh","shawarma","kabsa","mandi"}
SYNONYMS={
"kazakh-plov":["Kazakh pilaf","Kazakh palaw","plov"],
"kuyrdak":["Kuurdak","Kuyrdak"],
"boorsok":["Boorsok bread","Boorsok"],
"kuurdak":["Kuyrdak","Kuurdak"],
"kyrgyz-lagman":["Lagman","Laghman"],
"kyrgyz-manty":["Manty","Manti"],
"shurbo":["Shurpa","Shorba","Shurbo"],
"dogroma":["Dograma soup","Dograma"],
"gutap":["Turkmen gutap","Gutap pie","Gutap"],
"ishlekli":["Ishlekli meat pie","Ishlekli"],
"pishme":["Pishme sweet","Pişme","Pishme"],
"turkmen-plov":["Turkmen pilaf","Turkmen palaw","Plov"],
"achichuk":["Achik-chuchuk","Uzbek tomato salad","Achichuk"],
"yarpaq-dolma":["Azerbaijani grape-leaf dolma","Yarpaq dolma","Dolma"],
"bahraini-machboos":["Machboos","Majboos","Bahraini rice"],
"khanfaroush":["Khanfaroosh","Bahraini cake","Khanfaroush"],
"muhammar":["Bahraini sweet rice","Muhamar","Muhammar"],
"salona-dajaj":["Chicken salona","Salona dajaj","Salona"],
"afelia":["Afelia","Cypriot pork afelia","Cypriot afelia"],
"kolokotes":["Kolokotes pumpkin pastry","Kolokotes"],
"ofto-kleftiko":["Cypriot kleftiko","Kleftiko","Ofto kleftiko"],
"kubbat-mosul":["Kibbeh Mosul","Mosul kubba","Kubbat Mosul"],
"shorabet-adas":["Shorbat Adas","Shorbet Adas","Jordanian lentil soup"],
"gers-ogaily":["Gers Ogaili","Kuwaiti saffron cake","Gers Ogaily"],
"jireesh":["Jareesh","Kuwaiti cracked wheat","Jireesh"],
"margoog":["Marqooq","Marqouq","Margoog"],
"mutabbaq-samak":["Kuwaiti fish rice","Mutabbaq Samak"],
"kibbeh-bil-sayniyeh":["Baked kibbeh","Kibbeh bil sayniyeh"],
"mashuai":["Omani kingfish","Mashuai"],
"mishkak":["Omani grilled skewers","Mishkak"],
"omani-majboos":["Omani rice","Majboos","Machboos"],
"omani-shuwa":["Omani Shuwa","Shuwa"],
"knafeh-nabulsi":["Nabulsi knafeh","Nabulsi kunafa","Knafeh"],
"maftoul":["Palestinian couscous","Maftoul"],
"sumagiyyeh":["Gaza sumac stew","Sumac stew","Sumagiyyeh"],
"luqaimat":["Luqaimat dessert","Luqaimat"],
"qatari-machboos":["Qatari rice","Machboos","Majboos"],
"thareed":["Tharid","Thareed"],
"jareesh":["Saudi cracked wheat","Jareesh"],
"klija":["Kleicha","Qassim date cookies","Klija"],
"marqooq":["Marqouq","Saudi flatbread stew","Marqooq"],
"saudi-kabsa":["Saudi kabsa","Chicken kabsa","Kabsa"],
"yabrak":["Yaprak","Stuffed vine leaves","Yabrak"],
"emirati-harees":["Harees","Emirati harees"],
"emirati-machboos":["Emirati rice","Machboos","Majboos"],
"regag-bread":["Rigag","Emirati regag","Regag"],
"saltah":["Yemeni saltah","Salta","Saltah"],
"buryat-buuz":["Buryat dumplings","Buuz","Buryat buuz"],
"siberian-pirozhki":["Pirozhki","Piroshki","Siberian pirozhki"]
}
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
def commons_files(dish,country):
 aliases=ALIASES.get(country,[country.replace("-"," ")])
 core=dish.split("(")[0].strip()
 terms=list(dict.fromkeys([core]+SYNONYMS.get(slug(core),[])))[:4]
 last=[]
 for term in terms:
  for alias in [aliases[0],""]:
   q='"'+term.replace('"',"")+'"'+((" "+alias) if alias else "")
   try:
    data=api({"action":"query","generator":"search","gsrsearch":q,"gsrnamespace":6,"gsrlimit":20,"prop":"imageinfo","iiprop":"url|extmetadata","iiurlwidth":1200,"format":"json","formatversion":2})
    pages=data.get("query",{}).get("pages",[])
    pages=pages if isinstance(pages,list) else list(pages.values())
    last=pages
    if any(score(dish,country,p)>=4 for p in pages):return pages
   except Exception as e:print("Commons search failed:",country,dish,str(e))
   time.sleep(.12)
 return last
def score(dish,country,page):
 info=(page.get("imageinfo") or [{}])[0];meta=info.get("extmetadata",{})
 combined=norm(page.get("title","")+" "+val(meta,"ImageDescription"));title=norm(page.get("title",""))
 aliases=ALIASES.get(country,[country.replace("-"," ")])
 cm=any(norm(a) in combined for a in aliases)
 core=dish.split("(")[0].strip()
 terms=[core]+SYNONYMS.get(slug(core),[])
 best=0
 for term in terms:
  tokens=[x for x in norm(term).split() if x not in STOP and len(x)>2]
  if not tokens:continue
  matches=[x for x in tokens if x in combined];titles=[x for x in tokens if x in title]
  value=0
  if len(tokens)==1:
   if titles and (tokens[0] not in GENERIC or cm):value=7 if cm else (4 if tokens[0] not in GENERIC else 0)
  elif len(matches)==len(tokens):value=8 if cm else (4 if all(x not in GENERIC for x in tokens) else 0)
  elif titles and cm and matches:value=6
  elif len(matches)>=2 and cm:value=5
  best=max(best,value)
 return best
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
 by_stem={slug(Path(name).stem):photo for name,photo in photos.items()}
 def replace_section(m):
  sec=m.group(0)
  if "recipe-card-photo" in sec:return sec
  h2=re.search(r'<h2[^>]*>([\s\S]*?)</h2>',sec,re.I)
  if not h2:return sec
  key=slug(plain(h2.group(1)).split("(")[0])
  photo=by_stem.get(key)
  if not photo:return sec
  return sec[:h2.end()]+"\n"+figure(photo,"recipe-card-photo")+sec[h2.end():]
 doc=re.sub(r'<section\b[^>]*class=["\'][^"\']*\brecipe\b[^"\']*["\'][^>]*>[\s\S]*?</section>',replace_section,doc,flags=re.I)
 if photos:
  doc=add_css(doc);first=next(iter(photos.values()))
  tag='<meta property="og:image" content="'+html.escape(first["url"],quote=True)+'">'
  doc=re.sub(r'<meta\s+property=["\']og:image["\'][^>]*>',tag,doc,count=1,flags=re.I) if re.search(r'property=["\']og:image["\']',doc,re.I) else doc.replace("</head>",tag+"</head>",1)
  alt='<meta property="og:image:alt" content="'+html.escape(first["alt"],quote=True)+'">'
  doc=re.sub(r'<meta\s+property=["\']og:image:alt["\'][^>]*>',alt,doc,count=1,flags=re.I) if re.search(r'property=["\']og:image:alt["\']',doc,re.I) else doc.replace("</head>",alt+"</head>",1)
  tw='<meta name="twitter:image" content="'+html.escape(first["url"],quote=True)+'">'
  doc=re.sub(r'<meta\s+name=["\']twitter:image["\'][^>]*>',tw,doc,count=1,flags=re.I) if re.search(r'name=["\']twitter:image["\']',doc,re.I) else doc.replace("</head>",tw+"</head>",1)
 return doc
def main():
 report={"source":"Wikimedia Commons","license_filter":"CC0, public domain, CC BY, CC BY-SA and GFDL only; non-commercial and no-derivatives excluded","countries":[],"images_added":0,"existing_images":0,"hub_card_images_added":0,"recipes_without_verified_image":[]}
 for region in REGIONS:
  root=ROOT/"continents"/"regions"/region/"countries"
  if not root.exists():continue
  for hub_path in sorted(root.glob("*/*.html")):
   country=hub_path.parent.name
   if hub_path.name!=country+".html":continue
   hub=hub_path.read_text(encoding="utf-8")
   recipes=[];photos={}
   for path in sorted(hub_path.parent.glob("*.html")):
    if path==hub_path:continue
    page=path.read_text(encoding="utf-8")
    match=re.search(r'<h1[^>]*>([\s\S]*?)</h1>',page,re.I)
    dish=plain(match.group(1)) if match else plain(path.stem.replace("-"," "))
    img=re.search(r'<img\b([^>]*)>',page,re.I)
    if img:
     attrs=img.group(1)
     src=re.search(r'\bsrc=["\']([^"\']+)["\']',attrs,re.I)
     cap=re.search(r'<figcaption>Photo by ([\s\S]*?) via <a href=["\']([^"\']+)["\'][^>]*>Wikimedia Commons</a>; <a href=["\']([^"\']+)["\'][^>]*>([\s\S]*?)</a>',page,re.I)
     if src and cap:
      photos[path.name]={"url":src.group(1),"source":cap.group(2),"license_url":cap.group(3),"license":plain(cap.group(4)),"author":plain(cap.group(1)),"width":int(re.search(r'\bwidth=["\'](\d+)',attrs,re.I).group(1)) if re.search(r'\bwidth=["\'](\d+)',attrs,re.I) else 0,"height":int(re.search(r'\bheight=["\'](\d+)',attrs,re.I).group(1)) if re.search(r'\bheight=["\'](\d+)',attrs,re.I) else 0,"alt":re.search(r'\balt=["\']([^"\']+)',attrs,re.I).group(1) if re.search(r'\balt=["\']([^"\']+)',attrs,re.I) else dish}
      report["existing_images"]+=1
     continue
    if re.search(r'url\(\s*["\']?https?://',page,re.I):continue
    if dish:recipes.append({"dish":dish,"href":path.name,"path":path,"html":page})
   result={"country":country,"region":region,"candidates":len(recipes),"existing_images":len(photos),"images_added":0,"hub_card_images_added":0,"skipped":[]}
   used={urllib.parse.unquote(p["source"].rsplit("/",1)[-1]).replace("_"," ") for p in photos.values()}
   for recipe in recipes:
    candidates=commons_files(recipe["dish"],country)
    ranked=sorted(((score(recipe["dish"],country,p),p) for p in candidates),key=lambda x:x[0],reverse=True)
    candidate=next((p for s,p in ranked if s>=4 and p.get("title") not in used and allowed(val((p.get("imageinfo") or [{}])[0].get("extmetadata",{}),"LicenseShortName"))),None)
    photo=fetch_photo(candidate,country,str(recipe["path"].relative_to(ROOT)),recipe["dish"]) if candidate else None
    if not photo:
     reason="No confident dish-specific Commons image with an approved license"
     result["skipped"].append({"dish":recipe["dish"],"reason":reason})
     report["recipes_without_verified_image"].append({"country":country,"dish":recipe["dish"],"reason":reason})
     continue
    used.add(candidate.get("title",""))
    recipe["path"].write_text(update_recipe(recipe["html"],photo),encoding="utf-8")
    photos[recipe["href"]]=photo
    result["images_added"]+=1;report["images_added"]+=1
   before=hub.count('class="recipe-card-photo"')
   if photos:
    hub_updated=update_hub(hub,photos)
    result["hub_card_images_added"]=max(0,hub_updated.count('class="recipe-card-photo"')-before)
    report["hub_card_images_added"]+=result["hub_card_images_added"]
    if hub_updated!=hub:hub_path.write_text(hub_updated,encoding="utf-8")
   report["countries"].append(result)
   print(country,":",result["existing_images"],"existing;",result["images_added"],"new;",result["hub_card_images_added"],"hub photos;",len(result["skipped"]),"still missing")
 report["recipes_without_verified_image_count"]=len(report["recipes_without_verified_image"])
 out=ROOT/"reports"/"asia-photo-enrichment.json";out.parent.mkdir(parents=True,exist_ok=True)
 out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
 print("Total existing:",report["existing_images"],"new:",report["images_added"],"hub cards:",report["hub_card_images_added"],"missing:",report["recipes_without_verified_image_count"])
if __name__=="__main__":main()
