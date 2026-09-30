from datetime import datetime

NOME_IMPRESSORA_PADRAO = "ELGIN L42PRO FULL"

def gerar_codigo_epl2(
    produto_nome: str,
    manipulado_por: str,
    manipulado_em: datetime,
    validade: datetime,
    armazenamento: str,
    quantidade: int = 1
) -> str:
    """Gera o comando EPL2 simplificado sem código de barras para etiqueta 60x40mm."""
    
    # Formata as datas no padrão DD/MM/YYYY HH:MM
    data_prep_str = manipulado_em.strftime("%d/%m/%Y %H:%M") if isinstance(manipulado_em, datetime) else str(manipulado_em)
    validade_str = validade.strftime("%d/%m/%Y") if isinstance(validade, datetime) else str(validade)
    
    # Trunca o nome do produto se for muito longo
    nome_curto = produto_nome[:22]
    
    return f"""
N
q480
Q320,24
A30,30,0,4,1,1,N,"{nome_curto}"
A30,80,0,2,1,1,N,"Manipulado por: {manipulado_por}"
A30,120,0,2,1,1,N,"Data Prep: {data_prep_str}"
A30,160,0,2,1,1,N,"Validade: {validade_str}"
A30,200,0,2,1,1,N,"Conservacao: {armazenamento}"
P{quantidade}
"""

def imprimir_etiqueta_epl2(codigo_epl2: str, nome_impressora: str = NOME_IMPRESSORA_PADRAO) -> bool:
    """
    Envia o código EPL2 direto para a impressora.
    Em ambiente Cloud (Linux/Railway), a impressão direta via Spooler do Windows
    não é executada no servidor. O comando EPL2 é retornado na resposta para uso cliente.
    """
    try:
        import win32print
        handle = win32print.OpenPrinter(nome_impressora)
        try:
            win32print.StartDocPrinter(handle, 1, ("Etiqueta_Sistema", None, "RAW"))
            win32print.StartPagePrinter(handle)
            win32print.WritePrinter(handle, codigo_epl2.encode('utf-8'))
            win32print.EndPagePrinter(handle)
            win32print.EndDocPrinter(handle)
            return True
        finally:
            win32print.ClosePrinter(handle)
    except ImportError:
        # Quando rodar no Linux / Cloud
        print("[Aviso] Executando em ambiente sem suporte a win32print (Linux/Nuvem).")
        return True
    except Exception as e:
        print(f"Erro ao imprimir via win32print: {e}")
        return False