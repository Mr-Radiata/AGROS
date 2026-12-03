"""Set PILOT_URL to an isolated running AGROS instance."""

import os
import uuid
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 360, "height": 800})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(os.environ["PILOT_URL"])
    assert page.evaluate("document.body.scrollWidth<=innerWidth")
    page.click("#demo")
    expect(page.locator("#demoBanner")).to_be_visible()
    expect(page.locator("#sat .index-tile").first).to_be_visible(timeout=15000)
    page.click("#login")
    expect(page.locator("#start")).to_be_visible()
    page.click("#start")
    email = uuid.uuid4().hex + "@example.test"
    form = page.locator("#authForm")
    for k, v in dict(
        name="Browser test",
        email=email,
        password="long-test-pass",
        confirm="long-test-pass",
    ).items():
        form.locator(f"[name={k}]").fill(v)
    form.locator("[name=terms]").check()
    form.locator("#authSubmit").click()
    expect(page.locator("#drawMap")).to_be_visible()
    page.set_viewport_size({"width": 1920, "height": 1080})
    page.wait_for_function("map && districts.length > 0")
    page.select_option("#district", index=1)
    page.wait_for_timeout(500)
    page.evaluate("map.invalidateSize()")
    page.evaluate("map.setView([37.341,67.341],17,{animate:false})")
    page.wait_for_timeout(300)
    page.locator(".leaflet-pm-icon-polygon").click()
    coords = [
        [67.340, 37.340],
        [67.342, 37.340],
        [67.342, 37.341],
        [67.341, 37.341],
        [67.341, 37.342],
        [67.340, 37.342],
        [67.340, 37.340],
    ]
    for lng, lat in coords:
        pos = page.evaluate(
            "([x,y])=>{let p=map.latLngToContainerPoint([y,x]);return {x:p.x,y:p.y}}",
            [lng, lat],
        )
        page.locator("#drawMap").click(position=pos)
    page.locator("#fieldForm [name=name]").fill("L shaklli dala")
    page.locator("#fieldForm").get_by_text("Konturni tasdiqlash va saqlash").click()
    expect(page.locator("#monitor h2")).to_have_text("L shaklli dala")
    page.click("#editField")
    page.locator("#fieldForm [name=name]").fill("Yangilangan dala")
    page.locator("#fieldForm").get_by_text("Konturni tasdiqlash va saqlash").click()
    expect(page.locator("#monitor h2")).to_have_text("Yangilangan dala")
    page.click("#login")
    page.click("#login")
    form.locator("[name=email]").fill(email)
    form.locator("[name=password]").fill("long-test-pass")
    form.locator("#authSubmit").click()
    expect(page.locator("#monitor h2")).to_have_text("Yangilangan dala")
    assert not errors, errors
    print("PASS 360/1920 registration, polygon drawing, save, edit, logout/login")
    browser.close()
