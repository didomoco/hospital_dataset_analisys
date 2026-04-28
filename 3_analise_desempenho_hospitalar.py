import pandas as pd
import numpy as np

# =============================================================================
# ANÁLISE DE DESEMPENHO HOSPITALAR
# Top 10 por: Atendimentos | Faturamento | Menor Custo Médio
# Dimensões: Médicos | Convênios | Especialidades | Setores
# =============================================================================

# --- 1. Carregamento e ETL (baseado em script.py) ---

df = pd.read_csv('hospital_dataset_teste.csv', sep=';')
df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')
df = df.rename(columns={
    'data_nascumento': 'data_nascimento',
    'id': 'id_paciente',
    'tempo_permanencia': 'tempo_permanencia_dias',
    'tempo_permanencia_esperado': 'tempo_permanencia_esperado_dias',
    'peso_nascimento': 'peso_nascimento_gramas',
    'total_custo': 'total_custo_reais',
    'total_faturado': 'total_faturado_reais'
})

for col in ('total_faturado_reais', 'total_custo_reais'):
    df[col] = pd.to_numeric(df[col], errors='coerce')

df.loc[df['total_faturado_reais'] < 0, 'total_faturado_reais'] = pd.NA
df.loc[df['total_custo_reais'] < 0, 'total_custo_reais'] = pd.NA
df['id_hospital'] = df['id_hospital'].astype('Int64')
df['prontuario'] = df['prontuario'].replace(['ID_INVÁLIDO', '###', '123'], pd.NA)
df['atendimento'] = df['atendimento'].replace(['ID_INVÁLIDO', '###', '123'], pd.NA)

invalid_medico_markers = ['ID_INVÁLIDO', '###', '123']
df['id_medico'] = df['id_medico'].replace(invalid_medico_markers, pd.NA)

sentinelas_data = ['99/99/9999', '31-02-2026', 'NULL', '']
df['data_admissao_dt'] = pd.to_datetime(
    df['data_admissao'].replace(sentinelas_data, pd.NA), dayfirst=True, errors='coerce'
)
df['data_alta_dt'] = pd.to_datetime(
    df['data_alta'].replace(sentinelas_data, pd.NA), dayfirst=True, errors='coerce'
)

flag_invertido = (
    df['data_alta_dt'].notna() & df['data_admissao_dt'].notna() &
    (df['data_alta_dt'] < df['data_admissao_dt'])
)
df.loc[flag_invertido, ['data_admissao_dt', 'data_alta_dt']] = pd.NaT

print("=" * 70)
print("  ANÁLISE DE DESEMPENHO HOSPITALAR")
print(f"  Total de registros carregados: {len(df):,}")
print("=" * 70)


# =============================================================================
# FUNÇÕES AUXILIARES
# =============================================================================

def fmt_brl(valor):
    """Formata valor como moeda BRL."""
    return f"R$ {valor:>15,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')

def fmt_int(valor):
    """Formata inteiro com separador de milhar."""
    return f"{int(valor):>10,}".replace(',', '.')

def print_top10(df_result, col_valor, label_valor, fmt_func, titulo):
    """Imprime tabela top 10 formatada no console."""
    print(f"\n  {'─'*60}")
    print(f"  {titulo}")
    print(f"  {'─'*60}")
    print(f"  {'#':>3}  {'Nome':<35}  {label_valor:>18}")
    print(f"  {'─'*3}  {'─'*35}  {'─'*18}")
    for i, row in enumerate(df_result.itertuples(), 1):
        nome = str(getattr(row, '_1') if hasattr(row, '_1') else row[1])
        # Truncar nomes longos (hashes de médico)
        nome_fmt = (nome[:32] + '...') if len(nome) > 35 else nome
        valor = getattr(row, col_valor)
        print(f"  {i:>3}. {nome_fmt:<35}  {fmt_func(valor):>18}")

def analisar_dimensao(df, group_col, label, secao):
    """
    Realiza a análise top 10 para uma dimensão (médico, convênio, etc).
    Retorna dicionário com os 3 DataFrames resultantes.
    """
    print(f"\n{'='*70}")
    print(f"  {secao}. {label.upper()}")
    print(f"{'='*70}")

    # --- Top 10: Atendimentos ---
    top_atend = (
        df.groupby(group_col)
        .size()
        .reset_index(name='atendimentos')
        .sort_values('atendimentos', ascending=False)
        .head(10)
        .reset_index(drop=True)
    )
    print_top10(
        top_atend, 'atendimentos', 'Atendimentos', fmt_int,
        f"Top 10 — Maior Quantidade de Atendimentos"
    )

    # --- Top 10: Faturamento ---
    top_fat = (
        df[df['total_faturado_reais'] > 0]
        .groupby(group_col)['total_faturado_reais']
        .sum()
        .reset_index(name='total_faturado_reais')
        .sort_values('total_faturado_reais', ascending=False)
        .head(10)
        .reset_index(drop=True)
    )
    print_top10(
        top_fat, 'total_faturado_reais', 'Faturamento Total', fmt_brl,
        f"Top 10 — Maior Faturamento Total"
    )

    # --- Top 10: Menor Custo Médio ---
    top_custo = (
        df[df['total_custo_reais'] > 0]
        .groupby(group_col)['total_custo_reais']
        .mean()
        .reset_index(name='custo_medio_reais')
        .sort_values('custo_medio_reais', ascending=True)
        .head(10)
        .reset_index(drop=True)
    )
    print_top10(
        top_custo, 'custo_medio_reais', 'Custo Médio', fmt_brl,
        f"Top 10 — Menor Custo Médio por Atendimento"
    )

    return {
        'atendimentos': top_atend,
        'faturamento': top_fat,
        'custo_medio': top_custo
    }


# =============================================================================
# EXECUÇÃO DA ANÁLISE
# =============================================================================

resultados = {}

resultados['medicos'] = analisar_dimensao(df, 'id_medico', 'Médicos', 'I')
resultados['convenios'] = analisar_dimensao(df, 'convenio', 'Convênios', 'II')
resultados['especialidades'] = analisar_dimensao(df, 'nome_especialidade', 'Especialidades', 'III')
resultados['setores'] = analisar_dimensao(df, 'unidade_servico', 'Setores (Unidades)', 'IV')


# =============================================================================
# EXPORTAÇÃO PARA EXCEL (aba por dimensão e métrica)
# =============================================================================

output_path = 'analise_desempenho_hospitalar.xlsx'
dimensao_labels = {
    'medicos': 'Médicos',
    'convenios': 'Convênios',
    'especialidades': 'Especialidades',
    'setores': 'Setores',
}
metrica_labels = {
    'atendimentos': 'Atendimentos',
    'faturamento': 'Faturamento',
    'custo_medio': 'Menor Custo',
}

with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
    for dim_key, metricas in resultados.items():
        dim_label = dimensao_labels[dim_key]
        for met_key, df_result in metricas.items():
            sheet_name = f"{dim_label[:10]} - {metrica_labels[met_key][:10]}"
            df_export = df_result.copy()
            df_export.index = range(1, len(df_export) + 1)
            df_export.index.name = 'Rank'
            df_export.to_excel(writer, sheet_name=sheet_name)

print(f"\n{'='*70}")
print(f"  Análise concluída. Resultados exportados para: {output_path}")
print(f"{'='*70}\n")
