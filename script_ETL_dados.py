import pandas as pd
import numpy as np

# --- 1. Carregamento e Limpeza Inicial do DataFrame ---

# Carregando o dataset com o separador correto
# Assumimos que o arquivo 'hospital_dataset_teste.csv' está no mesmo diretório do script.
df = pd.read_csv('hospital_dataset_teste.csv', sep=';')

# Padronizando nomes das colunas: remove espaços, converte para minúsculas e substitui espaços por '_'
df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')

# Renomeando colunas para maior clareza e consistência
df = df.rename(columns={
    'data_nascumento': 'data_nascimento',
    'id': 'id_paciente',
    'tempo_permanencia': 'tempo_permanencia_dias',
    'tempo_permanencia_esperado': 'tempo_permanencia_esperado_dias',
    'peso_nascimento': 'peso_nascimento_gramas',
    'total_custo': 'total_custo_reais',
    'total_faturado': 'total_faturado_reais'
})

# Convert monetary columns to numeric, interpreting "NULL" as NaN
for col in ('total_faturado_reais', 'total_custo_reais'):
    df[col] = pd.to_numeric(df[col], errors='coerce')

# Visualizar os valores negativos
df[df['total_faturado_reais'] < 0][['id_paciente', 'total_faturado_reais']]
df[df['total_custo_reais'] < 0][['id_paciente', 'total_custo_reais']]

# Converter para nulo
df.loc[df['total_faturado_reais'] < 0, 'total_faturado_reais'] = pd.NA
df.loc[df['total_custo_reais'] < 0, 'total_custo_reais'] = pd.NA

# Convertendo 'id_hospital' para tipo inteiro que aceita valores nulos (Int64 do Pandas)
df['id_hospital'] = df['id_hospital'].astype('Int64')

# Substituindo valores sentinela (inválidos) por NaN (Not a Number) nas colunas de identificação
df['prontuario'] = df['prontuario'].replace(['ID_INVÁLIDO', '###', '123'], pd.NA)
df['atendimento'] = df['atendimento'].replace(['ID_INVÁLIDO', '###', '123'], pd.NA)

# --- 2. Processamento das Datas de Admissão e Alta ---

# Definindo valores sentinela comuns em datas que devem ser tratados como nulos
sentinelas_data = ['99/99/9999', '31-02-2026', 'NULL', '']

# Limpando as colunas de data originais, substituindo sentinelas por NaN
admissao_limpa = df['data_admissao'].replace(sentinelas_data, pd.NA)
alta_limpa = df['data_alta'].replace(sentinelas_data, pd.NA)

# Convertendo as datas limpas para o tipo datetime
# 'dayfirst=True' para interpretar o formato DD/MM/YYYY
# 'errors='coerce'' para transformar qualquer data inválida em NaT (Not a Time)
df['data_admissao_dt'] = pd.to_datetime(admissao_limpa, dayfirst=True, errors='coerce')
df['data_alta_dt'] = pd.to_datetime(alta_limpa, dayfirst=True, errors='coerce')

# Reordenar as colunas para manter as novas colunas datetime ao lado das originais
cols_original = df.columns.tolist()
new_order = []
seen = set()
for col in cols_original:
    if col not in seen:
        new_order.append(col)
        seen.add(col)
    if col == 'data_admissao' and 'data_admissao_dt' not in seen:
        new_order.append('data_admissao_dt')
        seen.add('data_admissao_dt')
    if col == 'data_alta' and 'data_alta_dt' not in seen:
        new_order.append('data_alta_dt')
        seen.add('data_alta_dt')

for col in ['data_admissao_dt', 'data_alta_dt']:
    if col in df.columns and col not in seen:
        new_order.append(col)
        seen.add(col)
df = df.reindex(columns=new_order)

# --- 3. Tratamento de Inconsistências nas Datas de Admissão/Alta ---

# Flag para identificar casos onde a data de alta é anterior à data de admissão (erro lógico)
df['flag_alta_antes_admissao'] = (
    df['data_alta_dt'].notna() & 
    df['data_admissao_dt'].notna() & 
    (df['data_alta_dt'] < df['data_admissao_dt'])
)

# Invalidar as colunas datetime ('_dt') para os registros corrompidos
# Isso garante que esses registros não afetem cálculos de permanência
df.loc[df['flag_alta_antes_admissao'], ['data_admissao_dt', 'data_alta_dt']] = pd.NaT

# --- 4. Cálculo do Tempo de Permanência ---

# Calcular o tempo de permanência em dias (com precisão decimal)
# A diferença é calculada em segundos e convertida para dias
df['tempo_permanencia_dias_calculado'] = (
    (df['data_alta_dt'] - df['data_admissao_dt']).dt.total_seconds() / 86400
).round(2)

# Reordenar a coluna calculada para ficar ao lado da original
cols = df.columns.tolist()
if 'tempo_permanencia_dias_calculado' in cols:
    idx_tp = cols.index('tempo_permanencia_dias')
    cols.remove('tempo_permanencia_dias_calculado')
    cols.insert(idx_tp + 1, 'tempo_permanencia_dias_calculado')
df = df.reindex(columns=cols)

# --- 5. Processamento da Data de Nascimento ---

# 5.1. Conversão inicial de 'data_nascimento' para 'data_nascimento_ok' (string DD/MM/YYYY)
col_nasc = df['data_nascimento'].astype(str)
mask_dd = col_nasc.str.match(r'^\d{2}/\d{2}/\d{4}$') # Padrão DD/MM/YYYY
mask_yyyy = col_nasc.str.match(r'^\d{4}-\d{2}-\d{2}$') # Padrão YYYY-MM-DD

# Inicializa a coluna 'data_nascimento_ok' como tipo 'object' para aceitar strings e NaNs
df['data_nascimento_ok'] = pd.Series(index=df.index, dtype=object)
df.loc[mask_dd, 'data_nascimento_ok'] = col_nasc[mask_dd]
df.loc[mask_yyyy, 'data_nascimento_ok'] = pd.to_datetime(col_nasc[mask_yyyy], format='%Y-%m-%d', errors='coerce').dt.strftime('%d/%m/%Y')

# 5.2. Cascata de Recuperação para 'data_nascimento_ok' usando 'idade_paciente_dias'
# Garante que 'idade_paciente_dias' seja numérica
df['idade_paciente_dias'] = pd.to_numeric(df['idade_paciente_dias'], errors='coerce')

# Primeira tentativa: Conversão direta da string existente para datetime
simulacao_direta = pd.to_datetime(df['data_nascimento_ok'], dayfirst=True, errors='coerce')

# Segunda tentativa: Recuperação via Lógica A (Admissão - Dias) para quem falhou na primeira
mask_recuperacao = simulacao_direta.isna() & (df['idade_paciente_dias'] > 0) & (df['data_admissao_dt'].notna())
datas_recuperadas = df.loc[mask_recuperacao, 'data_admissao_dt'] - pd.to_timedelta(df.loc[mask_recuperacao, 'idade_paciente_dias'], unit='D')

# Consolidação da simulação final
simulacao_final = simulacao_direta.copy()
simulacao_final.loc[mask_recuperacao] = datas_recuperadas

# Aplica o resultado da cascata na coluna oficial 'data_nascimento_ok' (agora como datetime)
df['data_nascimento_ok'] = simulacao_final

# Reordenar a coluna para ficar ao lado da original
cols = df.columns.tolist()
idx = cols.index('data_nascimento')
if 'data_nascimento_ok' in cols:
    cols.remove('data_nascimento_ok')
    cols.insert(idx + 1, 'data_nascimento_ok')
df = df.reindex(columns=cols)

# --- 6. Tratamento de Idades e Peso (Valores Negativos e Recuperação Cruzada) ---

# Garantir que as colunas de idade e peso sejam numéricas
df['idade_paciente'] = pd.to_numeric(df['idade_paciente'], errors='coerce')
df['peso_nascimento_gramas'] = pd.to_numeric(df['peso_nascimento_gramas'], errors='coerce')

# 6.1. CENÁRIO 1: Recuperar 'idade_paciente' (Anos) usando 'idade_paciente_dias'
# Condição: idade_paciente_dias > 0 E idade_paciente < 0
mask_recuperar_anos = (df['idade_paciente_dias'] > 0) & (df['idade_paciente'] < 0) & (df['data_admissao_dt'].notna())
if mask_recuperar_anos.any():
    df.loc[mask_recuperar_anos, 'idade_paciente'] = (df.loc[mask_recuperar_anos, 'idade_paciente_dias'] // 365.25).astype(int)

# 6.2. CENÁRIO 2: Recuperar 'idade_paciente_dias' (Dias) usando 'idade_paciente' (Anos)
# Condição: idade_paciente > 0 E idade_paciente_dias < 0
mask_recuperar_dias = (df['idade_paciente'] > 0) & (df['idade_paciente_dias'] < 0) & (df['data_admissao_dt'].notna())
if mask_recuperar_dias.any():
    ano_nascimento = df.loc[mask_recuperar_dias, 'data_admissao_dt'].dt.year - df.loc[mask_recuperar_dias, 'idade_paciente']
    data_estimada_nasc = pd.to_datetime(ano_nascimento.astype(int).astype(str) + '-01-01', errors='coerce')
    df.loc[mask_recuperar_dias, 'idade_paciente_dias'] = (df.loc[mask_recuperar_dias, 'data_admissao_dt'] - data_estimada_nasc).dt.days

# 6.3. Invalidação de quaisquer valores negativos restantes (convertendo para NaN)
cols_criticas_numericas = ['idade_paciente', 'idade_paciente_dias', 'peso_nascimento_gramas']
for col in cols_criticas_numericas:
    if col in df.columns:
        df.loc[df[col] < 0, col] = np.nan

#Marcadores inválidos em ID_médico
invalid_medico_markers = ['ID_INVÁLIDO', '###', '123']
df['id_medico'] = df['id_medico'].replace(invalid_medico_markers, pd.NA)

# --- 7. Criação de Flags de Qualidade e Score ---

# Flags de inconsistência de datas de admissão/alta
df['flag_data_admissao_invalida'] = df['data_admissao_dt'].isna() & df['data_admissao'].notna()
df['flag_data_alta_invalida'] = df['data_alta_dt'].isna() & df['data_alta'].notna()
df['flag_sem_admissao'] = df['data_admissao_dt'].isna()
df['flag_sem_alta'] = df['data_alta_dt'].isna()

# Flag para permanência calculada nula (ocorre se admissão ou alta são NaT)
df['flag_permanencia_calculada_nula'] = df['tempo_permanencia_dias_calculado'].isna()

# Conversão temporária de 'tempo_permanencia_dias' para numérico para calcular divergência
temp_original_permanencia = df['tempo_permanencia_dias'].astype(str).str.strip().str.lower().replace({'dez': '10', 'erro': pd.NA, 'nan': pd.NA, 'none': pd.NA})
temp_original_permanencia = pd.to_numeric(temp_original_permanencia, errors='coerce')

# Cálculo da divergência entre permanência original e calculada
df['diff_permanencia'] = (temp_original_permanencia - df['tempo_permanencia_dias_calculado']).abs()
df['flag_divergencia_permanencia'] = df['diff_permanencia'] > 1 # Divergência maior que 1 dia

# Score de qualidade do registro (quanto mais flags, menor a qualidade)
flags_qualidade = [
    'flag_data_admissao_invalida', 'flag_data_alta_invalida',
    'flag_alta_antes_admissao', 'flag_sem_admissao',
    'flag_sem_alta', 'flag_divergencia_permanencia',
    'flag_permanencia_calculada_nula' # Adicionando esta flag ao score
]
df['qualidade_registro'] = 1 - df[flags_qualidade].sum(axis=1) / len(flags_qualidade)

# --- 8. Limpeza Final de Colunas Temporárias ---

# Remover colunas temporárias de teste ou de cálculo intermediário que não são necessárias no DataFrame final
colunas_temp_final = ['diff_permanencia'] # Adicione outras colunas temporárias se houver
df.drop(columns=[c for c in colunas_temp_final if c in df.columns], inplace=True)

# Remover as colunas originais que não são necessários no resultado final
cols_to_drop_original = ['data_admissao', 'data_alta', 'tempo_permanencia_dias', 'data_nascimento']
df.drop(columns=[c for c in cols_to_drop_original if c in df.columns], inplace=True)

# Exibir estatísticas de custo e faturamento do DataFrame final
# Garantir que as colunas monetárias estejam em float com 2 decimais
cols_money = ['total_custo_reais', 'total_faturado_reais']
for col in cols_money:
    df[col] = df[col].round(2)
print("\nDistribuições de custo e faturamento:")
print(df['total_custo_reais'].describe())
print(df['total_faturado_reais'].describe())

# Salvar os dados consolidados em Excel
excel_path = 'hospital_dataset_consolidado.xlsx'
df.to_excel(excel_path, index=False)
print(f"\nDataFrame salvo em {excel_path}")

# --- Fim do Processo de Extração e Transformação ---

# O DataFrame 'df' agora contém os dados limpos e transformados.
# Você pode adicionar aqui um comando para salvar o DataFrame, se desejar:
# df.to_csv('hospital_dataset_transformado.csv', index=False)
# df.to_excel('hospital_dataset_transformado.xlsx', index=False)
