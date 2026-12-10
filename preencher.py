"""Preenche Sub exames do exame selecionado e inclui na grade, sem salvar."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from data_mapper import selecionar_exame, mapear_subexames
from browser_controller import localizar_frame, mnemonico_superior, incluir_subexames
from app_paths import pasta_aplicativo


def preparar(raiz, mnemonico, codigo=None):
    exame = selecionar_exame(raiz, mnemonico, codigo)
    dados = {'mnemonico_exame': mnemonico.strip(),
             'codigo_apoio': exame.findtext('CodExmApoio'),
             'subexames': mapear_subexames(exame)}
    destino = pasta_aplicativo() / 'arquivo' / 'subexames_selecionados.json'
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Exame: {mnemonico}; {len(dados["subexames"])} subexames. Prévia: {destino}')
    return dados


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--xml', required=True)
    parser.add_argument('--mnemonico', help='Prévia local, sem conectar ao Chrome')
    parser.add_argument('--codigo', help='Código completo para distinguir correspondências repetidas')
    parser.add_argument('--cdp', default='http://127.0.0.1:9222')
    parser.add_argument('--aplicar', action='store_true', help='Preencher os seis campos e incluir na grade; nunca salvar')
    args = parser.parse_args(argv)
    if args.mnemonico and args.aplicar:
        parser.error('--aplicar exige ler o Mnemônico da tela. Remova --mnemonico.')
    raiz = ET.parse(args.xml).getroot()
    if args.mnemonico:
        print(json.dumps(preparar(raiz, args.mnemonico, args.codigo), ensure_ascii=False, indent=2))
        return
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp(args.cdp, timeout=10000)
        except Exception as erro:
            raise RuntimeError('Chrome não acessível pela porta de depuração. Abra o Chrome de automação e o cadastro nessa mesma janela.') from erro
        frame = localizar_frame(browser)
        mnemonico = mnemonico_superior(frame)
        dados = preparar(raiz, mnemonico, args.codigo)
        if not args.aplicar:
            print('Prévia gerada. Acrescente --aplicar para preencher e incluir na grade, sem salvar.')
            return
        pasta = pasta_aplicativo() / 'logs'
        pasta.mkdir(exist_ok=True)
        def registrar(texto):
            print(texto)
            with (pasta / 'execucao.log').open('a', encoding='utf-8') as log:
                log.write(texto + '\n')
        try:
            incluidos = incluir_subexames(frame, dados['subexames'], mnemonico, registrar)
        except Exception:
            registrar('Execução interrompida. Confira a grade e o rascunho antes de tentar novamente; nenhuma ação de salvar foi executada pelo script.')
            raise
        registrar(f'Concluído: {len(incluidos)} inclusões na grade. Nenhuma ação de salvar foi executada. Confira a tela.')


if __name__ == '__main__':
    try:
        main()
    except (Exception, KeyboardInterrupt) as erro:
        raise SystemExit(str(erro) or 'Execução interrompida.')
