# scraper_opcoes

Monitor de opções da B3 integrado a uma planilha do Google Sheets. Você cadastra o ticker da opção na planilha, e o programa busca os dados no site [opcoes.net.br](https://opcoes.net.br), preenche o resto da linha e mantém o prêmio atual atualizado enquanto estiver aberto.

## O que ele faz

- **Cadastro de opções novas (pelo menu):** para cada linha que tem só o ticker da opção, o programa abre a página dela no opcoes.net.br e preenche a ação-objeto, a cotação da ação, o tipo (Call/Put), o strike, o vencimento, o prêmio atual e as fórmulas de prêmio total e spread.
- **Monitoramento automático (em segundo plano):** a cada 5 minutos, mais ou menos, atualiza o prêmio atual de todas as opções das abas `Executadas` e `Abertas`. O monitoramento pausa sozinho enquanto um cadastro está rodando.

O Chrome é controlado pelo Selenium e abre numa janela pequena, posicionada fora da tela, para não atrapalhar o uso do computador.

## Estrutura da planilha

O programa procura uma planilha chamada **`opcoes`** com duas abas: **`Executadas`** e **`Abertas`**. Nas duas, a linha 3 é o cabeçalho e os dados começam na linha 4.

| Coluna | Conteúdo | Quem preenche |
|---|---|---|
| B | Ticker da ação (ex.: VALE3) | programa |
| C | Cotação da ação: `=GOOGLEFINANCE("BVMF:"&B4)` | programa |
| **D** | **Ticker da opção (ex.: VALEM54)** | **você** |
| E | Quantidade (negativa para posição vendida, ex.: -100) | você |
| F | Tipo (Call ou Put) | programa |
| G | Strike | programa |
| H | Vencimento | programa |
| I | Prêmio atual | programa (atualizado pelo monitoramento) |
| J | Prêmio unitário da sua operação (valor de entrada) | você |
| K | Prêmio total: `=-E4*J4` | programa |
| L | Spread em R$: `=IF(F4="Call"; G4-C4; C4-G4)` | programa |
| M | Spread em %: `=L4/C4` | programa |

> **Atenção:** o ticker da opção vai na coluna **D**. Se ele estiver em outra coluna, o programa não enxerga a linha.

A planilha precisa estar com a localidade **Brasil** (*Arquivo > Configurações*), porque as fórmulas usam `;` como separador e os vencimentos chegam no formato dd/mm/aaaa.

## Requisitos

- Windows (o programa usa `taskkill` para fechar o Chrome ao sair, e o script de compilação é um `.bat`)
- Python 3.10 ou mais novo
- Google Chrome instalado
- Uma conta de serviço do Google Cloud com acesso à planilha (veja [Configurando o acesso ao Google Sheets](#configurando-o-acesso-ao-google-sheets))

### Bibliotecas

| Biblioteca | Para que serve |
|---|---|
| [gspread](https://pypi.org/project/gspread/) | Ler e escrever na planilha do Google Sheets |
| [oauth2client](https://pypi.org/project/oauth2client/) | Autenticar com a chave da conta de serviço (`credenciais.json`) |
| [selenium](https://pypi.org/project/selenium/) | Controlar o Chrome para abrir as páginas do opcoes.net.br |
| [webdriver-manager](https://pypi.org/project/webdriver-manager/) | Baixar automaticamente o ChromeDriver compatível com o seu Chrome |
| [pyinstaller](https://pypi.org/project/pyinstaller/) | *(opcional)* Gerar o executável `.exe` |

As demais (`os`, `re`, `sys`, `threading`, `time`) já vêm com o Python.

```bash
pip install gspread oauth2client selenium webdriver-manager
```

Para gerar o `.exe`, instale também:

```bash
pip install pyinstaller
```

> O `oauth2client` foi descontinuado pelo Google (a última versão é a 4.1.3), mas o gspread 6 ainda aceita as credenciais dele.

## Configurando o acesso ao Google Sheets

O programa acessa a planilha por uma **conta de serviço** do Google Cloud, que funciona como um "usuário robô" com e-mail próprio.

1. Entre no [Google Cloud Console](https://console.cloud.google.com/) e crie um projeto (ou use um que você já tenha).
2. Em **APIs e serviços > Biblioteca**, ative a **Google Sheets API** e a **Google Drive API**. A do Drive é necessária porque o programa encontra a planilha pelo nome.
3. Em **IAM e administrador > Contas de serviço**, crie uma conta de serviço. Não é preciso dar nenhum papel a ela no projeto.
4. Abra a conta criada e vá em **Chaves > Adicionar chave > Criar nova chave**. Escolha **JSON** e baixe o arquivo.
5. Renomeie o arquivo para `credenciais.json` e coloque na pasta do projeto. Depois apague a cópia que ficou na pasta Downloads.
6. Copie o e-mail da conta de serviço (aparece no console e no campo `client_email` do JSON, terminando em `iam.gserviceaccount.com`) e compartilhe a planilha `opcoes` com ele como **Editor**.

## Como usar

1. Abra um terminal **dentro da pasta do projeto** e rode:

   ```bash
   python scraper_opcoes.py
   ```

   O programa procura o `credenciais.json` na pasta de onde ele é executado. Se for rodado de outra pasta, não encontra o arquivo.

2. O monitoramento começa sozinho, e o menu oferece:
   - `1`: cadastra as opções novas da aba **Executadas**
   - `2`: cadastra as opções novas da aba **Abertas**
   - `3`: sai e fecha o Chrome

3. Para cadastrar uma opção, preencha na planilha o ticker (coluna D), a quantidade (E) e o prêmio da operação (J). Depois escolha no menu a opção correspondente à aba.

Dicas:

- No cadastro, linhas que já têm vencimento (coluna H) são puladas. Para refazer uma linha, apague o vencimento dela e rode o cadastro de novo.
- O console mostra `OK` ou `ERRO` para cada ticker cadastrado. Se não aparecer nenhum dos dois, o site não mostrou prêmio para aquela opção (por exemplo, por falta de negócios), e a linha não é preenchida.

## Gerando o executável

Com o PyInstaller instalado, rode o `gera_exe.bat`. Ele gera o `scraper_opcoes.exe` na pasta do projeto e apaga os arquivos temporários (`build/`, `dist/` e o `.spec`).

O `credenciais.json` **não** vai dentro do `.exe`. Deixe os dois na mesma pasta e abra o `.exe` com duplo clique. Não use `--add-data` para embutir a chave: qualquer pessoa com o `.exe` conseguiria extraí-la.

## Estrutura do projeto

```
projeto_opções/
├── scraper_opcoes.py   # programa principal
├── gera_exe.bat        # gera o .exe com o PyInstaller
├── .gitignore          # impede que a chave e o .exe sejam enviados ao Git
├── README.md
└── credenciais.json    # sua chave do Google (não vai para o repositório)
```

## Limitações conhecidas

- A leitura depende do layout do opcoes.net.br (título `h1` da página e tabela de cotações). Se o site mudar, ela pode parar de funcionar.
- A API do Google Sheets aceita no máximo 60 escritas por minuto por usuário, e cada opção cadastrada faz 6. Cadastrando muitas de uma vez, algumas podem falhar com `ERRO`.
- Ao sair (opção 3 ou Ctrl+C no menu), o programa encerra **todos** os `chromedriver.exe` abertos no computador, inclusive os de outros programas.
- As cotações do Google Finance e do opcoes.net.br podem ter atraso.

## Segurança

O `credenciais.json` contém a chave privada da conta de serviço: com ele, qualquer pessoa consegue ler e alterar a planilha. Ele está no `.gitignore` e **nunca** deve ser enviado ao GitHub nem compartilhado.

Se a chave vazar, exclua-a em **IAM e administrador > Contas de serviço > Chaves** e gere uma nova. O compartilhamento da planilha continua valendo, porque é feito com o e-mail da conta, não com a chave.

## Aviso

Projeto pessoal e de estudo. Os dados vêm de fontes públicas e podem ter atraso ou erros, e o programa não é recomendação de investimento. Use com moderação e respeite os termos de uso do opcoes.net.br.
