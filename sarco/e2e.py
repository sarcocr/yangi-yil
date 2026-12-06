from playwright.sync_api import sync_playwright
B="http://127.0.0.1:8767/index.html"
errs=[]
with sync_playwright() as p:
    b=p.chromium.launch()
    def page(uid,name):
        c=b.new_context(viewport={"width":390,"height":844}); pg=c.new_page()
        pg.on("pageerror",lambda e:errs.append(str(e))); return pg,f"{B}?dev={uid}:{name}"
    o,ou=page(501,"Madina"); o.goto(ou+"#tree"); o.wait_for_selector("#nm")
    o.fill("#nm","<b>Madina</b>"); o.click("text=Archani yaratish"); o.wait_for_timeout(400)
    print("xss name rejected:", o.inner_text("#fe") if o.query_selector("#fe") else "created?")
    o.fill("#nm","Madina"); o.click("text=Archani yaratish"); o.wait_for_selector("text=Madina")
    o.goto(ou+"#game"); o.wait_for_selector(".opt")
    for i in range(12): o.click(".opt >> nth=0"); o.wait_for_timeout(60)
    o.wait_for_selector("input[readonly]"); link=o.input_value("input[readonly]"); print("link",link)
    code=link.split("tree_")[1]
    f,fu=page(502,"Laylo"); f.goto(f"{fu}&code={code}"); f.wait_for_selector(".opt")
    f.screenshot(path="/home/claude/work/e2e_q.png")
    for i in range(12): f.click(".opt >> nth=%d"%(0 if i<9 else 1)); f.wait_for_timeout(60)
    f.wait_for_selector(".big"); print("friend result:",f.inner_text(".big"),f.inner_text(".c p.s"))
    f.screenshot(path="/home/claude/work/e2e_res.png")
    o.goto(ou+"#res"); o.wait_for_selector(".row"); print("leaderboard:",o.inner_text(".row").replace("\n"," "))
    o.goto(ou+"#dec"); o.screenshot(path="/home/claude/work/e2e_dec.png")
    o.goto(ou+"#wish"); o.wait_for_selector("#wt"); o.fill("#wt","<img src=x onerror=alert(1)>"); o.click("text=Qutiga solish"); o.wait_for_selector(".row")
    print("wish row text:", o.inner_text(".row").strip(), "| imgs injected:", o.locator("main img").count())
    o.screenshot(path="/home/claude/work/e2e_wish.png"); o.goto(ou+"#tree"); o.reload(); o.wait_for_selector("text=Madina"); print("persist after reload ok; xss/page errors:",errs)
    # friend replays blocked
    f.goto(f"{fu}&code={code}"); f.wait_for_selector("text=allaqachon"); print("replay blocked ok")
    b.close()
