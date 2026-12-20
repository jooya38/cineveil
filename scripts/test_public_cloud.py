"""Anonymous browser test. Deny local inference and any temporary tunnels."""
from playwright.sync_api import sync_playwright
from urllib.parse import urlsplit
import time,sys
url=sys.argv[1] if len(sys.argv)>1 else 'https://cineveil-lab.vercel.app/'
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='msedge',headless=True)
    tab=b.new_page(service_workers='block')
    tab.set_default_timeout(190000)
    blocked=[]
    events=[]
    def route(r):
        host=urlsplit(r.request.url).hostname or ''
        if host in ('localhost','::1','0.0.0.0','127.0.0.1') or host.endswith('.trycloudflare.com'):
            blocked.append(host)
            r.abort()
        else:r.continue_()
    tab.route('**/*',route)
    tab.on('response',lambda r:events.append((r.request.method,r.status)) if '.hf.space/gradio_api/call/' in r.url else None)
    tab.goto(url,wait_until='domcontentloaded')
    def click(label):
        tab.get_by_role('button',name=label,exact=True).first.click()
    click('리뷰 검사')
    tab.locator('main textarea').fill('오늘 '+str(int(time.time()))+'번째 기록. 코브는 팽이를 돌리고 아이들을 만나러 간다. 마지막에 주인공이 죽는다.')
    click('검사하기')
    tab.wait_for_function("document.querySelector('main .sentence') || document.querySelector('#live-status')?.textContent.includes('저장된 시연')")
    text=tab.locator('main .review').inner_text()
    print(tab.locator('#live-status').inner_text(),events,flush=True)
    assert 'CPU 실시간' in text or 'GPU 실시간' in text,text[:320]
    assert '한영 혼합' in text and 'Qwen3' in text and '검색 근거 보기' in text,text[:380]
    assert ('POST',200) in events and ('GET',200) in events
    events.clear()
    tab.reload(wait_until='domcontentloaded')
    tab.locator('input[type=search]').fill('인셉션')
    tab.locator('.row').first.click()
    click('영화 대화')
    tab.get_by_label('영화 질문').fill('감독과 장르를 함께 알려줘')
    click('질문하기')
    tab.locator('.chatlog').get_by_text('Christopher Nolan',exact=False).first.wait_for()
    assert ('POST',200) in events and ('GET',200) in events and not blocked,(events,blocked)
    print('Verified anonymous cloud review and chat',events,'local requests',blocked)
    b.close()
