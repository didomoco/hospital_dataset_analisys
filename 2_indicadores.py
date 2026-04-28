import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# ─────────────────────────────────────────────────────────────────
# Pré-requisito: executa o ETL principal antes de rodar este script
# ─────────────────────────────────────────────────────────────────
exec(open('script.py').read())

resultados = {}

# =================================================================
# I. TEMPO DE PERMANÊNCIA MÉDIO
# =================================================================
# Base: registros com tempo_permanencia_dias_calculado válido
# (excluídos: datas ausentes, inválidas ou alta antes da admissão)

tp = df['tempo_permanencia_dias_calculado'].dropna()

resultados['I'] = {
    'media_dias':   round(tp.mean(), 2),
    'mediana_dias': round(tp.median(), 2),
    'base':         len(tp),
    'excluidos':    len(df) - len(tp),
}

print("=" * 60)
print("I. TEMPO DE PERMANÊNCIA MÉDIO")
print("=" * 60)
print(f"  Média   : {resultados['I']['media_dias']} dias")
print(f"  Mediana : {resultados['I']['mediana_dias']} dias")
print(f"  Base    : {resultados['I']['base']} registros com permanência calculada")
print(f"  Excluídos (sem data válida): {resultados['I']['excluidos']}")


# =================================================================
# II. QUANTIDADE DE ATENDIMENTOS DENTRO DOS LIMITES
# =================================================================
# Limites vêm de limite_inferior e limite_superior (em dias)
# Convertidos para numérico; registros sem limite ou sem permanência
# são excluídos da base de cálculo

df['limite_inferior_num'] = pd.to_numeric(df['limite_inferior'], errors='coerce')
df['limite_superior_num'] = pd.to_numeric(df['limite_superior'], errors='coerce')

mask_base = (
    df['tempo_permanencia_dias_calculado'].notna() &
    df['limite_inferior_num'].notna() &
    df['limite_superior_num'].notna()
)
base_ii = mask_base.sum()

dentro = mask_base & (
    (df['tempo_permanencia_dias_calculado'] >= df['limite_inferior_num']) &
    (df['tempo_permanencia_dias_calculado'] <= df['limite_superior_num'])
)
abaixo = mask_base & (df['tempo_permanencia_dias_calculado'] < df['limite_inferior_num'])
acima  = mask_base & (df['tempo_permanencia_dias_calculado'] > df['limite_superior_num'])

resultados['II'] = {
    'base':              base_ii,
    'dentro':            int(dentro.sum()),
    'dentro_pct':        round(dentro.sum() / base_ii * 100, 1),
    'abaixo_limite':     int(abaixo.sum()),
    'abaixo_pct':        round(abaixo.sum() / base_ii * 100, 1),
    'acima_limite':      int(acima.sum()),
    'acima_pct':         round(acima.sum() / base_ii * 100, 1),
}

print()
print("=" * 60)
print("II. ATENDIMENTOS DENTRO DOS LIMITES DE PERMANÊNCIA")
print("=" * 60)
print(f"  Base válida              : {base_ii}")
print(f"  Dentro dos limites       : {resultados['II']['dentro']} ({resultados['II']['dentro_pct']}%)")
print(f"  Abaixo do limite inferior: {resultados['II']['abaixo_limite']} ({resultados['II']['abaixo_pct']}%)")
print(f"  Acima do limite superior : {resultados['II']['acima_limite']} ({resultados['II']['acima_pct']}%)")


# =================================================================
# III. TAXA DE ALTAS ATÉ AS 10 HORAS
# =================================================================
# Critério: hora da data_alta_dt < 10 (ou seja, até 09:59:59)
# Base: registros com data_alta_dt válida

mask_alta_valida = df['data_alta_dt'].notna()
base_iii = mask_alta_valida.sum()

alta_10h = mask_alta_valida & (df['data_alta_dt'].dt.hour < 10)

resultados['III'] = {
    'base':     base_iii,
    'alta_10h': int(alta_10h.sum()),
    'taxa_pct': round(alta_10h.sum() / base_iii * 100, 1),
}

print()
print("=" * 60)
print("III. TAXA DE ALTAS ATÉ AS 10H")
print("=" * 60)
print(f"  Base válida (tem data_alta_dt)  : {base_iii}")
print(f"  Altas até 09:59:59              : {resultados['III']['alta_10h']}")
print(f"  Taxa                            : {resultados['III']['taxa_pct']}%")


# =================================================================
# IV. RELAÇÃO CID / PROCEDIMENTO
# =================================================================
# CID = diagnostico_principal | Procedimentos = coluna 'procedimentos'
# Procedimentos podem ser múltiplos separados por '|'
# Análise: completude do par e média de procedimentos por CID

tem_cid  = df['diagnostico_principal'].notna()
tem_proc = df['procedimentos'].notna()

tem_ambos  = tem_cid & tem_proc
sem_proc   = tem_cid & ~tem_proc
sem_cid    = ~tem_cid & tem_proc
sem_ambos  = ~tem_cid & ~tem_proc

# Média de procedimentos por atendimento (quando tem ambos)
df_cp = df[tem_ambos].copy()
df_cp['n_proc'] = df_cp['procedimentos'].str.split('|').str.len()
media_proc = df_cp['n_proc'].mean()

# Top 5 CIDs por volume e média de procedimentos associados
top_cids = (
    df_cp.groupby('diagnostico_principal')['n_proc']
    .agg(qtd_atendimentos='count', media_procedimentos='mean')
    .sort_values('qtd_atendimentos', ascending=False)
    .head(5)
    .round(2)
    .reset_index()
)

resultados['IV'] = {
    'total':           len(df),
    'com_ambos':       int(tem_ambos.sum()),
    'com_ambos_pct':   round(tem_ambos.sum() / len(df) * 100, 1),
    'sem_proc':        int(sem_proc.sum()),
    'sem_proc_pct':    round(sem_proc.sum() / len(df) * 100, 1),
    'sem_cid':         int(sem_cid.sum()),
    'sem_cid_pct':     round(sem_cid.sum() / len(df) * 100, 1),
    'sem_ambos':       int(sem_ambos.sum()),
    'media_proc':      round(media_proc, 2),
    'top_cids':        top_cids,
}

print()
print("=" * 60)
print("IV. RELAÇÃO CID / PROCEDIMENTO")
print("=" * 60)
print(f"  Total de atendimentos             : {len(df)}")
print(f"  Com CID e Procedimento            : {resultados['IV']['com_ambos']} ({resultados['IV']['com_ambos_pct']}%)")
print(f"  Com CID, sem Procedimento         : {resultados['IV']['sem_proc']} ({resultados['IV']['sem_proc_pct']}%)")
print(f"  Com Procedimento, sem CID         : {resultados['IV']['sem_cid']} ({resultados['IV']['sem_cid_pct']}%)")
print(f"  Sem CID e sem Procedimento        : {resultados['IV']['sem_ambos']}")
print(f"  Média de procedimentos/atendimento: {resultados['IV']['media_proc']}")
print()
print("  Top 5 CIDs por volume:")
print(top_cids.to_string(index=False))


# =================================================================
# V. TAXA DE REINTERNAÇÃO EM 30 DIAS
# =================================================================
# Regra: prontuário = paciente (único), atendimento = visita (múltiplas)
# Reinternação: nova admissão em até 30 dias após a alta anterior
# do mesmo prontuário

# Base: registros com prontuário, admissão e alta válidos
df_r = df[
    df['prontuario'].notna() &
    df['data_admissao_dt'].notna() &
    df['data_alta_dt'].notna()
].copy()

df_r = df_r.sort_values(['prontuario', 'data_admissao_dt'])

# Para cada internação, busca a próxima admissão do mesmo prontuário
df_r['proxima_admissao'] = df_r.groupby('prontuario')['data_admissao_dt'].shift(-1)
df_r['dias_ate_reint'] = (df_r['proxima_admissao'] - df_r['data_alta_dt']).dt.days

# Reinternação válida: entre 0 e 30 dias (inclusive)
# Dias negativos indicam sobreposição de datas — descartados
reint = df_r[df_r['dias_ate_reint'].between(0, 30)]

total_pron    = df_r['prontuario'].nunique()
pron_reint    = reint['prontuario'].nunique()
eventos_reint = len(reint)

resultados['V'] = {
    'base_prontuarios':   total_pron,
    'base_registros':     len(df_r),
    'pron_reinternados':  pron_reint,
    'taxa_pct':           round(pron_reint / total_pron * 100, 1),
    'eventos_reint':      eventos_reint,
}

print()
print("=" * 60)
print("V. TAXA DE REINTERNAÇÃO EM 30 DIAS")
print("=" * 60)
print(f"  Prontuários únicos na base     : {total_pron}")
print(f"  Registros válidos              : {len(df_r)}")
print(f"  Prontuários com reinternação   : {pron_reint}")
print(f"  Taxa de reinternação           : {resultados['V']['taxa_pct']}%")
print(f"  Total de eventos de reinternação: {eventos_reint}")

print()
print("=" * 60)
print("RESUMO DOS INDICADORES")
print("=" * 60)
print(f"  I.   Permanência média      : {resultados['I']['media_dias']} dias")
print(f"  II.  Dentro dos limites     : {resultados['II']['dentro']} ({resultados['II']['dentro_pct']}%)")
print(f"  III. Taxa alta até 10h      : {resultados['III']['taxa_pct']}%")
print(f"  IV.  Par CID+Proc completo  : {resultados['IV']['com_ambos_pct']}% | Média {resultados['IV']['media_proc']} proc./atend.")
print(f"  V.   Taxa reinternação 30d  : {resultados['V']['taxa_pct']}%")
