"""Replay in an authenticated, disposable desktop with a packaged esp32sim."""
from pathlib import Path
from playwright.sync_api import expect

SOURCE = (Path(__file__).resolve().parents[1] / 'examples/gpio35.py').read_text()
FILENAME = 'gpio35.esp32lab.json'
EXPECTED = ['GPIO35 1 released', 'GPIO35 0 pressed', 'GPIO35 1 released']


def replay(page, evidence):
    def launch():
        wid = page.evaluate("desktopLab.surfaces.get('Desktop').launch('esp32sim').id")
        return page.locator(f'.window[data-window="{wid}"]')

    def sample(window, phase):
        frame = window.locator('iframe').content_frame
        expect(frame.locator('#status')).to_have_text('running in WebAssembly', timeout=90000)
        window.get_by_role('button', name='Run Python').click()
        window.get_by_role('button', name='UART console').click()
        console = frame.locator('#console')
        released = console.get_by_text(EXPECTED[0], exact=True)
        expect(released).to_have_count(1, timeout=90000)
        button = frame.get_by_text('right (GPIO 35)', exact=True)
        button.hover()
        page.mouse.down()
        try:
            expect(console.get_by_text(EXPECTED[1], exact=True)).to_have_count(1, timeout=30000)
        finally:
            page.mouse.up()
        expect(released).to_have_count(2, timeout=30000)
        readings = [line for line in console.inner_text().splitlines() if line.startswith('GPIO35 ')]
        assert readings == EXPECTED, readings
        console.screenshot(path=evidence / (phase + '-uart.png'))
        return readings

    first = launch()
    first.get_by_label('MicroPython program').fill(SOURCE)
    initial = sample(first, 'edited')
    first.get_by_role('button', name='Save', exact=True).click()
    page.get_by_role('button', name='Use this folder').click()
    dialog = page.get_by_role('dialog')
    dialog.get_by_role('textbox').fill('gpio35')
    dialog.get_by_role('button', name='Save', exact=True).click()
    expect(first.locator('.esp32-program-status')).to_have_text('Saved ' + FILENAME + ' in Files.')
    first.get_by_role('button', name='Close', exact=True).click()
    expect(first).to_have_count(0)
    second = launch()
    second.get_by_role('button', name='Open', exact=True).click()
    page.get_by_role('button', name='Choose file ' + FILENAME, exact=True).click()
    expect(second.locator('.esp32-program-status')).to_have_text('Opened ' + FILENAME + ' from Files.')
    expect(second.get_by_label('MicroPython program')).to_have_value(SOURCE)
    second.locator('.esp32-program').screenshot(path=evidence / 'reopened-editor.png')
    return {'edited': initial, 'reopened': sample(second, 'reopened'), 'file': FILENAME}
