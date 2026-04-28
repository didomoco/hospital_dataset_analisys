# Especificações do Projeto - Análise de Dados Hospitalares (Processo Seletivo 2iM)

Este documento detalha as especificações técnicas, ferramentas e o fluxo de trabalho utilizado para a resolução do teste de Analista de Dados.

## 🤖 Inteligência Artificial Utilizada

Durante o desenvolvimento das análises e estruturação do projeto, foram utilizadas as seguintes IAs:

- **Claude Sonnet**
- **Gemini Pro 3.1**

### Como a IA foi utilizada

O uso das IAs foi focado na otimização e aceleração do processo de desenvolvimento, atuando de forma objetiva nas seguintes frentes:

1. **Geração e refatoração de código Python (Pandas/NumPy):** Auxílio na construção dos scripts de ETL, cálculos de indicadores e extração de insights a partir do arquivo `hospital_dataset_teste.csv`.
2. **Estruturação de Relatórios:** Formatação dos resultados, tabelas e insights gerados pelos scripts analíticos em relatórios descritivos claros, que compuseram o conteúdo final dos arquivos `.docx`.
3. **Resolução de Problemas (Debugging):** Identificação e correção de anomalias nos dados (ex: datas inválidas, lógica de cálculo para tempo de permanência, tratamento de dados faltantes).

## 🛠️ Bibliotecas e Ferramentas Usadas

- **Linguagem:** Python
- **Bibliotecas Python:**
  - `pandas`: Principal biblioteca para importação, manipulação, limpeza e agregação de dados tabulares.
  - `numpy`: Suporte a cálculos matemáticos e manipulação de valores nulos (NaN).
  - `warnings`: Controle de alertas durante a execução do código.
- **Ambientes de Desenvolvimento:**
  - **Jupyter Notebook (`.ipynb`):** Utilizado primariamente para testes exploratórios iterativos (`jupyter_notebook_para_testes_python_pandas.ipynb`).
  - **Scripts Python (`.py`):** Utilizados para consolidar a lógica e gerar as saídas definitivas de cada análise.
- **Softwares / Formatos de Arquivo:**
  - `CSV`: Origem dos dados brutos (`hospital_dataset_teste.csv`).
  - `DOCX`: Formato escolhido para a entrega dos relatórios textuais com base no resultado dos códigos, conforme exigido no `LEIAME.md`.

## 🔄 Fluxo de Trabalho

O projeto foi organizado de forma modular, dividindo as análises requeridas no teste em etapas e arquivos específicos. O fluxo ocorreu da seguinte forma:

1. **Testes Iniciais e Tratamento de Dados (ETL):**
   - Utilização do arquivo `jupyter_notebook_para_testes_python_pandas.ipynb` para o entendimento inicial das variáveis e criação das rotinas de limpeza.
   - Consolidação da extração, transformação e carregamento no `script_ETL_dados.py` para padronizar os dados antes das etapas seguintes.

2. **Análise Descritiva:**
   - Avaliação global do dataset, entendendo a distribuição das variáveis principais.
   - **Entrega correspondente:** `1.Analise_descritiva_planilha.docx`.

3. **Cálculo de Indicadores Hospitalares:**
   - Criação e execução do script `2_indicadores.py` para responder metricamente aos requisitos de: tempo médio de permanência, limite de atendimentos, taxas de alta matinal, relação CID x Procedimento, e taxa de reinternação.
   - **Entrega correspondente:** `2.Indicadores.docx`.

4. **Análise de Desempenho Hospitalar:**
   - Criação e execução do script `3_analise_desempenho_hospitalar.py` para levantar o Top 10 de maior volume, maior faturamento e menor custo focado nos agrupamentos de Médicos, Convênios, Especialidades e Setores.
   - **Entrega correspondente:** `3.Relatorio_desempenho_hospitalar.docx`.

5. **Avaliação da Qualidade dos Dados:**
   - Criação e execução do script `4_qualidade_dados_hospitalar.py` para auditar inconsistências lógicas na amostra (ex: datas de alta anteriores à data de admissão, preenchimento de prontuários nulos, etc.).
   - **Entrega correspondente:** `4.relatorio_qualidade_dados.docx`.
