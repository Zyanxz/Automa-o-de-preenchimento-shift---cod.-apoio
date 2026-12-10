AUTOMAÇÃO SHIFT — SUB EXAMES

1. Use o Chrome já preparado para automação pela porta 9222.
2. Abra Cadastro de exame de apoio nessa mesma janela.
3. Selecione o exame: o Mnemônico superior deve conter, por exemplo, CAMEDU.
4. Prepare a tela para edição e deixe os campos de Sub exames sem rascunho.
5. Execute no PowerShell:

python main.py --xml "C:\Users\user\Desktop\68b255f74d0e545a6476f9c0ce145304_modelos.xml" --aplicar

Sem --aplicar, apenas gera a prévia a partir do Mnemônico da tela.
Para prévia sem Chrome:
python main.py --xml "CAMINHO_DO_XML" --mnemonico CAMEDU

REGRAS
- Processa apenas a correspondência exata do Mnemônico superior.
- Havendo mais de um exame com esse Mnemônico, exige --codigo "AM|CAMEDU|1".
- Não altera nenhum campo do cabeçalho.
- Mnemônico do subexame: idExame.idItemDeExame.idResultado.idValor.
- Usa os IDs exatos do XML, sem renumerar pela posição nem inverter os níveis.
- Descrição: atributo Nome de Resultado; fica vazia quando ausente.
- Cód. material: primeira parte de CodExmApoio, antes de |.
- Material: mesmo valor de Cód. material (por exemplo AM).
- Unidade: UnidadeDeMedida de Resultado.
- Texto valor referência: ignorado; a automação não acessa esse campo.
- Tipo resultado: sempre Alfanumérico, independentemente do tipo no XML.
- Tipo do texto: sempre Resultado.
- Multiplicador fica para preenchimento manual.
- Preenche os seis campos e clica somente na inclusão de Sub exames (#control_46).
- NÃO clica em Salvar, não envia o formulário nem usa ENTER ou atalhos de salvar.
- Aguarda cada Mnemônico aparecer na grade antes de continuar.
- Ignora Mnemônicos já visíveis na grade; não atualiza essas linhas.
- Se houver erro, para sem repetir a inclusão. Confira a grade e o rascunho.
- Se a tela exigir algum dos campo manual, complete-o antes de executar.
- Não corta textos que excedam o limite dos campos.

O cadastro deve permanecer aberto para conferência. Fechar ou sair sem salvar
pode descartar os dados; a automação não salva por decisão do usuário.

DIAGNÓSTICO
python main.py --inspecionar
gera arquivo/campos_shift.json. O diagnóstico deve ser executado na tela correta.
Se aparecer zero cadastros encontrados, abra o cadastro no Chrome da porta 9222.

TESTES
python -m unittest test_automacao -v
Os testes de interface usam um formulário local simulado em Chrome headless.
Eles não representam homologação da aplicação Shift real.

DEPENDÊNCIA
Python com Playwright instalado: python -m pip install playwright
Os testes locais também exigem Google Chrome instalado.

Após confirmar cada inclusão na grade, clica em control_47 para limpar
os campos de Sub exames, inclusive após o último item. Se o botão estiver ausente, oculto ou desabilitado, continua normalmente
sem limpeza. Se o botão for clicado e não limpar, interrompe a execução. Nunca aciona Salvar.
