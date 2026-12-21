from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='msedge',headless=True)
    for demo, selector in [('reviews','.present .inline'),('ko','textarea'),('rag','textarea'),('chat','.present input[aria-label="영화 질문"]'),('lab','input[type=range]')]:
        p = browser.new_page(viewport={'width':1280,'height':720})
        p.goto('https://cineveil-lab.vercel.app/?demo='+demo,wait_until='domcontentloaded')
        el=p.locator(selector).first
        el.wait_for(state='visible',timeout=16000)
        print(demo,el.bounding_box()['y'],el.input_value()[:20] if selector=='textarea' else el.inner_text(),flush=True)
        if demo=='reviews':
            el.click()
            assert el.get_attribute('aria-expanded')=='true'
        p.close()
    browser.close()
