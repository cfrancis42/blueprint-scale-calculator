"""Run with Python Playwright and Chromium. Set CHROMIUM_BIN for system Chromium."""
import json
import os
import re
from fractions import Fraction
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

URL = "http://blueprint.test/"
PRODUCTION_URL = "https://blueprint-scale-calculator.courtneyfrancis42.workers.dev/"
APPROVED_LINKS = [
    "https://buy.stripe.com/5kQ14m7fU5938XIg343ZK00",
    "https://buy.stripe.com/fZudR857McBva1M7wy3ZK01",
    "https://buy.stripe.com/00w4gybwabxr3Do18a3ZK02",
]
HTML = (Path(__file__).resolve().parents[1] / "index.html").read_text()


def fraction_input(value):
    return f"{value.numerator}/{value.denominator}"


def formatted_inches(value):
    whole, remainder = divmod(value, 1)
    if not remainder:
        return str(whole)
    fraction = fraction_input(remainder)
    return f"{whole} {fraction}" if whole else fraction


def verify(page, tip_count=0):
    def field(name):
        return page.locator(f"#{name}")

    def forward(value, expected):
        field("planInches").fill(value)
        field("btnPlanToReal").click()
        expect(field("outPlanToReal")).to_contain_text(expected)

    def reverse(feet, inches, expected):
        field("realFeet").fill(feet)
        field("realInches").fill(inches)
        field("btnRealToPlan").click()
        expect(field("outRealToPlan")).to_contain_text(expected)

    def choose_scale(value):
        field("scalePreset").select_option(value)

    def choose_rounding(value):
        field("rounding").select_option(value)

    expect(page.get_by_label("Preset scale", exact=True)).to_have_count(1)
    expect(page.get_by_label("Drawing (inches)", exact=True)).to_have_count(1)
    expect(page.get_by_label("Actual Size (feet)", exact=True)).to_have_count(1)

    # One inch on paper and two feet in the field, across all six presets.
    for preset, expected_feet, expected_inches in [
        ("0.125", "8.0000", "0.250"),
        ("0.1875", "5.3333", "0.375"),
        ("0.25", "4.0000", "0.500"),
        ("0.375", "2.6667", "0.750"),
        ("0.5", "2.0000", "1.000"),
        ("1", "1.0000", "2.000"),
    ]:
        choose_scale(f"{preset},1")
        expect(field("scaleInches")).to_be_disabled()
        expect(field("scaleFeet")).to_be_disabled()
        forward("1", f"{expected_feet} ft")
        reverse("2", "", f"{expected_inches} in")

    choose_scale("custom")
    expect(field("scaleInches")).to_be_enabled()
    expect(field("scaleFeet")).to_be_enabled()
    field("scaleInches").fill("3/4")
    field("scaleFeet").fill("2")
    forward("1", "2.6667 ft")
    reverse("2", "", "0.750 in")
    for invalid_scale in ("", "0", "2abc", "1/0", "-1", "Infinity"):
        field("scaleInches").fill(invalid_scale)
        forward("1", "Please enter a valid scale.")
        reverse("2", "", "Please enter a valid scale.")

    field("btnExample").click()
    expect(field("scalePreset")).to_have_value("0.25,1")
    expect(field("scaleInches")).to_be_disabled()
    expect(field("scaleFeet")).to_be_disabled()
    expect(field("outPlanToReal")).to_contain_text("2′-3″")
    forward(" 1 3/8 ", "5′-6″")
    forward("2.5", "10′-0″")
    forward("0", "0′-0″")
    reverse("2", "3", "9/16 in")
    reverse("0", "", "0.000 in")
    reverse("", "0", "0.000 in")
    reverse("", "6", "0.125 in")
    reverse("", "3/4", "0.016 in")
    reverse("1 1/2", "", "0.375 in")

    for invalid in ("2abc", "-1", "-0 1/2", "1/0", "Infinity", "1e308", "9" * 400):
        forward(invalid, "Please enter a valid drawing measurement")
        reverse(invalid, "6", "Please enter a valid actual size")
        reverse("1", invalid, "Please enter a valid actual size")
    forward("", "Please enter a valid drawing measurement")
    reverse(" ", "", "Please enter a valid actual size")
    forward("9" * 308, "The result is too large")
    reverse("9" * 308, "", "The result is too large")

    for increment, real, plan in [
        ("1", "1′-0″", "0"),
        ("1/2", "1′-0″", "0"),
        ("1/4", "1′-0″", "0"),
        ("1/8", "0′-11 7/8″", "0"),
        ("1/16", "0′-11 7/8″", "1/16"),
        ("1/32", "0′-11 7/8″", "1/32"),
    ]:
        choose_rounding(increment)
        forward("0.2475", real)
        reverse("0.125", "", f"Inches as fraction (approx): {plan} in")
    choose_rounding("1/16")
    reverse("7.96", "", "Inches as fraction (approx): 2 in")
    # These neighbors are closer than floating point can distinguish at the tie.
    # Check an interior midpoint and a carry midpoint at every increment.
    delta = Fraction(1, 10**21)
    for denominator in (1, 2, 4, 8, 16, 32):
        choose_rounding("1" if denominator == 1 else f"1/{denominator}")
        increment = Fraction(1, denominator)
        choose_scale("0.1875,1")
        for boundary in (4, 12):
            plan_midpoint = (boundary - increment / 2) / 64
            for offset, rounded in (
                (-delta, boundary - increment),
                (0, Fraction(boundary)),
                (delta, Fraction(boundary)),
            ):
                feet, inches = divmod(rounded, 12)
                forward(
                    fraction_input(plan_midpoint + offset),
                    f"{feet}′-{formatted_inches(inches)}″",
                )

        choose_scale("custom")
        field("scaleInches").fill("3/7")
        field("scaleFeet").fill("1")
        for boundary in (Fraction(3), 3 + increment):
            # At this scale each plan inch represents 28 real inches.
            real_midpoint = (boundary - increment / 2) * 28
            for offset, rounded in (
                (-delta, boundary - increment),
                (0, boundary),
                (delta, boundary),
            ):
                feet, inches = divmod(real_midpoint + offset, 12)
                reverse(
                    str(feet),
                    fraction_input(inches),
                    f"Inches as fraction (approx): {formatted_inches(rounded)} in",
                )

    expect(page.get_by_role("heading", name="Drawing → Actual Size")).to_be_visible()
    expect(page.get_by_role("heading", name="Actual Size → Drawing")).to_be_visible()
    expect(page.get_by_role("dialog")).to_have_count(0)
    expect(page.get_by_role("link", name="Support this calculator")).to_be_visible()
    assert page.get_by_text("All scales are free", exact=False).count() == 0
    assert page.locator("a[href*='stripe.com']").count() == tip_count
    assert page.locator("#restore").count() == 0
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")


def verify_support(browser):
    storage_key = "blueprint:last-support-prompt"
    loopback = "http://127.0.0.1/"
    links = [f"https://buy.stripe.com/test_Fixture{i}" for i in range(1, 4)]

    def context_for(origin, config=None, viewport=None):
        markup = HTML.replace("const testTipLinks = null;", f"const testTipLinks = {json.dumps(config)};")
        context = browser.new_context(viewport=viewport or {"width": 320, "height": 500})
        seen = []

        def route(request):
            url = request.request.url
            if url == origin:
                request.fulfill(body=markup, content_type="text/html")
            elif url in links and request.request.is_navigation_request():
                seen.append(url)
                request.fulfill(body="<h1>Simulated sandbox Checkout</h1>", content_type="text/html")
            else:
                request.abort()
        context.route("**/*", route)
        return context, seen

    context, seen = context_for(loopback, links, {"width": 320, "height": 320})
    with context:
        page = context.new_page()
        page.goto(loopback)
        dialog = page.get_by_role("dialog", name="Support this calculator")
        support = page.get_by_role("link", name="Support this calculator")
        convert = page.locator("#btnRealToPlan")
        close = page.get_by_role("button", name="Close support")
        later = page.get_by_role("button", name="Maybe later")
        expect(support).to_be_visible()
        expect(dialog).to_have_count(0)
        convert.click()
        expect(dialog).to_have_count(0)
        assert page.evaluate("(key) => localStorage.getItem(key)", storage_key) is None
        page.locator("#realFeet").fill("2")
        convert.click()
        expect(dialog).to_be_visible()
        expect(close).to_be_focused()
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
        assert dialog.evaluate("d => d.getBoundingClientRect().bottom <= innerHeight && d.scrollWidth <= d.clientWidth")
        page.keyboard.press("Tab")
        expect(dialog.get_by_role("link", name="Test tip: $1 USD")).to_be_focused()
        for _ in range(7):
            page.keyboard.press("Tab")
            assert page.evaluate("document.activeElement === document.body || document.activeElement.closest('dialog') !== null")
        later.click()
        expect(dialog).to_have_count(0)
        expect(convert).to_be_focused()
        convert.click()
        expect(dialog).to_have_count(0)
        page.reload()
        page.locator("#btnExample").click()
        expect(dialog).to_have_count(0)
        support.focus()
        page.keyboard.press("Enter")
        expect(dialog).to_be_visible()
        page.keyboard.press("Escape")
        expect(dialog).to_have_count(0)
        expect(support).to_be_focused()
        support.click()
        close.click()
        expect(dialog).to_have_count(0)
        expect(support).to_be_focused()
        assert not seen

        page.evaluate("(key) => localStorage.setItem(key, Date.now() - (7 * 86400000 - 3600000))", storage_key)
        page.reload()
        page.locator("#btnExample").click()
        expect(dialog).to_have_count(0)
        page.evaluate("(key) => localStorage.setItem(key, Date.now() - 7 * 86400000)", storage_key)
        page.reload()
        page.locator("#btnExample").click()
        expect(dialog).to_be_visible()
        close.click()
        expect(page.locator("#btnExample")).to_be_focused()

        for amount, url in enumerate(links, 1):
            support.click()
            tip = dialog.get_by_role("link", name=f"Test tip: ${amount} USD")
            expect(tip).to_have_attribute("href", url)
            tip.focus()
            page.keyboard.press("Enter")
            expect(page.get_by_role("heading", name="Simulated sandbox Checkout")).to_be_visible()
            page.go_back()
            expect(support).to_be_visible()
        assert seen == links

    for origin, invalid in (
        (URL, links),
        (loopback, None),
        (loopback, [links[0], links[0], links[2]]),
        (loopback, [links[0], "https://buy.stripe.com/live", links[2]]),
        (loopback, [links[0], "https://buy.stripe.com.invalid/test_Fixture2", links[2]]),
    ):
        context, seen = context_for(origin, invalid)
        with context:
            page = context.new_page()
            page.add_init_script("Object.defineProperty(window, 'localStorage', {get() { throw new Error('blocked'); }});")
            page.goto(origin)
            page.locator("#btnExample").click()
            expect(page.get_by_role("dialog")).to_have_count(0)
            expect(page.locator("#outPlanToReal")).to_contain_text("2′-3″")
            page.get_by_role("link", name="Support this calculator").click()
            dialog = page.get_by_role("dialog")
            expect(dialog.get_by_role("link")).to_have_count(0)
            expect(dialog.get_by_text("Checkout is currently unavailable.")).to_be_visible()
            assert dialog.locator("[data-tip]").all_text_contents() == ["$1", "$2", "$3"]
            assert not seen
    print("Passed support dialog, cooldown, keyboard, storage, and intercepted sandbox checks")


def verify_live_tips(browser):
    production = PRODUCTION_URL
    links = [f"https://buy.stripe.com/FixtureLive{i}" for i in range(1, 4)]
    for origin, config, enabled in (
        (production, links, True),
        (production, None, False),
        (production, links[:2], False),
        (production, [links[0], links[0], links[2]], False),
        (production, ["https://buy.stripe.com/test_Fixture1", *links[1:]], False),
        (production, ["https://buy.stripe.com.invalid/Fixture1", *links[1:]], False),
        (production, [links[0] + "?extra=1", *links[1:]], False),
        (production.replace("https:", "http:"), links, False),
        (production.replace(".dev/", ".dev.invalid/"), links, False),
        (URL, links, False),
        ("http://127.0.0.1/", links, False),
    ):
        markup, substitutions = re.subn(
            r"const liveTipLinks = .*?;", f"const liveTipLinks = {json.dumps(config)};", HTML, flags=re.S
        )
        assert substitutions == 1
        with browser.new_context(service_workers="block") as context:
            seen = []

            def route(request):
                url = request.request.url
                if url == origin:
                    request.fulfill(body=markup, content_type="text/html")
                else:
                    seen.append(url)
                    if url in links and request.request.is_navigation_request():
                        request.fulfill(body="<h1>Simulated Stripe Checkout</h1>", content_type="text/html")
                    else:
                        request.abort()

            context.route("**/*", route)
            page = context.new_page()
            page.goto(origin)
            support = page.get_by_role("link", name="Support this calculator")
            dialog = page.get_by_role("dialog")
            support.click()
            assert not seen
            if enabled:
                expect(dialog.get_by_text("Checkout opens on Stripe.")).to_be_visible()
                for amount, url in enumerate(links, 1):
                    tip = dialog.get_by_role("link", name=f"Tip: ${amount} USD")
                    expect(tip).to_have_attribute("href", url)
                    tip.click()
                    expect(page.get_by_role("heading", name="Simulated Stripe Checkout")).to_be_visible()
                    page.go_back()
                    expect(support).to_be_visible()
                    if not dialog.is_visible():
                        support.click()
                assert seen == links
            else:
                expect(dialog.get_by_role("link")).to_have_count(0)
                expect(dialog.get_by_text("Checkout is currently unavailable.")).to_be_visible()
                assert not seen
    print("Passed origin gating, live link validation, and intercepted Checkout navigation")


def verify_candidate(browser, package, axe_path):
    public = package / "public"
    markup = (public / "index.html").read_bytes()
    assert markup == (Path(__file__).resolve().parents[1] / "index.html").read_bytes()
    headers = dict(line.strip().split(": ", 1) for line in (public / "_headers").read_text().splitlines()[1:])
    headers["Content-Type"] = "text/html; charset=utf-8"
    missing_url = PRODUCTION_URL + "sbc-012-missing-fixture"
    for width, height in ((320, 640), (390, 844), (1280, 900)):
        with browser.new_context(
            viewport={"width": width, "height": height},
            is_mobile=width < 500, has_touch=width < 500, service_workers="block",
        ) as context:
            seen = []
            unexpected = []
            errors = []

            def route(request):
                url = request.request.url
                if url == PRODUCTION_URL:
                    request.fulfill(body=markup, headers=headers)
                elif url == missing_url:
                    request.fulfill(status=404, body=(public / "404.html").read_bytes(), headers=headers)
                elif url in APPROVED_LINKS and request.request.is_navigation_request():
                    seen.append(url)
                    request.fulfill(body="<h1>Intercepted Stripe Checkout</h1>", content_type="text/html")
                else:
                    unexpected.append(url)
                    request.abort()

            context.route("**/*", route)
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("console", lambda message: errors.append(message.text)
                    if "Content Security Policy" in message.text else None)
            page.goto(PRODUCTION_URL)
            support = page.get_by_role("link", name="Support this calculator")
            dialog = page.get_by_role("dialog", name="Support this calculator")
            example = page.locator("#btnExample")
            close = dialog.get_by_role("button", name="Close support")
            expect(dialog).to_have_count(0)
            page.evaluate(Path(axe_path).read_text())
            assert not page.evaluate("async () => (await axe.run()).violations")
            example.click()
            expect(close).to_be_focused()
            assert dialog.evaluate("d => d.getBoundingClientRect().bottom <= innerHeight && d.scrollWidth <= d.clientWidth")
            assert not page.evaluate("async () => (await axe.run()).violations")
            page.keyboard.press("Tab")
            expect(dialog.get_by_role("link", name="Tip: $1 USD")).to_be_focused()
            page.keyboard.press("Escape")
            expect(example).to_be_focused()
            page.reload()
            example.click()
            expect(dialog).to_have_count(0)
            verify(page, tip_count=len(APPROVED_LINKS))
            support.click()
            dialog.get_by_role("button", name="Maybe later").click()
            expect(support).to_be_focused()
            assert not seen
            for amount, url in enumerate(APPROVED_LINKS, 1):
                support.click()
                tip = dialog.get_by_role("link", name=f"Tip: ${amount} USD")
                expect(tip).to_have_attribute("href", url)
                tip.press("Enter")
                expect(page.get_by_role("heading", name="Intercepted Stripe Checkout")).to_be_visible()
                page.go_back()
                expect(support).to_be_visible()
                if dialog.is_visible():
                    close.click()
            response = page.goto(missing_url)
            assert response.status == 404 and response.body() == (public / "404.html").read_bytes()
            assert seen == APPROVED_LINKS and not unexpected and not errors, (seen, unexpected, errors)
            print(f"Passed exact candidate, CSP, calculator, layout, axe, dismissal and Checkout at {width} × {height}")


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_BIN"))
        verify_support(browser)
        verify_live_tips(browser)
        if package := os.getenv("CLOUDFLARE_CANDIDATE"):
            verify_candidate(browser, Path(package), os.environ["AXE_JS"])
            return
        for width, height in ((320, 640), (390, 844), (1280, 900)):
            mobile = width < 500
            with browser.new_context(
                viewport={"width": width, "height": height},
                is_mobile=mobile,
                has_touch=mobile,
            ) as context:
                external_requests = []
                errors = []

                def route(request):
                    if request.request.url == URL:
                        request.fulfill(body=HTML, content_type="text/html")
                    else:
                        external_requests.append(request.request.url)
                        request.abort()

                context.route("**/*", route)
                page = context.new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.add_init_script("localStorage.setItem('blueprint:last-support-prompt', Date.now())")
                page.goto(URL)
                verify(page)
                assert not external_requests, external_requests
                assert not errors, errors
                print(f"Passed Blueprint regression fixtures at {width} × {height}")


if __name__ == "__main__":
    main()
