from playwright.sync_api import sync_playwright
from pathlib import Path
import csv, io
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge')
    for url in ['http://127.0.0.1:8770/',Path('.local/CineVeil-60.html').resolve().as_uri()]:
        t=b.new_page()
        t.set_default_timeout(6000)
        t.route('**/save',lambda route:route.fulfill(json={}))
        t.goto(url)
        t.locator('#target').wait_for()
        assert t.locator('#jump button').count()==60
        t.keyboard.press('2')
        t.locator('.done').first.wait_for(state='attached')
        t.reload()
        t.locator('.done').first.wait_for(state='attached')
        with t.expect_download() as event:t.locator('header a').click()
        rows=list(csv.DictReader(event.value.path().open(encoding='utf-8-sig')))
        assert len(rows)==60 and any(x['label']=='애매' for x in rows)
        print('ok',len(rows))
        t.close()
    b.close()

