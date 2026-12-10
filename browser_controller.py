"""Preenche Sub exames, ignora referência e nunca aciona Salvar."""
import re
import unicodedata

SELETORES = {
    'mnemonico': '#control_50',
    'descricao': '#control_54',
    'codigo_material': '#control_52',
    'material': '#control_56',
    'unidade': '#control_55',
}
FRAME = 's01.iu.interface.b2b.configuracao.cadastro.ExameApoio.cls'


def localizar_frame(browser):
    frames = [f for ctx in browser.contexts for page in ctx.pages for f in page.frames if FRAME in f.url]
    if len(frames) != 1:
        raise RuntimeError(f'Esperado um cadastro de exame de apoio aberto no Chrome da porta 9222; encontrados: {len(frames)}.')
    return frames[0]


def mnemonico_superior(frame):
    campo = frame.locator('[name="$V_Mnemonico"]')
    if campo.count() != 1 or not campo.is_visible():
        raise RuntimeError('Mnemônico superior não localizado.')
    valor = campo.input_value().strip()
    if not valor:
        raise RuntimeError('Selecione o exame na parte superior antes de executar.')
    return valor


def cabecalho(frame):
    return frame.locator('[name^="$V_"]').evaluate_all('''es => es.map(e => ({
        name:e.name, value:e.value, checked:e.checked
    }))''')


def presentes(frame):
    texto = frame.locator('body').inner_text()
    return set(re.findall(r'(?<![\d.])\d+\.\d+\.\d+\.\d+(?![\d.])', texto))


def normalizar(texto):
    return ''.join(c for c in unicodedata.normalize('NFD', texto.strip().lower())
                   if unicodedata.category(c) != 'Mn')


def selecionar_opcao(frame, seletor, desejado, nome, forcar=False):
    campo = frame.locator(seletor)
    if campo.count() != 1 or not campo.is_visible() or not campo.is_enabled():
        raise RuntimeError(f'Campo {nome} não disponível em Sub exames.')
    tag = campo.evaluate('(e) => e.tagName.toLowerCase()')
    if tag == 'select':
        opcoes = campo.locator('option').evaluate_all('es => es.map(e => ({texto:e.textContent, valor:e.value}))')
        encontradas = [o for o in opcoes if normalizar(o['texto']) == normalizar(desejado)]
        if len(encontradas) != 1:
            raise RuntimeError(f'Opção {desejado} não identificada de forma única em {nome}.')
        campo.select_option(value=encontradas[0]['valor'])
        selecionado = campo.locator('option:checked').inner_text()
    else:
        if not forcar and normalizar(campo.input_value()) == normalizar(desejado):
            return
        # Os combos Zen abrem pela imagem btn_N; o input readonly só recebe foco.
        seta = frame.locator(seletor.replace('#input_', '#btn_'))
        if seta.count() == 1 and seta.is_visible():
            seta.click()
        else:
            campo.click()
        padrao = r'alfanum[eé]rico' if normalizar(desejado) == 'alfanumerico' else re.escape(desejado)
        expressao = re.compile(r'^\s*' + padrao + r'\s*$', re.I)
        numero = re.fullmatch(r'#input_(\d+)', seletor)
        linhas_zen = f'tr[id^="item_"][id$="_{numero[1]}"]' if numero else None
        # Não procura na grade: ela também contém textos como Alfanumérico.
        if linhas_zen and ('comboboxInput' in (campo.get_attribute('class') or '')
                           or frame.locator(linhas_zen).count()):
            opcoes = frame.locator(linhas_zen + ':visible').filter(has_text=expressao)
        else:
            opcoes = frame.get_by_text(expressao).filter(visible=True)
        try:
            opcoes.first.wait_for(state='visible', timeout=5000)
            visiveis = [o for o in opcoes.all() if o.is_visible()]
            if len(visiveis) != 1:
                raise RuntimeError(f'Opção {desejado} ambígua em {nome}.')
            visiveis[0].click()
        except Exception as erro:
            raise RuntimeError(f'Não foi possível selecionar {desejado} em {nome}. Nenhuma inclusão foi executada para esta linha.') from erro
        selecionado = campo.input_value()
    if normalizar(selecionado) != normalizar(desejado):
        raise RuntimeError(f'{nome} não ficou {desejado}. Confira a tela.')


def incluir_subexames(frame, subexames, mnemonico, registrar=print):
    if not subexames:
        raise ValueError('O exame selecionado não possui valores de subexames no XML.')
    original = cabecalho(frame)
    controles = {nome: frame.locator(seletor) for nome, seletor in SELETORES.items()}
    botao = frame.locator('#control_46')
    limpar = frame.locator('#control_47')
    if botao.count() != 1 or not botao.is_visible() or not botao.is_enabled():
        raise RuntimeError('Botão de inclusão de Sub exames não disponível.')
    if botao.get_attribute('type') != 'button':
        raise RuntimeError('O controle de inclusão não é um botão simples; execução interrompida.')
    identificacao = ' '.join(botao.get_attribute(a) or '' for a in ('value', 'title', 'aria-label', 'onclick'))
    if re.search(r'salvar|save|submit', identificacao, re.I):
        raise RuntimeError('Controle de inclusão incompatível. Nenhum botão foi clicado.')
    # Toda a validação de tamanho acontece antes da primeira inclusão.
    for nome, controle in controles.items():
        if controle.count() != 1 or not controle.is_visible() or not controle.is_editable():
            raise RuntimeError(f'Campo de Sub exames indisponível: {nome}. Prepare a tela para edição.')
        limite = controle.get_attribute('maxlength')
        for sub in subexames:
            if limite and int(limite) >= 0 and len(sub[nome]) > int(limite):
                raise ValueError(f'{nome} de {sub["mnemonico"]} excede o limite da tela. Nenhum texto será cortado.')
        if controle.input_value().strip():
            raise RuntimeError('Há um subexame em edição. Conclua ou limpe esse rascunho antes de executar.')
    existentes = presentes(frame)
    incluidos = []
    for sub in subexames:
        if mnemonico_superior(frame) != mnemonico or cabecalho(frame) != original:
            raise RuntimeError('O cabeçalho mudou durante a execução. Processo interrompido.')
        if sub['mnemonico'] in existentes:
            registrar(f'Já presente na grade: {sub["mnemonico"]}; ignorado.')
            continue
        for nome, controle in controles.items():
            controle.fill(sub[nome])
        selecionar_opcao(frame, '#input_59', 'Alfanumérico', 'Tipo resultado')
        selecionar_opcao(frame, '#input_63', 'Resultado', 'Tipo do texto')
        for nome, controle in controles.items():
            if controle.input_value() != sub[nome]:
                raise RuntimeError(f'A tela alterou {nome} do subexame {sub["mnemonico"]}. Confira o rascunho.')
        botao.click()
        # Se a inclusão for inconclusiva, não repete o clique.
        frame.get_by_text(sub['mnemonico'], exact=True).first.wait_for(state='visible', timeout=10000)
        if cabecalho(frame) != original:
            raise RuntimeError('Cabeçalho alterado após a inclusão. Confira a tela.')
        existentes.add(sub['mnemonico'])
        incluidos.append(sub['mnemonico'])
        registrar(f'Incluído na grade: {sub["mnemonico"]}.')
        if limpar.count() != 1 or not limpar.is_visible() or not limpar.is_enabled():
            registrar('control_47 indisponível; continuando sem limpeza.')
            continue
        identificacao_limpar = ' '.join(limpar.get_attribute(a) or '' for a in ('value', 'title', 'aria-label', 'onclick'))
        if limpar.get_attribute('type') != 'button' or re.search(r'salvar|save|submit', identificacao_limpar, re.I):
            registrar('control_47 incompatível; continuando sem clicar nesse controle.')
            continue
        limpar.click()
        for nome, controle in controles.items():
            if controle.input_value().strip():
                raise RuntimeError(f'O botão control_47 não limpou {nome}. Confira a tela antes de continuar.')
        if cabecalho(frame) != original:
            raise RuntimeError('O cabeçalho mudou após a limpeza. Processo interrompido.')
        registrar('Campos de Sub exames limpos pelo control_47.')
    return incluidos
