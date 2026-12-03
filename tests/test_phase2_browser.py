"""End-to-end desktop/mobile proof for Phase 2 authenticated inventory workflows."""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from PIL import Image

import httpx
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
CAPTURES=ROOT/"tests"/"phase2-previews"
PASSWORD="StrongExample123456"


def wait_backend(url):
    for _ in range(100):
        try:
            if httpx.get(url+"/api/v1/health",timeout=0.4).status_code==200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.12)
    raise AssertionError("API failed to start")


def login(page,origin):
    page.goto(origin+"/admin",wait_until="networkidle")
    page.locator('#login-form [name="company_code"]').fill("AECT")
    page.locator('#login-form [name="email"]').fill("admin@aect.example")
    page.locator('#login-form [name="password"]').fill(PASSWORD)
    page.locator('#login-form button[type="submit"]').click()
    page.locator("#dashboard-loaded-never").count()  # benign non-blocking readiness call
    page.locator(".grid-metrics .metric").first.wait_for(timeout=15000)


def test_phase2_browser_and_screenshots(tmp_path):
    CAPTURES.mkdir(parents=True,exist_ok=True)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
    origin=f"http://127.0.0.1:{port}"
    env=os.environ.copy()
    env["STOCKCONTROL_DATABASE_URL"]="sqlite:///"+str(tmp_path/"phase2-browser.db")
    env["STOCKCONTROL_SETUP_KEY"]="test-internal"
    env["STOCKCONTROL_MEDIA_ROOT"]=str(tmp_path/"media")
    proc=subprocess.Popen([
        sys.executable,"-m","uvicorn","backend.phase1.main:app",
        "--host","127.0.0.1","--port",str(port)
    ],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
    try:
        wait_backend(origin)
        with httpx.Client(base_url=origin,timeout=10) as api:
            r=api.post("/api/v1/setup",headers={"X-Setup-Key":"test-internal"},json={
                "company_code":"AECT","company_name":"Fábrica AECT",
                "admin_name":"Administrador","admin_email":"admin@aect.example",
                "admin_password":PASSWORD})
            assert r.status_code==201,r.text
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            context=browser.new_context(viewport={"width":1440,"height":900},device_scale_factor=1)
            page=context.new_page()
            errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            login(page,origin)
            page.screenshot(path=str(CAPTURES/"dashboard-desktop.png"))
            # V11: keyboard palette, density and truthful dashboard.
            assert page.locator('[data-page="dashboard"]').get_attribute("aria-current") == "page"
            assert page.locator(".sc-kpi").count() == 4
            page.locator("#density-toggle").click()
            assert page.locator("#workspace").evaluate("(el) => el.classList.contains('sc-compact')")
            page.locator("#density-toggle").click()
            page.keyboard.press("Control+k")
            page.get_by_role("dialog", name="Navegação rápida").wait_for()
            page.get_by_role("searchbox", name="Pesquisar páginas").fill("inventario")
            assert page.locator(".sc-command-item").count() == 1
            page.screenshot(path=str(CAPTURES/"command-palette-desktop.png"))
            page.keyboard.press("Enter")
            page.get_by_role("heading", name="Inventário real").wait_for()
            assert page.locator('[data-page="inventory"]').get_attribute("aria-current") == "page"
            page.locator('[data-page="dashboard"]').click()
            page.locator(".grid-metrics .metric").first.wait_for()

            page.locator('[data-page="inventory"]').click()
            page.wait_for_timeout(1000)
            assert page.get_by_role("heading",name="Inventário real").count()==1, (
                "Inventory route failed. Visible content: "+page.locator("#content").inner_text()[:800]
                +" | Toast: "+page.locator("#toast").inner_text()
                +" | JS errors: "+str(errors)
            )
            page.screenshot(path=str(CAPTURES/"inventory-empty-desktop.png"))
            page.get_by_role("button",name="Adicionar material").click()
            form=page.locator('dialog.stock-ux-dialog .edit-form')
            form.locator('[name="sku"]').fill("CAB-001")
            form.locator('[name="name"]').fill("Cabo industrial 4 pinos")
            form.locator('[name="category"]').fill("Elétrico")
            form.locator('[name="minimum"]').fill("5")
            form.locator('[name="unit_cost"]').fill("2.15")
            form.locator('button[type="submit"]').click()
            page.get_by_text("CAB-001").first.wait_for()
            page.locator(".stock-ux-filters").wait_for()
            # Search/filter controls must narrow the real API-backed material listing.
            page.get_by_role("searchbox",name="Pesquisar inventário").fill("CAB-001")
            assert page.locator(".stock-ux-material").count()==1
            page.screenshot(path=str(CAPTURES/"inventory-filtered-desktop.png"))
            page.get_by_role("searchbox",name="Pesquisar inventário").fill("")
            # Upload a real photo with the authenticated multipart endpoint.
            photo=tmp_path/"real-material.png"
            Image.new("RGB",(220,150),(56,113,174)).save(photo,"PNG")
            page.get_by_role("button",name="Adicionar foto").click()
            page.locator("dialog.stock-ux-dialog input[type=file]").set_input_files(str(photo))
            page.get_by_role("button",name="Guardar fotografia").click()
            page.get_by_role("button",name="Editar foto").wait_for(timeout=10000)
            page.screenshot(path=str(CAPTURES/"inventory-desktop.png"))
            # V11.1: same material, shared filters and private detail actions.
            page.get_by_role("button", name="Cartões", exact=True).click()
            assert page.locator(".sc-material-card").count() == 1
            page.screenshot(path=str(CAPTURES/"inventory-cards-desktop.png"))
            page.get_by_role("button", name="Ver detalhes de Cabo industrial 4 pinos").click()
            drawer = page.get_by_role("dialog", name="Detalhe do material")
            drawer.wait_for()
            assert drawer.get_by_text("Cabo industrial 4 pinos", exact=True).count() == 1
            assert drawer.get_by_role("button", name="Editar fotografia").count() == 1
            page.screenshot(path=str(CAPTURES/"inventory-drawer-desktop.png"))
            page.keyboard.press("Escape")
            drawer.wait_for(state="hidden")
            page.get_by_role("searchbox", name="Pesquisar inventário").fill("referencia-inexistente")
            page.get_by_text("Nenhum material corresponde aos filtros.").wait_for()
            page.get_by_role("button", name="Limpar filtros").click()
            assert page.locator(".sc-material-card").count() == 1
            page.get_by_role("button", name="Tabela", exact=True).click()
            assert page.locator(".stock-ux-material").first.is_visible()

            page.get_by_role("button",name="Adicionar material").click()
            second=page.locator('dialog.stock-ux-dialog .edit-form')
            second.locator('[name="sku"]').fill("CON-002")
            second.locator('[name="name"]').fill("Conector industrial")
            second.locator('[name="category"]').fill("Elétrico")
            second.locator('[name="minimum"]').fill("3")
            second.locator('button[type="submit"]').click()
            page.get_by_text("CON-002").first.wait_for()
            page.locator('[data-page="stockMovements"]').click()
            page.get_by_role("heading",name="Movimentos de stock").wait_for()
            page.get_by_role("button",name="Registar movimento").click()
            form=page.locator('dialog.sr-dialog .sr-dialog-form')
            # V12: a searchable popup keeps the actual select and form events.
            material = form.locator('select').first
            original_value = material.input_value()
            material.click()
            popup = page.locator('.sc-select-popup:popover-open')
            popup.wait_for()
            assert popup.get_by_role("listbox").count() == 1
            page.screenshot(path=str(CAPTURES/"enterprise-select-desktop.png"))
            popup.get_by_role("combobox").fill("no-such-option")
            popup.get_by_text("Nenhuma opção encontrada.").wait_for()
            page.keyboard.press("Escape")
            popup.wait_for(state="hidden")
            assert material.input_value() == original_value
            material.focus()
            page.keyboard.press("ArrowDown")
            popup.wait_for()
            page.keyboard.press("Enter")
            popup.wait_for(state="hidden")
            assert material.input_value() == original_value
            assert form.locator('[name="quantity"]').evaluate("(el) => el.getBoundingClientRect().width <= 180")
            page.screenshot(path=str(CAPTURES/"enterprise-movement-form-desktop.png"))
            form.locator('[name="quantity"]').fill("20")
            form.locator('button[type="submit"]').click()
            page.locator('.table-scroll tbody tr').first.wait_for()
            page.screenshot(path=str(CAPTURES/"movements-desktop.png"))
            page.locator('[data-page="suppliers"]').click()
            page.get_by_role("button",name="Novo fornecedor").click()
            form=page.locator('dialog.sr-dialog .sr-dialog-form')
            form.locator('[name="code"]').fill("FAP-001")
            form.locator('[name="name"]').fill("Fornecedor industrial")
            form.locator('button[type="submit"]').click()
            page.get_by_text("FAP-001").first.wait_for()
            page.screenshot(path=str(CAPTURES/"suppliers-desktop.png"))
            page.locator('[data-page="purchases"]').click()
            page.get_by_role("heading",name="Encomendas",exact=True).wait_for()
            page.get_by_role("button",name="Nova encomenda").click()
            form=page.locator('dialog.sr-dialog .sr-dialog-form')
            form.locator('[name="code"]').fill("PO-100")
            form.locator('[name="line_qty"]').fill("12")
            form.get_by_role("button",name="Adicionar linha").click()
            form.locator('[name="line_material"]').nth(1).select_option(index=1)
            form.locator('[name="line_qty"]').nth(1).fill("3")
            form.locator('button[type="submit"]').click()
            page.get_by_text("PO-100").first.wait_for()
            page.screenshot(path=str(CAPTURES/"purchases-desktop.png"))
            page.locator('[data-page="reservations"]').click()
            page.get_by_role("heading",name="Reservas de produção").wait_for()
            page.get_by_role("button",name="Nova reserva").click()
            form=page.locator('dialog.sr-dialog .sr-dialog-form')
            form.locator('[name="order_ref"]').fill("OP-101")
            form.locator('[name="quantity"]').fill("4")
            form.locator('button[type="submit"]').click()
            page.get_by_text("OP-101").first.wait_for()
            page.screenshot(path=str(CAPTURES/"reservations-desktop.png"))
            page.locator('[data-page="counts"]').click()
            page.get_by_role("heading",name="Inventário físico").wait_for()
            page.get_by_role("button",name="Nova contagem").click()
            form=page.locator('dialog.sr-dialog .sr-dialog-form')
            form.locator('[name="counted"]').fill("20")
            form.locator('button[type="submit"]').click()
            page.get_by_text("Pendente").first.wait_for()
            page.screenshot(path=str(CAPTURES/"counts-desktop.png"))
            page.locator('[data-page="scanner"]').click()
            page.get_by_role("heading",name="Leitor de materiais").wait_for()
            page.screenshot(path=str(CAPTURES/"scanner-desktop.png"))

            # Administration pages now use the same component design and real APIs.
            page.locator('[data-page="users"]').click()
            page.get_by_role("heading",name="Utilizadores").wait_for()
            page.get_by_role("button",name="Adicionar utilizador").click()
            user_form=page.locator('dialog.sr-dialog .sr-dialog-form')
            user_form.locator('[name="name"]').fill("Trabalhador Industrial")
            user_form.locator('[name="email"]').fill("worker@aect.example")
            user_form.locator('[name="password"]').fill("WorkerPassword12345")
            user_form.locator('[type="submit"]').click()
            page.get_by_text("Trabalhador Industrial").first.wait_for()
            page.screenshot(path=str(CAPTURES/"users-updated-desktop.png"))

            page.locator('[data-page="warehouses"]').click()
            page.get_by_role("heading",name="Armazéns",exact=True).wait_for()
            page.get_by_role("button",name="Novo armazém").click()
            warehouse_form=page.locator('dialog.sr-dialog .sr-dialog-form')
            warehouse_form.locator('[name="code"]').fill("ARM-02")
            warehouse_form.locator('[name="name"]').fill("Armazém secundário")
            warehouse_form.locator('[name="location"]').fill("Porto")
            warehouse_form.locator('[type="submit"]').click()
            page.get_by_text("Armazém secundário").first.wait_for()
            page.screenshot(path=str(CAPTURES/"warehouses-updated-desktop.png"))

            page.locator('[data-page="company"]').click()
            page.get_by_role("heading",name="Definições da empresa").wait_for()
            page.get_by_role("button",name="Editar empresa").click()
            company_form=page.locator('dialog.sr-dialog .sr-dialog-form')
            company_form.locator('[name="name"]').fill("Fábrica AECT Industrial")
            company_form.locator('[type="submit"]').click()
            page.get_by_text("Fábrica AECT Industrial").first.wait_for()
            page.screenshot(path=str(CAPTURES/"company-updated-desktop.png"))

            page.locator('[data-page="audit"]').click()
            page.get_by_role("heading",name="Auditoria").wait_for()
            page.locator('.sr-audit-filters [name="action"]').select_option("material.created")
            page.locator(".sr-audit-result tbody tr").filter(has_text="material.created").first.wait_for()
            page.screenshot(path=str(CAPTURES/"audit-updated-desktop.png"))
            with page.expect_download() as download_event:
                page.get_by_role("button",name="Exportar esta página CSV").click()
            assert download_event.value.suggested_filename == "stockcontrol-auditoria.csv"
            assert errors==[],errors
            context.close()

            mobile_ctx=browser.new_context(viewport={"width":390,"height":844},
                                           device_scale_factor=1,is_mobile=True,has_touch=True)
            mobile=mobile_ctx.new_page()
            mobile_errors=[]
            mobile.on("pageerror",lambda e:mobile_errors.append(str(e)))
            login(mobile,origin)
            mobile.screenshot(path=str(CAPTURES/"dashboard-mobile.png"))
            mobile.locator('#menu-toggle').click()
            mobile.locator('[data-page="inventory"]').click()
            mobile.get_by_role("heading",name="Inventário real").wait_for()
            mobile.screenshot(path=str(CAPTURES/"inventory-mobile.png"))
            mobile.get_by_role("button",name="Adicionar material").click()
            mobile.locator("dialog.stock-ux-dialog").wait_for()
            mobile.screenshot(path=str(CAPTURES/"inventory-modal-mobile.png"))
            mobile.keyboard.press("Escape")
            mobile.locator("dialog.stock-ux-dialog").wait_for(state="hidden")
            assert mobile.evaluate(
                "() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1"
            )
            assert mobile_errors==[],mobile_errors
            mobile_ctx.close()
            browser.close()
    finally:
        proc.terminate()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.kill()
