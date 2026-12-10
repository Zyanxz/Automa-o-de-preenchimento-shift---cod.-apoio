import xml.etree.ElementTree as ET

def ler_xml(caminho):
    tree = ET.parse(caminho)
    root = tree.getroot()

    dados = {
        'exame' : root.find('exame').text,
        
    }

    return dados