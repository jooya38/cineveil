from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='msedge',headless=True)
    for w in (1440,390):
        p=browser.new_page(viewport={'width':w,'height':1080})
        p.goto('http://127.0.0.1:8767/',wait_until='domcontentloaded')
        def click(s):
            p.get_by_role('button',name=s,exact=True).click()
        p.locator('header').get_by_text('리뷰 검사').click()
        click('영어 예문')
        click('검사하기')
        p.get_by_text('3문장 중 1개 가림 대상').wait_for(timeout=90000)
        assert not p.get_by_text('In the end,',exact=False).count()
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        if w==1440:p.screenshot(path='docs/review.png',full_page=True)
        click('가린 문장 보기')
        assert p.get_by_text('In the end,',exact=False).is_visible()
        click('다시 가리기')
        p.locator('.review input[type=range]').fill('5')
        assert p.locator('.veil').count()==3
        click('다른 리뷰 검사')
        click('한국어 예문')
        click('검사하기')
        p.locator('.sentence').first.wait_for()
        assert p.locator('.sentence').count()==3
        click('탐색')
        click('작품 보기')
        p.locator('dialog').get_by_text('리뷰 검사',exact=True).click()
        p.locator('dialog textarea').fill('Hi. '*13)
        click('검사하기')
        p.get_by_text('문장이 12개를 넘습니다.',exact=False).wait_for()
        print(w,'passed')
        p.close()
    browser.close()

