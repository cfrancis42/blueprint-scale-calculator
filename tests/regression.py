"""Run with Python Playwright and Chromium. Set CHROMIUM_BIN for system Chromium."""
import os
import json
import mimetypes
from fractions import Fraction
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

URL = "http://blueprint.test/"
ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text()
ASSETS = {"site.webmanifest", "icons/favicon.png", "icons/apple-touch-icon.png", "icons/icon-192.png", "icons/icon-512.png", "fonts/caveat-brand.woff"}


def fraction_input(value):
    return f"{value.numerator}/{value.denominator}"


def formatted_inches(value):
    whole, remainder = divmod(value, 1)
    if not remainder:
        return str(whole)
    fraction = fraction_input(remainder)
    return f"{whole} {fraction}" if whole else fraction


def verify(page):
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
        forward(invalid, "Please enter a valid plan measurement")
        reverse(invalid, "6", "Please enter a valid real length")
        reverse("1", invalid, "Please enter a valid real length")
    forward("", "Please enter a valid plan measurement")
    reverse(" ", "", "Please enter a valid real length")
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

    expect(page.get_by_text("All scales are free, including custom scales.")).to_be_visible()
    expect(page.get_by_role("heading", name="Simplified Scale")).to_be_visible()
    assert page.locator(".brand-icon").evaluate("(i) => i.complete && i.naturalWidth === 512")
    assert page.locator('link[rel="apple-touch-icon"]').get_attribute("href") == "icons/apple-touch-icon.png"
    assert page.locator('link[rel="manifest"]').get_attribute("href") == "site.webmanifest"
    assert page.locator('meta[name="apple-mobile-web-app-title"]').get_attribute("content") == "Simplified Scale"
    assert page.locator("a[href*='stripe.com'], #restore").count() == 0
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")


def main():
    manifest = json.loads((ROOT / "site.webmanifest").read_text())
    assert manifest["name"] == manifest["short_name"] == "Simplified Scale"
    assert manifest["start_url"] == manifest["scope"] == "./"
    assert manifest["display"] == "standalone"
    assert [(icon["src"], icon["sizes"]) for icon in manifest["icons"]] == [
        ("icons/icon-192.png", "192x192"), ("icons/icon-512.png", "512x512")
    ]
    for asset, size in (("icons/favicon.png", 32), ("icons/apple-touch-icon.png", 180),
                        ("icons/icon-192.png", 192), ("icons/icon-512.png", 512)):
        raw = (ROOT / asset).read_bytes()
        assert raw[:8] == bytes.fromhex("89504e470d0a1a0a")
        assert int.from_bytes(raw[16:20], "big") == int.from_bytes(raw[20:24], "big") == size
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_BIN"))
        for width, height in ((320, 640), (390, 844), (1280, 900)):
            mobile = width < 500
            with browser.new_context(
                viewport={"width": width, "height": height},
                is_mobile=mobile,
                has_touch=mobile,
            ) as context:
                external_requests = []
                errors = []

                # Exercise both website root and GitHub Pages project prefix.
                page_url = URL if width == 1280 else URL + "blueprint-scale-calculator/"
                def route(request):
                    url = request.request.url
                    relative = url.removeprefix(page_url)
                    if url == page_url:
                        request.fulfill(body=HTML, content_type="text/html")
                    elif url.startswith(page_url) and relative in ASSETS:
                        content_type = "application/manifest+json" if relative.endswith(".webmanifest") else mimetypes.guess_type(relative)[0]
                        request.fulfill(path=ROOT / relative, content_type=content_type)
                    else:
                        external_requests.append(request.request.url)
                        request.abort()

                context.route("**/*", route)
                page = context.new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(page_url)
                page.evaluate("document.fonts.ready")
                verify(page)
                page.add_style_tag(content="html { font-size: 200%; }")
                assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
                assert page.locator(".brand-copy").evaluate("(e) => e.scrollWidth <= e.clientWidth")
                page.add_style_tag(content="html { font-size: 100%; }")
                if os.getenv("SCREENSHOT_DIR"):
                    screenshot_dir = Path(os.environ["SCREENSHOT_DIR"])
                    screenshot_dir.mkdir(parents=True, exist_ok=True)
                    page.screenshot(path=screenshot_dir / f"scale-{width}.png", full_page=True)
                assert not external_requests, external_requests
                assert not errors, errors
                print(f"Passed Blueprint regression fixtures at {width} × {height}")


if __name__ == "__main__":
    main()
