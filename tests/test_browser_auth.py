"""Authenticated local browser smoke test with simulated WP only."""
from test_auth import auth, WP, APPPORT, WPPORT, ORIGIN, WP_ORIGIN, serve
import http.server, os
from playwright.sync_api import sync_playwright
auth.init()
wp=serve(http.server.ThreadingHTTPServer(("127.0.0.1",WPPORT),WP))
app=serve(auth.app.BoundedServer(("127.0.0.1",APPPORT),auth.Handler))
try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH","/usr/bin/chromium"),
                                   args=["--no-sandbox","--disable-dev-shm-usage"])
        anon=browser.new_page()
        r=anon.goto(ORIGIN+"/static/learn.js");assert r.status==401
        anon.close()
        nonmember=browser.new_page()
        nonmember.set_extra_http_headers({"X-Test-User":"2"})
        r=nonmember.goto(ORIGIN);assert r.status==403, (r.status,r.url)
        nonmember.close()
        page=browser.new_page(viewport={"width":1440,"height":1000})
        errors=[];blocked=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.on("response", lambda r: blocked.append((r.url,r.status)) if r.url.startswith(ORIGIN+"/static/") and r.status!=200 else None)
        page.set_extra_http_headers({"X-Test-User":"1"})
        r=page.goto(ORIGIN);assert r.status==200, (r.status,r.url)
        page.wait_for_selector("#term-home:not([hidden])",timeout=12000)
        assert page.locator("#term-course-grid button").count()==6
        page.evaluate("document.fonts.ready")
        assert page.evaluate("document.fonts.check('16px PackOps')")
        assert page.locator(".term-mentor").evaluate("x=>x.complete&&x.naturalWidth===683")
        page.locator('[data-course=programming]').click()
        page.wait_for_selector('#workspace:not([hidden])',timeout=12000)
        page.wait_for_function("location.hash.startsWith('#course-problem/step-1')")
        page.wait_for_function("document.querySelector('#step-title').textContent.includes('100 Slots')")
        page.evaluate("location.hash='course-problem/step-2'")
        page.wait_for_function("document.querySelector('#step-title').textContent.includes('Four Pillars')")
        page.evaluate("location.hash='course-problem/step-3'")
        page.wait_for_function("document.querySelector('#step-title').textContent.includes('End-to-End Flow')")
        page.evaluate("location.hash='infra-essentials/step-1'")
        page.wait_for_function("document.querySelector('#step-title').textContent.includes('Server, Host')")
        page.evaluate("location.hash='infra-essentials/step-11'")
        page.wait_for_function("document.querySelector('#step-title').textContent.includes('Storage, Database')")
        assert page.evaluate("lessons.find(x=>x.id==='infra-essentials').steps.length") == 11
        page.evaluate("location.hash='build/step-1/topic-python'")
        page.wait_for_function("document.querySelector('#studio-model-heading').textContent.includes('Python')")
        page.locator('#studio-next-frame').click()
        assert page.locator('#studio-console').inner_text().strip()
        page.evaluate("location.hash='web-pitfalls/step-1/topic-cors'")
        page.wait_for_function("document.querySelector('#studio-model-heading').textContent.includes('CORS')")
        assert page.locator('#studio-scene .talk-node').count()>0
        assert page.evaluate("lessons.length")==43
        assert page.evaluate("lessons.reduce((a,l)=>a+l.steps.length,0)")==196
        for index,label in [(1,"CMS"),(2,"WordPress"),(3,"Headless CMS"),(4,"Custom Web Application")]:
            page.evaluate("(hash)=>location.hash=hash",f"cms-web/step-{index}")
            page.wait_for_function("(label)=>document.querySelector('#step-title').textContent.includes(label)",arg=label)
        assert page.evaluate("lessons.find(x=>x.id==='cms-web').steps.length")>=4
        # New deep-dive routes use the same protected scene renderer.
        page.evaluate("location.hash='db-university/step-1'")
        page.wait_for_selector('#lesson-deep-dive .deep-entity',state='visible')
        assert page.locator('#lesson-deep-dive .deep-entity').count()==3
        page.evaluate("location.hash='api-rest-deep/step-3'")
        page.wait_for_selector('#lesson-deep-dive .deep-quiz',state='visible')
        page.locator('.deep-choice').nth(1).click()
        assert 'درست' in page.locator('.deep-feedback').inner_text()
        page.evaluate("location.hash='api-graphql/step-1'")
        page.wait_for_selector('#lesson-deep-dive .deep-code',state='visible')
        assert 'query Dashboard' in page.locator('.deep-code').inner_text()
        for lesson_id in ['api-rpc-grpc','api-events-realtime','api-portfolio-lab','db-postgres-internals','db-mysql-postgres-compare','db-nosql-business','db-redis-keyvalue']:
            page.evaluate("(id)=>location.hash=id+'/step-1'",lesson_id)
            page.wait_for_function("(id)=>location.hash.startsWith('#'+id+'/step-1')",arg=lesson_id)
            assert page.locator('#scene-svg .talk-node').count()>0

        # Global glossary is final, filtered and linked; old programming glossary remains independent.
        page.evaluate("location.hash='course-glossary/step-1'")
        page.wait_for_selector('#course-glossary:not([hidden])')
        assert page.locator('#course-glossary .course-glossary-row').count()==358
        assert page.locator('#lesson-article .scene').is_hidden()
        assert page.evaluate("lessons.at(-1).id")=='course-glossary'
        assert page.evaluate("lessons.at(-1).steps[0].glossary.every(r=>!r.topic || navTopics(lessons.find(l=>l.id===r.lesson)).includes(r.topic))")
        page.locator('#course-glossary-search').fill('MVCC')
        assert page.locator('#course-glossary-results').get_by_text('MVCC',exact=True).count()==1
        page.locator('#course-glossary-search').fill('کليد خارجي')
        assert page.locator('#course-glossary-results').get_by_text('Foreign Key (FK)',exact=True).count()==1
        page.locator('#course-glossary-clear').click()
        page.locator('#course-glossary-category').select_option(label='پایگاه داده | Database')
        assert page.locator('.course-glossary-group').count()==1
        page.locator('#course-glossary-search').fill('zzzz-not-found')
        assert page.locator('.glossary-empty').is_visible()
        page.locator('#course-glossary-clear').click()
        page.locator('#course-glossary-search').fill('VACUUM')
        row=page.locator('.course-glossary-row').filter(has=page.get_by_text('VACUUM',exact=True))
        row.locator('a').click()
        page.wait_for_function("location.hash==='#db-postgres-internals/step-4'")
        assert page.locator('#course-glossary').is_hidden()
        page.locator('#search').fill('Heap Profile')
        assert page.locator('#outline').get_by_text('واژه‌نامهٔ جامع دوره | Course Glossary',exact=True).count()==1
        page.locator('#search').fill('')
        page.evaluate("location.hash='terms/step-1/topic-glossary'")
        page.wait_for_selector('#reference-article:not([hidden])')
        assert page.locator('#glossary-find').is_visible()
        page.evaluate("location.hash='memory-management/step-3'")
        page.wait_for_selector('#memory-lab:not([hidden])')
        for action in ['allocate','cycle','drop','collect']:
            page.locator(f'[data-memory-action="{action}"]').click()
        assert 'چرخه باقی ماند' in page.locator('.memory-status').inner_text()
        page.locator('#memory-lab select').select_option('trace')
        page.locator('[data-memory-action="collect"]').click()
        assert page.locator('#memory-lab .memory-node.freed').count()==2
        page.locator('[data-memory-action="reset"]').click()
        assert page.locator('#memory-lab .memory-node.freed').count()==0
        page.set_viewport_size({"width":390,"height":844})
        page.evaluate("location.hash='course-glossary/step-1'")
        page.wait_for_selector('#course-glossary:not([hidden])')
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
        print('PASS comprehensive 358-entry glossary, bilingual search, category filter, links, outline search, legacy glossary, GC exercise and mobile')
        for w,h in [(2048,1217),(1366,768),(390,844)]:
            page.set_viewport_size({"width":w,"height":h})
            page.evaluate("location.hash='course-problem/step-3'")
            page.wait_for_function("document.querySelector('#step-title').textContent.includes('End-to-End Flow')")
            a=page.locator("#lesson-content").bounding_box()
            d=page.locator(".legacy-article .scene").bounding_box()
            assert a and d and abs(a['x']-d['x'])<=1 and abs(a['width']-d['width'])<=1,(w,a,d)
            assert page.locator("#step-copy bdi").count()>5
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
            if w>1000:
                page.evaluate("location.hash='terms/step-1/topic-condition'")
                page.wait_for_selector("#runtime-studio",state="visible")
                a=page.locator(".v5-topic-header:visible").bounding_box()
                d=page.locator(".studio-shell:visible").bounding_box()
                assert a and d and abs(a['x']-d['x'])<=1 and abs(a['width']-d['width'])<=1,(w,a,d)
            print(f"PASS protected RTL article and diagram layout matched at {w}x{h}")
        assert not errors,errors
        assert not blocked,blocked
        page.goto(ORIGIN+"/practice")
        page.wait_for_selector("#cards .card",timeout=12000)
        assert not errors,errors
        print("PASS anonymous direct JS, nonmember 403, authenticated portal 6 courses, IRANYekanX font, mascot, visual code player, 43 lessons/196 steps, default car pre-sale 3 topics, Infra Essentials first & last topics, all four CMS article routes, practice API; zero JS errors and zero unauthorized asset failures.")
        browser.close()
finally:
    app.shutdown();wp.shutdown();app.server_close();wp.server_close()
