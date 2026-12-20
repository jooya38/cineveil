from playwright.sync_api import sync_playwright
from pathlib import Path
Path('docs').mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    for w in [1440,390]:
        page=browser.new_page(viewport={'width':w,'height':950})
        page.goto('http://127.0.0.1:8767/')
        page.locator('.posters button').first.wait_for()
        def shot(name):
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            if w>400:
                page.screenshot(path='docs/'+name+'.png')
        page.wait_for_function('Array.from(document.querySelectorAll(".hero img,.posters img")).filter(i=>i.naturalWidth>0).length===6')
        shot('home')
        page.locator('input[type=search]').fill('기생충')
        page.locator('.row').first.click()
        page.get_by_text('내 영화에 담기').click()
        page.keyboard.press('Escape')
        page.reload()
        page.get_by_text('내 영화',exact=True).click()
        assert page.locator('.row').count()==1
        page.get_by_text('LAB',exact=True).click()
        page.get_by_text('1 / 14',exact=True).wait_for()
        shot('lab')
        for n,tp in [('0.05',13),('0.10',4),('0.40',1)]:
            page.get_by_role('button',name=n).click()
            assert page.locator('.hit').count()==tp
        print(w,'passed')
        page.close()
    browser.close()



