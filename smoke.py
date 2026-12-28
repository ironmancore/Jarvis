"""Run against the local server with Playwright and system Chromium."""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/chromium")
    page = browser.new_page(viewport={"width": 375, "height": 820})
    page.set_default_timeout(2500)
    page.on("pageerror", lambda error: print(error))
    page.goto("http://127.0.0.1:8000/")
    for text in ["写报告", "回头处理报错", "关注发布会", "紧急联系客户"]:
        page.fill("textarea", text)
        page.click(".primary")
    assert page.locator("h3").all_text_contents() == ["紧急联系客户", "写报告"]
    page.locator("button:text('推到明天')").first.click()
    page.reload()
    assert page.locator("h3").all_text_contents() == ["写报告"]
    page.click("article button:text('完成')")
    page.route("**/api/ask", lambda route: route.fulfill(json={"answer": "先联系客户"}))
    with page.expect_request("**/api/ask") as request:
        page.click("#ask")
    sent = request.value.post_data_json
    assert len(sent["tasks"]) == 3
    assert all(x["text"] != "写报告" for x in sent["tasks"])
    page.wait_for_selector("#response:text('先联系客户')")
    page.click("nav button:text('已完成')")
    page.click("button:text('恢复')")
    page.click("nav button:text('稍后')")
    assert page.inner_text("h3") == "回头处理报错"
    page.click("button:text('编辑')")
    page.select_option("select", label="任务")
    page.fill("input[type=date]", page.evaluate("day()"))
    page.click(".primary")
    assert page.locator("article").count() == 2
    page.click("nav button:text('关注')")
    assert page.inner_text("h3") == "关注发布会"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    browser.close()
