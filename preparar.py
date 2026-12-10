"""Exporta o XML ou inspeciona os controles do iframe, sem preencher dados."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET


def converter(elemento):
    return {'tag': elemento.tag, 'atributos': elemento.attrib,
            'texto': (elemento.text or '').strip(),
            'filhos': [converter(filho) for filho in elemento]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--xml', type=Path)
    parser.add_argument('--inspecionar', action='store_true')
    parser.add_argument('--diagnosticar-tipos', action='store_true')
    parser.add_argument('--testar-selecoes', action='store_true')
    args = parser.parse_args()
    if not args.xml and not args.inspecionar and not args.diagnosticar_tipos and not args.testar_selecoes:
        parser.error('Informe --xml ARQUIVO ou --inspecionar')
    pasta = Path(__file__).resolve().parent / 'arquivo'
    pasta.mkdir(exist_ok=True)
    if args.xml:
        raiz = ET.parse(args.xml).getroot()
        exames = raiz.findall('SuperExame')
        (pasta / 'catalogo.json').write_text(json.dumps(converter(raiz), ensure_ascii=False, indent=2), encoding='utf-8')
        print(f'{len(exames)} exames exportados para arquivo/catalogo.json')
    if args.inspecionar or args.diagnosticar_tipos or args.testar_selecoes:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp('http://localhost:9222')
            candidatas = [page for ctx in browser.contexts for page in ctx.pages
                          if page.locator('iframe#frmContentZen').count() == 1]
            if len(candidatas) != 1:
                raise RuntimeError(f'{len(candidatas)} abas com frmContentZen. Deixe apenas uma aba do cadastro aberta.')
            handle = candidatas[0].locator('iframe#frmContentZen').element_handle()
            frame = handle.content_frame() if handle else None
            if frame is None:
                raise RuntimeError('Iframe ainda não carregado.')
            frame.wait_for_load_state('domcontentloaded')
            if args.testar_selecoes:
                from browser_controller import selecionar_opcao, cabecalho
                original = cabecalho(frame)
                selecionar_opcao(frame, '#input_59', 'Alfanumérico', 'Tipo resultado', forcar=True)
                selecionar_opcao(frame, '#input_63', 'Resultado', 'Tipo do texto', forcar=True)
                if cabecalho(frame) != original:
                    raise RuntimeError('Cabeçalho mudou durante o teste.')
                relatorio = {'tipo_resultado': frame.locator('#input_59').input_value(),
                             'tipo_texto': frame.locator('#input_63').input_value(),
                             'cabecalho_preservado': True,
                             'inclusao_acionada': False, 'salvar_acionado': False}
                (pasta / 'teste_selecoes_shift.json').write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding='utf-8')
                print(json.dumps(relatorio, ensure_ascii=False))
            if args.diagnosticar_tipos:
                import re
                candidatos = frame.get_by_text(re.compile('alfanum', re.I))
                if not any(c.is_visible() for c in candidatos.all()):
                    frame.locator('#btn_59').click()
                diagnostico = {
                    'opcoes': candidatos.evaluate_all('es => es.map(e => ({html:e.outerHTML, pai:e.parentElement.parentElement.outerHTML, visivel:!!e.getClientRects().length}))'),
                    'frames': [f.url for f in candidatas[0].frames],
                    'texto': frame.locator('body').inner_text()[-8000:],
                }
                (pasta / 'diagnostico_tipos.json').write_text(json.dumps(diagnostico, ensure_ascii=False, indent=2), encoding='utf-8')
                frame.locator('#input_59').press('Escape')
                print('Diagnóstico exportado para arquivo/diagnostico_tipos.json; sem inclusão nem salvamento.')
            campos = frame.locator('input, select, textarea, button').evaluate_all('''els => els.map(e => ({
                tag: e.tagName, id: e.id, name: e.name || '', type: e.type || '',
                title: e.title, placeholder: e.getAttribute('placeholder'),
                htmlControle: ['input_59','input_63'].includes(e.id) ? e.parentElement.outerHTML : undefined,
                valueBotao: ['button','submit'].includes(e.type) ? e.value : undefined,
                labels: Array.from(e.labels || []).map(l => l.innerText),
                text: e.tagName === 'BUTTON' ? e.innerText : '',
                disabled: e.disabled, maxLength: e.maxLength,
                visible: !!e.getClientRects().length,
                options: e.tagName === 'SELECT' ? Array.from(e.options).map(o => ({value:o.value, text:o.text})) : undefined
            }))''')
            (pasta / 'campos_shift.json').write_text(json.dumps(campos, ensure_ascii=False, indent=2), encoding='utf-8')
            print(f'{len(campos)} controles exportados para arquivo/campos_shift.json')


if __name__ == '__main__':
    main()
