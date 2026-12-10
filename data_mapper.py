"""Mapeamento do cabeçalho e identificação hierárquica dos valores."""


def selecionar_exame(raiz, mnemonico, codigo=None):
    mnemonico = mnemonico.strip()
    if not mnemonico:
        raise ValueError('O Mnemônico da parte superior está vazio.')
    encontrados = []
    for exame in raiz.findall('SuperExame'):
        codigo_xml = (exame.findtext('CodExmApoio') or '').strip()
        partes = codigo_xml.split('|')
        if len(partes) == 3 and partes[1].strip() == mnemonico:
            if codigo is None or codigo_xml == codigo:
                encontrados.append(exame)
    if len(encontrados) != 1:
        raise ValueError(f'Mnemônico {mnemonico!r}: {len(encontrados)} correspondências no XML. '
                         'É necessário identificar um único exame; nenhum outro será processado.')
    return encontrados[0]


def mapear_subexames(super_exame):
    subexames = []
    codigos = set()
    codigo_apoio = (super_exame.findtext('CodExmApoio') or '').strip()
    codigo_material = codigo_apoio.split('|')[0].strip()
    if len(codigo_apoio.split('|')) != 3 or not codigo_material:
        raise ValueError('CodExmApoio inválido para extrair o código do material.')
    for exame in super_exame.findall('Exame'):
        for item in exame.findall('ItemDeExame'):
            for resultado in item.findall('Resultado'):
                for valor in resultado.findall('Conteudo/Valor'):
                    partes = [exame.get('idExame'), item.get('idItemDeExame'),
                              resultado.get('idResultado'), valor.get('idValor')]
                    if any(p is None or not p.strip() for p in partes):
                        raise ValueError(f'Identificador ausente na sequência: {partes}')
                    codigo = '.'.join(p.strip() for p in partes)
                    if codigo in codigos:
                        raise ValueError(f'Identificador de subexame duplicado: {codigo}')
                    codigos.add(codigo)
                    subexames.append({
                        'mnemonico': codigo,
                        'codigo_material': codigo_material,
                        'descricao': (resultado.get('Nome') or '').strip(),
                        'tipo_xml': valor.get('Tipo'),
                        'tipo_resultado': 'Alfanumérico',
                        'tipo_texto': 'Resultado',
                        'unidade': (resultado.findtext('UnidadeDeMedida') or '').strip(),
                        'material': codigo_material,
                    })
    return subexames


def mapear(exame):
    codigo = (exame.findtext('CodExmApoio') or '').strip()
    partes = codigo.split('|')
    if len(partes) != 3 or not partes[1]:
        raise ValueError(f'Código de apoio inesperado: {codigo!r}')
    metodos = list(dict.fromkeys((e.findtext('Metodo') or '').strip()
                                for e in exame.findall('Exame')))
    metodos = [m for m in metodos if m]
    if len(metodos) > 1:
        raise ValueError('Exame com vários métodos: é necessário definir a regra de cadastro.')
    campos = {'$V_Mnemonico': partes[1],
              '$V_Descricao': (exame.findtext('ExameNome') or '').strip(),
              '$V_Metodo': metodos[0] if metodos else ''}
    for nome, valor in campos.items():
        if len(valor) > 50:
            raise ValueError(f'{nome} tem {len(valor)} caracteres; o Shift aceita 50. Nenhum texto foi cortado.')
    return campos

