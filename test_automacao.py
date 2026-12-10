import unittest
import xml.etree.ElementTree as ET
from data_mapper import selecionar_exame, mapear_subexames
from browser_controller import incluir_subexames

XML = '''<Resultados><SuperExame><CodExmApoio>AM|TESTE|1</CodExmApoio>
<MaterialNome>ASPIRADO MEDULAR</MaterialNome><Exame idExame="2">
<ItemDeExame idItemDeExame="3"><Nome>NÃO USAR</Nome>
<Resultado idResultado="4" Nome="Descrição correta"><Conteudo>
<Valor idValor="5" Tipo="decimal"/><Valor idValor="6" Tipo="alfanumerico"/>
</Conteudo><UnidadeDeMedida>mg/dL</UnidadeDeMedida>
<ValorDeReferencia><Valor>Referência textual</Valor></ValorDeReferencia>
</Resultado></ItemDeExame></Exame></SuperExame></Resultados>'''


class Mapeamento(unittest.TestCase):
    def setUp(self):
        self.raiz = ET.fromstring(XML)
        self.exame = selecionar_exame(self.raiz, 'TESTE')

    def test_seis_campos_e_ids(self):
        dados = mapear_subexames(self.exame)
        self.assertEqual([s['mnemonico'] for s in dados], ['2.3.4.5', '2.3.4.6'])
        self.assertEqual(dados[0]['descricao'], 'Descrição correta')
        self.assertEqual(dados[0]['codigo_material'], 'AM')
        self.assertTrue(all(s['material'] == s['codigo_material'] == 'AM' for s in dados))
        self.assertEqual(dados[0]['unidade'], 'mg/dL')
        self.assertTrue(all(s['tipo_resultado'] == 'Alfanumérico' for s in dados))
        self.assertTrue(all(s['tipo_texto'] == 'Resultado' for s in dados))
        self.assertNotIn('texto_valor_referencia', dados[0])

    def test_sem_fallback_de_descricao(self):
        self.exame.find('.//Resultado').attrib.pop('Nome')
        self.assertEqual(mapear_subexames(self.exame)[0]['descricao'], '')

    def test_ausente_duplicado_e_mnemonico_exato(self):
        for nome in ('', 'OUTRO', 'test'):
            with self.assertRaises(ValueError):
                selecionar_exame(self.raiz, nome)
        self.raiz.append(ET.fromstring(ET.tostring(self.exame)))
        with self.assertRaises(ValueError):
            selecionar_exame(self.raiz, 'TESTE')

    def test_id_ausente_e_duplicado(self):
        valores = self.exame.findall('.//Conteudo/Valor')
        valores[1].set('idValor', '5')
        with self.assertRaises(ValueError):
            mapear_subexames(self.exame)
        valores[1].attrib.pop('idValor')
        with self.assertRaises(ValueError):
            mapear_subexames(self.exame)


HTML = '''<input name="$V_Mnemonico" value="TESTE"><input name="$V_Descricao" value="Cabeçalho original">
<input id="control_50"><input id="control_54"><input id="control_52">
<input id="control_56"><input id="control_55"><textarea id="control_51" onfocus="referenciaAcessada++" oninput="referenciaAcessada++">NÃO ALTERAR</textarea>
<select id="input_59"><option value="D">Decimal</option><option value="A">Alfanumérico</option></select><input id="multiplicador" value="2">
<select id="input_63"><option value="N">Nota</option><option value="R">Resultado</option></select><table id="grade"></table>
<input type="button" id="control_46" value="+" onclick="incluir()">
<input type="button" id="control_47" value="Limpar subexame" onclick="limpar()">
<button id="salvar" onclick="salvamentos++">Salvar</button>
<script>
window.salvamentos=0; window.inclusoes=0; window.referenciaAcessada=0; window.limpezas=0;
function limpar(){
  if(document.querySelectorAll('#grade tr').length !== inclusoes) throw Error('Limpeza antes da inclusão');
  limpezas++;
  for(let id of ['control_50','control_54','control_52','control_56','control_55']) document.getElementById(id).value='';
}
function incluir(){
  inclusoes++;
  let tr=document.createElement('tr');
  for(let id of ['control_50','control_54','control_52','control_56','control_55']){
    let td=document.createElement('td');td.textContent=document.getElementById(id).value;tr.appendChild(td);
  }
  let tipo=document.createElement('td');tipo.textContent=document.getElementById('input_59').selectedOptions?.[0]?.textContent || document.getElementById('input_59').value;tr.appendChild(tipo);
  let texto=document.createElement('td');texto.textContent=document.getElementById('input_63').selectedOptions?.[0]?.textContent || document.getElementById('input_63').value;tr.appendChild(texto);
  document.getElementById('grade').appendChild(tr);
}
</script>'''


class NavegadorLocal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls.p = sync_playwright().start()
        try:
            cls.browser = cls.p.chromium.launch(channel='chrome', headless=True)
        except Exception:
            cls.p.stop()
            raise

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.p.stop()

    def setUp(self):
        self.page = self.browser.new_page()
        self.page.set_content(HTML)
        self.dados = mapear_subexames(ET.fromstring(XML).find('SuperExame'))

    def tearDown(self):
        self.page.close()

    def test_inclusao_seis_campos_sem_salvar_e_sem_duplicar(self):
        self.assertEqual(incluir_subexames(self.page, self.dados, 'TESTE', lambda _: None), ['2.3.4.5','2.3.4.6'])
        self.assertEqual(self.page.locator('#grade tr').count(), 2)
        for n, sub in enumerate(self.dados):
            self.assertEqual(self.page.locator('#grade tr').nth(n).locator('td').all_text_contents(),
                             [sub[k] for k in ('mnemonico','descricao','codigo_material','material','unidade','tipo_resultado','tipo_texto')])
        self.assertEqual(incluir_subexames(self.page, self.dados, 'TESTE', lambda _: None), [])
        self.assertEqual(self.page.evaluate('salvamentos'), 0)
        self.assertEqual(self.page.evaluate('inclusoes'), 2)
        self.assertEqual(self.page.evaluate('limpezas'), 2)
        self.assertEqual(self.page.locator('[name="$V_Descricao"]').input_value(), 'Cabeçalho original')
        self.assertEqual(self.page.locator('#input_59').input_value(), 'A')
        self.assertEqual(self.page.locator('#control_51').input_value(), 'NÃO ALTERAR')
        self.assertEqual(self.page.evaluate('referenciaAcessada'), 0)
        self.assertEqual(self.page.locator('#multiplicador').input_value(), '2')
        self.assertEqual(self.page.locator('#input_63').input_value(), 'R')

    def test_limite_do_segundo_item_validado_antes_da_primeira_inclusao(self):
        self.page.locator('#control_54').evaluate('(e)=>e.maxLength=20')
        self.dados[1]['descricao'] = 'X' * 21
        with self.assertRaises(ValueError):
            incluir_subexames(self.page, self.dados, 'TESTE', lambda _: None)
        self.assertEqual(self.page.evaluate('inclusoes'), 0)
        self.assertEqual(self.page.locator('#control_50').input_value(), '')

    def test_rascunho_nao_sobrescrito(self):
        self.page.locator('#control_50').fill('RASCUNHO')
        with self.assertRaises(RuntimeError):
            incluir_subexames(self.page, self.dados, 'TESTE', lambda _: None)
        self.assertEqual(self.page.locator('#control_50').input_value(), 'RASCUNHO')
        self.assertEqual(self.page.evaluate('inclusoes'), 0)

    def test_mnemonico_diferente_nao_processado(self):
        with self.assertRaises(RuntimeError):
            incluir_subexames(self.page, self.dados, 'OUTRO', lambda _: None)
        self.assertEqual(self.page.evaluate('inclusoes'), 0)

    def test_botao_submit_bloqueado(self):
        self.page.locator('#control_46').evaluate('(e)=>e.type="submit"')
        with self.assertRaises(RuntimeError):
            incluir_subexames(self.page, self.dados, 'TESTE', lambda _: None)
        self.assertEqual(self.page.evaluate('inclusoes'), 0)

    def test_tipo_resultado_combo_personalizado(self):
        self.page.locator('#input_59').evaluate('''e => {e.outerHTML = `<input id="input_59" readonly onclick="document.getElementById('opcao').hidden=false"><div id="opcao" hidden onclick="document.getElementById('input_59').value='Alfanumérico';this.hidden=true">Alfanumérico</div>`;}''')
        incluir_subexames(self.page, self.dados, 'TESTE', lambda _: None)
        self.assertEqual(self.page.evaluate('inclusoes'), 2)
        self.assertEqual(self.page.evaluate('salvamentos'), 0)
        self.assertEqual(self.page.evaluate('referenciaAcessada'), 0)

    def test_tipo_inexistente_impede_inclusao(self):
        self.page.locator('#input_59 option[value="A"]').evaluate('(e)=>e.remove()')
        with self.assertRaises(RuntimeError):
            incluir_subexames(self.page, self.dados, 'TESTE', lambda _: None)
        self.assertEqual(self.page.evaluate('inclusoes'), 0)

    def test_tipo_texto_combo_personalizado(self):
        self.page.locator('#input_63').evaluate('''e => {e.outerHTML = `<input id="input_63" readonly onclick="document.getElementById('textoOpcao').hidden=false"><div id="textoOpcao" hidden onclick="document.getElementById('input_63').value='Resultado';this.hidden=true">Resultado</div>`;}''')
        incluir_subexames(self.page, self.dados, 'TESTE', lambda _: None)
        self.assertEqual(self.page.evaluate('inclusoes'), 2)
        self.assertEqual(self.page.evaluate('salvamentos'), 0)
        self.assertEqual(self.page.evaluate('referenciaAcessada'), 0)

    def test_limpeza_inoperante_interrompe_antes_do_proximo_subexame(self):
        self.page.locator('#control_47').evaluate('(e)=>e.onclick=()=>{}')
        with self.assertRaises(RuntimeError):
            incluir_subexames(self.page, self.dados, 'TESTE', lambda _: None)
        self.assertEqual(self.page.evaluate('inclusoes'), 1)
        self.assertEqual(self.page.evaluate('salvamentos'), 0)

    def test_limpeza_ausente_continua(self):
        self.page.locator('#control_47').evaluate('(e)=>e.remove()')
        incluir_subexames(self.page, self.dados, 'TESTE', lambda _: None)
        self.assertEqual(self.page.evaluate('inclusoes'), 2)
        self.assertEqual(self.page.evaluate('salvamentos'), 0)
        self.assertEqual(self.page.locator('#grade tr').nth(1).locator('td').first.inner_text(), '2.3.4.6')

    def test_limpeza_oculta_ou_desabilitada_continua(self):
        for atributo in ['hidden', 'disabled']:
            with self.subTest(atributo=atributo):
                self.page.set_content(HTML)
                self.page.locator('#control_47').evaluate('(e,a)=>e.setAttribute(a, "")', atributo)
                incluir_subexames(self.page, self.dados, 'TESTE', lambda _: None)
                self.assertEqual(self.page.evaluate('inclusoes'), 2)
                self.assertEqual(self.page.evaluate('salvamentos'), 0)

    def test_combos_zen_abrem_somente_pelas_setas(self):
        for seletor, id_num, desejado in [('#input_59', '59', 'Alfanumérico'), ('#input_63', '63', 'Resultado')]:
            self.page.locator(seletor).evaluate('''(e, p) => {
                e.outerHTML = `<input id="input_${p.id}" readonly><button type="button" id="btn_${p.id}" onclick="document.getElementById('opcao_${p.id}').hidden=false">▼</button><a id="opcao_${p.id}" hidden onclick="document.getElementById('input_${p.id}').value=this.textContent;this.hidden=true">${p.valor}</a>`;
            }''', {'id': id_num, 'valor': desejado})
        incluir_subexames(self.page, self.dados, 'TESTE', lambda _: None)
        self.assertEqual(self.page.evaluate('inclusoes'), 2)
        self.assertEqual(self.page.evaluate('salvamentos'), 0)
        self.assertEqual(self.page.evaluate('referenciaAcessada'), 0)

    def test_combo_zen_nao_confunde_texto_da_grade_e_opcao_oculta(self):
        # Reproduz a segunda inclusão: há texto igual na grade e listas antigas ocultas.
        self.page.locator('#grade').evaluate('e=>e.innerHTML="<caption><span>Alfanumérico</span><span>Resultado</span></caption>"')
        for seletor, numero, desejado in [('#input_59', '59', 'Alfanumérico'), ('#input_63', '63', 'Resultado')]:
            self.page.locator(seletor).evaluate('''(e,p)=>{
              e.outerHTML=`<input class="comboboxInput" id="input_${p.id}" readonly>
              <button id="btn_${p.id}" type="button" onclick="document.getElementById('lista_${p.id}').hidden=false">▼</button>
              <table hidden><tr id="item_99_${p.id}"><td><a>${p.valor}</a></td></tr></table>
              <table id="lista_${p.id}" hidden><tr id="item_0_${p.id}" onmousedown="document.getElementById('input_${p.id}').value='${p.valor}'" onmouseup="this.closest('table').hidden=true"><td><a href="#">${p.valor}</a></td></tr></table>`;
            }''', {'id': numero, 'valor': desejado})
        self.page.evaluate('''() => {const original=window.limpar;window.limpar=()=>{
            original();document.getElementById('input_59').value='';document.getElementById('input_63').value='';
        }}''')
        incluir_subexames(self.page, self.dados, 'TESTE', lambda _: None)
        self.assertEqual(self.page.evaluate('inclusoes'), 2)
        self.assertEqual(self.page.evaluate('salvamentos'), 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
