# SBC-012 preview evidence

| View | Desktop, 1440 px | Mobile, 390 px |
| --- | --- | --- |
| Calculator | [Calculator](calculator-1440.png) | [Calculator](calculator-390.png) |
| Automatic support dialog | [Support](support-1440.png) | [Support](support-390.png) |
| Local sandbox fixture with enabled tip choices | [Sandbox support](support-sandbox-1440.png) | [Sandbox support](support-sandbox-390.png) |

Screenshots are from local Chrome. The sandbox previews use synthetic URLs.
The production draft renders the inactive Checkout state.

The separate review found a missing main landmark and a skipped heading
level. The draft now provides a main landmark, uses consecutive heading
levels, and associates both measurement instructions with the inputs.
axe-core 4.11.1 reported zero violations in the tested calculator and
modal states, including the local sandbox fixture, at both sizes. Keyboard
focus and dismissal were also exercised in Chrome. Safari and assistive
technology were outside this test run.
