import os
import tempfile
import threading
import time
import unittest
from pathlib import Path

import uvicorn
from playwright.sync_api import sync_playwright, expect

from app.main import create_app


class BrowserTest(unittest.TestCase):
    def test_production_cycle(self):
        with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
            config = uvicorn.Config(create_app(Path(folder) / "test.sqlite", True),
                                    port=0, log_level="error")
            server = uvicorn.Server(config)
            thread = threading.Thread(target=server.run, daemon=True)
            thread.start()
            try:
                for _ in range(100):
                    if server.started:
                        break
                    time.sleep(.05)
                self.assertTrue(server.started)
                port = server.servers[0].sockets[0].getsockname()[1]
                browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
                page = browser.new_page(viewport={"width": 1440, "height": 1000})
                page.set_default_timeout(3500)
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{port}")
                expect(page.locator(".active")).to_contain_text("Vaso Espiral")
                page.wait_for_load_state("networkidle")
                for width in (1440, 820, 390, 320):
                    page.set_viewport_size({"width": width, "height": 950})
                    self.assertTrue(page.evaluate("document.body.scrollWidth <= innerWidth"))
                    if os.getenv("SCREENSHOTS"):
                        page.screenshot(path=f"docs/{width}.jpg", full_page=True, quality=89)

                def click(label):
                    page.get_by_role("button", name=label, exact=True).first.click()

                click("Calculadora")
                expect(page.locator("output")).to_contain_text("32,00")
                click("Usar em nova impressão")
                page.get_by_label("Nome da peça").fill("Teste <B>")
                click("Adicionar à fila")
                expect(page.locator("#editor")).not_to_be_visible()
                page.get_by_label("Buscar peça").fill("Teste")
                expect(page.locator("#rows")).to_contain_text("Teste <B>")
                click("Concluir impressão")
                click("Confirmar")
                click("Iniciar")
                click("Confirmar")
                expect(page.locator(".active")).to_contain_text("Teste <B>")
                page.reload()
                expect(page.locator(".active")).to_contain_text("Teste <B>")
                click("Cancelar")
                click("Confirmar")
                click("Histórico")
                expect(page.locator("#rows")).to_contain_text("Cancelada")
                expect(page.locator("#rows")).to_contain_text("Concluída")
                self.assertEqual(errors, [])
                browser.close()
            finally:
                server.should_exit = True
                thread.join(5)
