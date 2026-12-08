import gspread
from oauth2client.service_account import ServiceAccountCredentials
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
import time
import sys
import re
import threading
import os

# Flag global para controle de acesso
pausar_monitoramento = False
# Lista global para rastrear drivers abertos
drivers_ativos = []

def limpar_sistema():
    # Comando matador direto e reto
    os.system('taskkill /f /im chromedriver.exe /t >nul 2>&1')
    os.system('taskkill /f /im chrome.exe /fi "WINDOWTITLE eq 300x300" /t >nul 2>&1')

# --- FUNCOES DE APOIO ---
def limpar_valor(texto):
    if not texto or texto == "-" or "N/D" in texto:
        return texto
    try:
        limpo = texto.replace("R$", "").replace(" ", "").replace(".", "").replace(",", ".")
        return float(limpo)
    except:
        return texto

def iniciar_driver():
    global drivers_ativos
    options = webdriver.ChromeOptions()
    options.add_argument("--window-size=300,300")
    options.add_argument("--window-position=-2000,0") 
    options.add_experimental_option('excludeSwitches', ['enable-logging'])
    
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    drivers_ativos.append(driver) # Adiciona a lista de controle
    return driver

def atualizar_aba(aba_nome):
    global pausar_monitoramento
    pausar_monitoramento = True 
    print(f"\n--- PAUSANDO MONITORAMENTO PARA ATUALIZAR {aba_nome.upper()} ---")
    
    driver = iniciar_driver()
    try:
        scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_name("credenciais.json", scope)
        client = gspread.authorize(creds)
        spreadsheet = client.open("opcoes")
        aba = spreadsheet.worksheet(aba_nome)

        # Coluna D = Ticker Opcao | Coluna H = Vencimento (para verificar preenchimento)
        col_d = aba.col_values(4) 
        col_h = aba.col_values(8) 

        tarefas = []
        for i in range(3, len(col_d)):
            ticker_opcao = col_d[i].strip()
            # Verifica se a coluna H (Vencimento) esta vazia para decidir se precisa atualizar
            if i < len(col_h) and col_h[i].strip() not in ["", "N/D"]:
                continue 
            if ticker_opcao:
                tarefas.append((i + 1, ticker_opcao.upper()))

        if tarefas:
            for row_idx, opcao in tarefas:
                print(f"--- [{opcao}]...", end=" ", flush=True)
                try:
                    driver.get(f"https://opcoes.net.br/{opcao}")
                    time.sleep(4)
                    
                    info_h1 = driver.find_element(By.TAG_NAME, "h1").text
                    
                    # Captura Acao (B) - Suporte ate 6 caracteres
                    m_acao = re.search(r"de\s+([A-Z0-9]{4,6})", info_h1)
                    acao_f = m_acao.group(1) if m_acao else "N/D"
                    
                    # Captura Tipo (F)
                    tipo_f = "Put" if "PUT" in info_h1.upper() else "Call"
                    
                    # Captura Strike (G) e Vencimento (H)
                    m_strike = re.search(r"Strike R\$\s*([\d,.]+)", info_h1)
                    strike_f = m_strike.group(1) if m_strike else "N/D"
                    m_venc = re.search(r"(\d{2}/\d{2}/\d{4})", info_h1)
                    venc_f = m_venc.group(1) if m_venc else "N/D"
                    
                    # Captura Premio Atual (I)
                    premio_f = "N/D"
                    for t, a in [(By.XPATH, "//table[contains(@class, 'table')]//tbody/tr[1]/td[5]"), (By.ID, "cotacao-valor")]:
                        try:
                            val = driver.find_element(t, a).text.strip()
                            if val and val != "-":
                                premio_f = val
                                break
                        except: continue

                    if premio_f != "N/D":
                        # ORDEM: B=Acao, C=Cotacao, D=TickerOpcao, E=Qtd, F=Tipo, G=Strike, H=Vencimento, I=PremioAtual
                        
                        aba.update(range_name=f"B{row_idx}", values=[[acao_f]])
                        
                        # --- NOVA LINHA: Aplica negrito ao ticker da ação na coluna B ---
                        aba.format(f"B{row_idx}", {"textFormat": {"bold": True, "fontFamily": "Google Sans Text"}})
                        
                        # Correcao GOOGLEFINANCE (B37 sem aspas)
                        f_finance = f'=GOOGLEFINANCE("BVMF:"&B{row_idx})' # =GOOGLEFINANCE("BVMF:"&B37)

                        aba.update(range_name=f"C{row_idx}", values=[[f_finance]], value_input_option='USER_ENTERED')
                        
                        aba.update(range_name=f"F{row_idx}", values=[[tipo_f]])
                        
                        # Atualiza G, H, I (Strike, Vencimento, Premio Atual)
                        aba.update(range_name=f"G{row_idx}:I{row_idx}", values=[[limpar_valor(strike_f), venc_f, limpar_valor(premio_f)]], value_input_option='USER_ENTERED')
                        
                        # Fórmulas K, L, M baseadas na nova ordem
                        # K (Premio Total) = E (Qtd) * I (Premio Unit)
                        # L (Spread R$) = SE(F="Call"; G-C; C-G)
                        # M: Spread %
                
                        f_premio_total = f'=-E{row_idx}*J{row_idx}'
                        f_spread_reais = f'=IF(F{row_idx}="Call"; G{row_idx}-C{row_idx}; C{row_idx}-G{row_idx})'
                        f_spread_porcent = f'=L{row_idx}/C{row_idx}'

                        aba.update(
                            range_name=f"K{row_idx}:M{row_idx}", 
                            values=[[f_premio_total, f_spread_reais, f_spread_porcent]],
                            value_input_option='USER_ENTERED'
                        )
                        print("OK")
                except: print("ERRO")
    finally:
        driver.quit()
        pausar_monitoramento = False
        print(f"--- ATUALIZACAO FINALIZADA. RETOMANDO MONITORAMENTO ---")

def loop_monitoramento():
    global pausar_monitoramento
    while True:
        if not pausar_monitoramento:
            try:
                driver_bg = iniciar_driver()
                scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
                creds = ServiceAccountCredentials.from_json_keyfile_name("credenciais.json", scope)
                client = gspread.authorize(creds)
                spreadsheet = client.open("opcoes")

                for aba_nome in ["Executadas", "Abertas"]:
                    if pausar_monitoramento: break
                    aba = spreadsheet.worksheet(aba_nome)
                    col_d = aba.col_values(4) # Ticker Opcao (D)
                    
                    for i in range(3, len(col_d)):
                        if pausar_monitoramento: break
                        opcao = col_d[i].strip()
                        if not opcao: continue
                        
                        driver_bg.get(f"https://opcoes.net.br/{opcao.upper()}")
                        time.sleep(3)
                        
                        premio_atual = "-"
                        for t, a in [(By.XPATH, "//table[contains(@class, 'table')]//tbody/tr[1]/td[5]"), (By.ID, "cotacao-valor")]:
                            try:
                                val = driver_bg.find_element(t, a).text.strip()
                                if val and val != "-":
                                    premio_atual = val
                                    break
                            except: continue
                        
                        if premio_atual != "-":
                            # Coluna I e o Premio Atual
                            aba.update(range_name=f"I{i+1}", values=[[limpar_valor(premio_atual)]], value_input_option='USER_ENTERED')
                
                driver_bg.quit()
            except:
                if 'driver_bg' in locals(): driver_bg.quit()
            
            for _ in range(300): 
                if pausar_monitoramento: break
                time.sleep(1)
        else:
            time.sleep(2)

if __name__ == "__main__":
    t_bg = threading.Thread(target=loop_monitoramento, daemon=True)
    t_bg.start()

    while True:
        print("\n" + "="*40)
        print("     SISTEMA - MONITORAMENTO ATIVO   ")
        print("="*40)
        print("1 - Atualizar EXECUTADAS")
        print("2 - Atualizar ABERTAS")
        print("3 - Sair")
        
        try:
            escolha = input("\nEscolha uma opcao: ")
            if escolha == '1': 
                atualizar_aba("Executadas")
            elif escolha == '2': 
                atualizar_aba("Abertas")
            elif escolha == '3':
                print("\n--- Encerrando... ---")
                limpar_sistema()
                os._exit(0) 

        except KeyboardInterrupt:
            limpar_sistema()
            os._exit(0)