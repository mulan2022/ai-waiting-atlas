from pathlib import Path
from playwright.sync_api import sync_playwright
import csv, os, tempfile
with tempfile.TemporaryDirectory() as output, sync_playwright() as p:
 base = Path(output)
 b=p.chromium.launch(channel=os.environ.get('BROWSER_CHANNEL'),headless=True)
 page=b.new_page(viewport={'width':1250,'height':864},accept_downloads=True)
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('request',lambda r:errors.append(r.url) if r.url.startswith('http') else None)
 page.goto((Path(__file__).resolve().parents[1]/'index.html').as_uri())
 page.add_style_tag(content='html{scroll-behavior:auto!important}')
 print('initial',errors,page.locator('#mapCount').text_content(),flush=True)
 page.select_option('#kind','未发信')
 assert page.locator('#shortId option').count()==47
 assert page.locator('figure').count()==10
 assert page.evaluate("new Set(Array.from(document.querySelectorAll('[id]'),x=>x.id)).size===document.querySelectorAll('[id]').length")
 assert page.evaluate("Object.keys(D.short).length===96 && Object.keys(D.runs).length===24")
 assert page.locator('#map button').count()==12
 page.locator('#schedule button').last.click()
 print('sparse',page.locator('#mapCount').text_content())
 page.locator('#map button').first.click()
 assert page.locator('#pace').input_value()=='S'
 page.locator('#silent').check()
 assert page.evaluate("""()=>Object.entries(D.runs).every(([id,r])=>{switchRun(id);return document.querySelectorAll('#dialogue .bubble, #dialogue .quiet').length===r.length+1&&r.every(a=>!a[1]||document.getElementById('dialogue').textContent.includes(a[1]))})""")
 page.locator('#mode button').last.click()
 print(page.locator('#overviewRead').text_content())
 page.select_option('#period','0');page.select_option('#layer','final');page.select_option('#pills select','思念')
 page.locator('#curves input').press('End')
 for _ in range(5):page.locator('#curves input').press('ArrowLeft')
 print('time',page.locator('#moment').text_content())
 assert '08:12' in page.locator('#moment').text_content()
 for name in ['saveDetail','saveOverview','csv']:
  with page.expect_download(timeout=4000) as ev:page.locator('#'+name).click()
  download=ev.value
  path=base/download.suggested_filename
  download.save_as(path)
  print(name,path.stat().st_size,flush=True)
  if name=='csv':assert len(list(csv.reader(path.open(encoding='utf-8-sig'))))==28
 for width in [1250,800,650,390,320]:
  page.set_viewport_size({'width':width,'height':850});page.wait_for_timeout(100)
  assert page.evaluate('document.documentElement.scrollWidth')<=width
  if width==390:
   page.locator('#letters').evaluate('(e)=>e.scrollIntoView()')
   page.screenshot(path=base/'mapshot.png')
 print('chart choices',page.evaluate("""()=> {let count=0;for(let w of Object.keys(D.data.J56)){choose(w);if($('curves').innerHTML.includes('NaN'))throw Error(w);count++}return count}"""))
 assert 'NaN' not in page.locator('#readingExample').inner_text()
 print('errors',errors)
 assert not errors
 b.close()
