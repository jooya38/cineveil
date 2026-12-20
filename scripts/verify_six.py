from playwright.sync_api import sync_playwright
import sys
url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8767/'
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='msedge',headless=True)
    for w in (1440,390):
        t=b.new_page(viewport={'width':w,'height':960})
        t.set_default_timeout(60000)
        t.on('pageerror',lambda e:print('ERROR',str(e)))
        t.goto(url,wait_until='domcontentloaded')
        def btn(s):t.get_by_role('button',name=s,exact=True).first.click()
        def search():
            t.locator('input[type=search]').fill('제다이의 귀환')
            t.locator('.row').first.click()
        search()
        assert '제다이의 귀환' in t.locator('dialog h2').inner_text()
        btn('찜하기')
        t.locator('.feed article').first.wait_for()
        lang=t.get_by_label('리뷰 언어')
        assert lang.input_value()=='ko'
        t.locator('.feed article').nth(4).wait_for()
        btn('리뷰 더 보기')
        t.locator('.feed article').nth(9).wait_for()
        lang.select_option('en')
        t.get_by_text('IMDb 영어 원문',exact=False).first.wait_for()
        t.locator('.feed article').nth(2).wait_for()
        lang.select_option('ko')
        t.locator('.feed .inline').first.wait_for()
        assert t.locator('.inline').count()>0
        btn('스포 보기')
        btn('다시 가리기')
        if w==1440:t.locator('dialog').screenshot(path='docs/feed.png')
        btn('영화 대화')
        for question in ('이 작품 줄거리 간략하게 알려줘.','이 작품 비슷한 영화는 뭐 있어?'):
            t.get_by_label('영화 질문').fill(question)
            btn('질문하기')
            t.get_by_text(question,exact=True).wait_for()
        assert t.locator('.chatlog article').count()==2
        assert t.locator('.rec').count()>0
        assert '반란군' in t.locator('.chatlog article p').first.inner_text()
        assert '추천' in t.locator('.chatlog article').nth(1).inner_text()
        t.reload(wait_until='domcontentloaded')
        btn('내 영화')
        t.locator('.row').first.click()
        btn('영화 대화')
        assert t.locator('.chatlog article').count()==2
        btn('찜 해제')
        btn('닫기')
        btn('리뷰 검사')
        btn('한국어 예문')
        btn('검사하기')
        t.locator('.rule').wait_for()
        assert t.locator('.veil').count()==1
        btn('가린 문장 보기')
        assert t.get_by_text('마지막에 주인공이 죽는다.',exact=True).is_visible()
        btn('LAB')
        t.locator('.labrow summary').first.click()
        t.locator('.labrow').first.wait_for()
        assert t.locator('.labrow').count()==4
        btn('0.05')
        assert t.locator('.labrow .inline').count()==59
        t.locator('.bench button').nth(1).click()
        t.locator('.bench button').nth(2).click()
        btn('0.40')
        if w==1440:t.locator('.bench').screenshot(path='docs/compare.png')
        assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
        print(w,'passed',flush=True)
        t.close()
    b.close()

