"""Janela para selecionar o XML e usar o cadastro já aberto no Chrome."""
import contextlib
import json
from pathlib import Path
import queue
import sys
import threading


def autoteste():
    import xml.etree.ElementTree as ET
    from data_mapper import selecionar_exame, mapear_subexames
    from playwright.sync_api import sync_playwright
    raiz = ET.fromstring('<Resultados><SuperExame><CodExmApoio>AM|TESTE|1</CodExmApoio><Exame idExame="1"><ItemDeExame idItemDeExame="2"><Resultado Nome="Teste" idResultado="3"><Conteudo><Valor idValor="4"/></Conteudo></Resultado></ItemDeExame></Exame></SuperExame></Resultados>')
    assert mapear_subexames(selecionar_exame(raiz, 'TESTE'))[0]['mnemonico'] == '1.2.3.4'
    with sync_playwright() as p:
        assert p.chromium.name == 'chromium'
    import tkinter
    import preencher
    return {'ok': True, 'verificacoes': ['mapeamento XML', 'driver Playwright', 'interface Tkinter', 'modulo de preenchimento'], 'chrome_real_testado': False}


def interface():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    from tkinter.scrolledtext import ScrolledText
    from preencher import main
    janela = tk.Tk()
    janela.title('Shift — Sub exames')
    janela.geometry('760x540')
    janela.minsize(650, 440)
    painel = ttk.Frame(janela, padding=18)
    painel.pack(fill='both', expand=True)
    ttk.Label(painel, text='Preencher Sub exames', font=('Segoe UI', 17, 'bold')).pack(anchor='w')
    ttk.Label(painel, text='Selecione o XML e deixe o cadastro aberto no Chrome de automação (porta 9222).', wraplength=690).pack(anchor='w', pady=(6, 2))
    ttk.Label(painel, text='O Mnemônico superior identifica o exame. O aplicativo inclui na grade e nunca clica em Salvar.', wraplength=690).pack(anchor='w', pady=(0, 14))
    caminho = tk.StringVar()
    linha = ttk.Frame(painel)
    linha.pack(fill='x')
    entrada = ttk.Entry(linha, textvariable=caminho)
    entrada.pack(side='left', fill='x', expand=True)
    def escolher():
        selecionado = filedialog.askopenfilename(title='Selecionar XML de modelos', filetypes=[('XML', '*.xml')])
        if selecionado:
            caminho.set(selecionado)
    selecionar = ttk.Button(linha, text='Selecionar XML…', command=escolher)
    selecionar.pack(side='left', padx=(8, 0))
    codigo = tk.StringVar()
    ttk.Label(painel, text='Código completo (opcional, somente se o Mnemônico se repetir no XML):').pack(anchor='w', pady=(10, 2))
    entrada_codigo = ttk.Entry(painel, textvariable=codigo)
    entrada_codigo.pack(fill='x')
    acoes = ttk.Frame(painel)
    acoes.pack(fill='x', pady=12)
    saida = ScrolledText(painel, height=12, wrap='word', state='disabled')
    saida.pack(fill='both', expand=True)
    eventos = queue.Queue()
    executando = False
    class Escrita:
        def write(self, texto):
            if texto:
                eventos.put(('texto', texto))
            return len(texto)
        def flush(self):
            pass
    def iniciar(aplicar):
        nonlocal executando
        arquivo = Path(caminho.get().strip().strip('"'))
        if not arquivo.is_file():
            messagebox.showerror('Selecionar XML', 'Selecione um arquivo XML existente.')
            return
        argumentos = ['--xml', str(arquivo)]
        if codigo.get().strip():
            argumentos.extend(['--codigo', codigo.get().strip()])
        if aplicar:
            argumentos.append('--aplicar')
        executando = True
        for botao in (selecionar, previa, preencher):
            botao.configure(state='disabled')
        entrada.configure(state='disabled')
        entrada_codigo.configure(state='disabled')
        def trabalho():
            try:
                with contextlib.redirect_stdout(Escrita()), contextlib.redirect_stderr(Escrita()):
                    main(argumentos)
            except (Exception, SystemExit) as erro:
                eventos.put(('texto', f'\nNão foi possível concluir: {erro}\nConfira o cadastro aberto no Chrome. Nenhum comando de salvar foi acionado.\n'))
            finally:
                eventos.put(('fim', ''))
        threading.Thread(target=trabalho, daemon=True).start()
    previa = ttk.Button(acoes, text='Conferir exame do Chrome', command=lambda: iniciar(False))
    previa.pack(side='left')
    preencher = ttk.Button(acoes, text='Preencher e incluir — sem salvar', command=lambda: iniciar(True))
    preencher.pack(side='left', padx=8)
    def acompanhar():
        nonlocal executando
        while True:
            try:
                tipo, texto = eventos.get_nowait()
            except queue.Empty:
                break
            if tipo == 'fim':
                executando = False
                for controle in (selecionar, previa, preencher, entrada, entrada_codigo):
                    controle.configure(state='normal')
            else:
                saida.configure(state='normal')
                saida.insert('end', texto)
                saida.see('end')
                saida.configure(state='disabled')
        janela.after(100, acompanhar)
    def fechar():
        if executando:
            messagebox.showinfo('Execução em andamento', 'Aguarde a conclusão antes de fechar a janela.')
        else:
            janela.destroy()
    janela.protocol('WM_DELETE_WINDOW', fechar)
    acompanhar()
    janela.mainloop()


if __name__ == '__main__':
    if '--autoteste' in sys.argv:
        destino = Path(sys.argv[sys.argv.index('--relatorio') + 1])
        try:
            resultado = autoteste()
        except Exception as erro:
            destino.write_text(json.dumps({'ok': False, 'erro': str(erro)}), encoding='utf-8')
            raise SystemExit(1)
        destino.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding='utf-8')
    else:
        interface()
