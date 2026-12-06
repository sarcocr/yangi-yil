"""Browser e2e. Start first: SARCO_DEV_AUTH=1 PORT=8767 DB_PATH=/tmp/e2e.db python3 -m sarco.server  (fresh DB)
Then: python3 e2e.py   (screenshots go to $E2E_OUT or a temp dir)"""
import sys
from playwright.sync_api import sync_playwright
import os,tempfile
S=os.environ.get("E2E_OUT") or tempfile.mkdtemp()
from PIL import Image, ImageDraw
for i,c in enumerate([(220,60,80),(60,160,220),(90,200,120),(240,180,60)]):
    im=Image.new("RGB",(600,800),c); ImageDraw.Draw(im).ellipse((150,200,450,500),fill=(255,255,255)); im.save(f"{S}/p{i}.jpg")
B="http://127.0.0.1:8767/index.html"; errs=[]
with sync_playwright() as p:
    b=p.chromium.launch()
    def page(uid,name):
        c=b.new_context(viewport={"width":390,"height":844}); pg=c.new_page()
        pg.on("pageerror",lambda e:errs.append(str(e))); pg.on("console",lambda m: errs.append("console:"+m.text) if m.type=="error" else None)
        return pg,f"{B}?dev={uid}:{name}"
    o,ou=page(601,"Madina"); o.goto(ou+"#tree"); o.wait_for_selector("#nm"); o.fill("#nm","Madina"); o.click("text=Archani yaratish"); o.wait_for_selector("text=Madina")
    o.goto(ou+"#game"); o.wait_for_selector(".opt")
    for i in range(12): o.click(".opt >> nth=0"); o.wait_for_timeout(60)
    o.wait_for_selector("input[readonly]"); code=o.input_value("input[readonly]").split("tree_")[-1]; print("code",code)
    for uid,name,k in [(602,"Laylo",12),(603,"Sardor",6),(604,"Aziza",1),(605,"Bobur",6),(606,"Zulfiya",9)]:
        f,fu=page(uid,name); f.goto(f"{fu}&code={code}"); f.wait_for_selector(".opt")
        for i in range(12): f.click(".opt >> nth=%d"%(0 if i<k else 1)); f.wait_for_timeout(50)
        f.wait_for_selector(".big"); print(name,"->",f.inner_text(".big"))
    o.goto(ou+"#tree"); o.reload(); o.wait_for_selector(".toy")
    ys={}
    for g in o.query_selector_all(".toy"):
        bb=g.bounding_box(); nm=g.query_selector("text").text_content(); ys[nm]=bb["y"]
    print("toy y (smaller = higher):",{k:round(v) for k,v in ys.items()})
    assert ys["Laylo"]<ys["Zulfiya"]<ys["Sardor"]<ys["Aziza"], ys
    assert abs(ys["Sardor"]-ys["Bobur"])<2
    o.screenshot(path=f"{S}/s_tree.png")
    # greetings
    o.goto(ou+"#tabrik"); o.wait_for_selector("#gn"); o.fill("#gn","Madina"); o.click("text=Yaratish") if o.query_selector("text=Yaratish") else None
    btn=o.locator("button.b",has_text="Yaratish"); 
    if btn.count()==0: print([x.inner_text() for x in o.query_selector_all("button.b")])
    else: btn.first.click()
    o.wait_for_selector(".tpl button", timeout=8000); o.wait_for_selector("img[download], a[download]", timeout=15000)
    print("designs:",o.locator(".tpl button").count())
    o.locator(".tpl button").nth(2).click(); o.wait_for_timeout(1500)
    o.locator(".tpl button").nth(9).click(); o.wait_for_function("document.querySelector('.tpl button.on')&&document.querySelector('.tpl button.on').textContent.startsWith('10.')"); o.wait_for_timeout(1500)
    o.screenshot(path=f"{S}/s_card.png",full_page=False)
    # museum
    o.goto(ou+"#mus"); o.wait_for_selector("#stage"); o.set_input_files("#ph",[f"{S}/p{i}.jpg" for i in range(4)]); o.wait_for_timeout(500)
    o.screenshot(path=f"{S}/s_mus1.png")
    st=o.locator("#stage").bounding_box(); o.mouse.move(st["x"]+200,st["y"]+170); o.mouse.down(); o.mouse.move(st["x"]+80,st["y"]+170,steps=8); o.mouse.up(); o.wait_for_timeout(700)
    o.screenshot(path=f"{S}/s_mus2.png")
    print("rotation after drag:",o.evaluate("MU.a"))
    o.evaluate("MU.a=0;MU.v=0;MU.idle=-99999;muApply()"); o.wait_for_timeout(200); o.screenshot(path=f"{S}/s_mus3.png"); o.mouse.click(st["x"]+st["width"]/2,st["y"]+st["height"]/2); o.wait_for_timeout(300); print("zoom overlay:",o.locator(".zoom").count())
    print("errors:",errs); b.close()
