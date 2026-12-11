# Artefato — "O que o relatório PPPoE revela sobre quedas em um provedor regional: energia, relâmpagos e triagem de assinantes instáveis" (SBRC 2027)

**Resumo do artigo.** Provedores regionais monitoram redes de fibra sobretudo pelo relatório PPPoE. Cruzamos seis meses
de relatórios de um provedor (283.397 sessões, 1.922 assinantes) em dois municípios conurbados sob distribuidoras
distintas com bases públicas de energia e relâmpagos por satélite. Eventos em massa respondem por 52% das quedas
(99,4% `Lost-Carrier`; um evento `NAS-Reboot` de 100,4 min), mas 66,4% dos eventos (52,0% das quedas em massa) ficam sem
gatilho externo identificado. Em A, 14 de 17 grandes interrupções elétricas coincidem com quedas em uma partição (C1;
contra 2,3% ao acaso) e nunca na outra (C2; 0/17). Relâmpagos a 25 km antecedem 27% dos eventos (27,7% em [−30, +5) min;
contra 9,0%–9,5%) em 35 dias distintos e persistem nos testes condicionais dentro dos 75 dias de tempestade (55,7% vs.
24,7%, p = 0,0001; intradiário 13h–19h: 68,1% vs. 47,8%, p = 0,0014), com reconexão mediana de 1,74 min (IQR 1,65–1,93;
todos ≤3 min) em C2 frente a 0,40 min às 05:00 e 12,5 min na ANEEL. Na triagem mensal, a persistência iguala a regressão
logística na recorrência (lift 8,3), e as métricas empatam em novos instáveis (lift 5,7–6,1).

**Resumo do artefato.** Dados pseudonimizados de sessões PPPoE, recortes sanitizados (Nível 1) das bases públicas
(ANEEL, INMET, GOES-16 GLM) e um único script, `codigo/pipeline.py`, que gera todos os números, testes de robustez,
tabelas e figuras do artigo em ~65 s (`v3.4`, incluindo cobertura por gatilho `cobertura_por_gatilho`, testes
condicionais nos 75 dias de tempestade `teste_condicional_dias_tempestade`, análise de `Acct-Terminate-Cause`, controle
das 05:00, unidade diária, sensibilidade de corte/sazonalidade, Regressão Logística supervisionada e *cluster bootstrap*).

## Estrutura do README.md
Selos considerados · Informações básicas · Dependências · Preocupações com segurança · Instalação · Teste mínimo ·
Experimentos (uma seção por reivindicação) · Estrutura do repositório · Pseudonimização · Definições · LICENSE.

## Selos considerados
Artefatos Disponíveis (SeloD), Artefatos Funcionais (SeloF), Artefatos Sustentáveis (SeloS) e Experimentos
Reprodutíveis (SeloR).

## Informações básicas
- Ambiente usado pelos autores: Linux (Ubuntu) / Windows, Python ≥ 3.10. No Windows, sem `make`, use os comandos `python`
  indicados abaixo.
- Hardware mínimo: 1 núcleo, 1 GB de RAM (pico medido: ~300 MB) e 50 MB de disco (dados: ~4 MB).
- Tempo total da reprodução: ~75 s numa CPU comum. Não usa GPU nem rede.

## Dependências
Pacotes Python em `requirements.txt`: `numpy >= 2.0`, `pandas >= 2.2`, `scipy >= 1.13`, `scikit-learn >= 1.5`,
`matplotlib >= 3.9`. Os dados já estão no repositório; a reprodução não acessa serviços de terceiros. Opcional e fora da
avaliação: `codigo/obter_raios_glm.py`, que regenera o arquivo de relâmpagos a partir do repositório público da NOAA
(requer `h5py`, acesso à internet e ~1 h).

## Preocupações com segurança
A execução não oferece risco ao avaliador: só lê os CSVs de `dados/` e escreve em `resultados/`. Os dados são
pseudonimizados e sanitizados contra trilateração espacial e busca direta por unidades consumidoras (ver abaixo);
pedimos que não se tente reidentificar assinantes, o provedor ou os municípios.

## Instalação
    python3 -m venv .venv && . .venv/bin/activate     # opcional
    make setup        # ou: python3 -m pip install -r requirements.txt

## Teste mínimo
    make teste        # ou: python3 codigo/teste_minimo.py
Em menos de 15 s, confere as dependências, a integridade dos dados (283.397 sessões, 1.922 assinantes, 44.116
relâmpagos) e o primeiro resultado do artigo (52% das quedas em eventos em massa; 318 eventos). Termina com
`Teste mínimo: APROVADO`.

## Experimentos
Um único comando reproduz todas as reivindicações:

    make clean && make    # ou: python3 codigo/pipeline.py

Sementes fixas: Isolation Forest `random_state=0` (e 0–9 na análise de sementes); detector aleatório
`default_rng(7)`; permutação Monte Carlo em blocos diários, unidade diária e *cluster bootstrap* por assinante
`default_rng(42)` (`B = 10.000` réplicas MC; `B = 2.000` *bootstrap*). Cada número do artigo está em
`resultados/results.json` ou nos CSVs de `resultados/`. Figuras geradas: `fig_eventos.pdf` e `fig_horario.pdf` =
Figura 1 (a e b); `fig_energia.pdf` = Figura 2 (painéis A e B); `fig_metodo.pdf` e `fig_lift.pdf` são suplementares.

### Reivindicação 1 — metade das quedas ocorre em eventos em massa e 99,4% são `Lost-Carrier` (QP1; Tabela 2, Figura 1)
`pct_massa` = 52,0; `eventos` = 318 (`eventos_grupo`: predominantemente C1 204, predominantemente C2 87, ambos 27);
sensibilidade em `sens` (50,3–57,8%); composição de causas em `causas_massa_vs_ind` (`Lost-Carrier` 72.630 = 99,4% e
317/318 eventos; único `NAS-Reboot` de 456 assinantes em C2 com reconexão mediana de 100,4 min; `NAS-Error` 1 em massa
e 163 em individuais); concentração por mês em `qp1_mes.csv` (top 5% = 44,9–49,1% das quedas individuais; Gini 0,73–0,75).

### Reivindicação 2 — cobertura por gatilho e grandes interrupções de energia (QP2; Tabelas 3 e 4, Figura 2)
Cobertura completa por gatilho em `raios.cobertura_por_gatilho` (318 eventos / 73.089 quedas em massa): ANEEL 23 (7,2%
ev. / 13,7% quedas), só relâmpago 83 (26,1% / 33,7%), `NAS-Reboot` 1 (0,3% / 0,6%) e sem gatilho externo 211 (66,4% /
52,0%; 70,1% dos eventos em C1 e 56,3% em C2). `energia.csv` / `energia` (critério primário: ≥10 assinantes distintos
em [−5, +10) min; blocos diários): município A, ≥500 UC, C1: 14 de 17 (82,4%; 13/17 = 76,5% com evento em massa de 2
min) contra 2,3% no deslocamento rígido dentro do semestre (máx. 13,3%; p empírico 0,032; Monte Carlo em blocos diários
`B = 10.000`: média 2,30%, `p_mc` = 0,0001, `p_holm` = 0,0020); município B, C1: 13 de 62 (21,0%; 13/62 em 2 min)
contra 2,54% (`p_mc` = 0,0001), C2: 6 de 62 (9,7%; 6/62 em 2 min) contra 0,82% (`p_mc` = 0,0001). Varredura de fuso em
`fuso_varredura` (verificação da hora legal: A em 0 h, B máximo em +1 h). Cobertura e detalhamento dos 3 episódios de B
em `energia_cobertura` e `energia_episodios_B_C2`.

### Reivindicação 3 — relâmpagos em dias distintos, teste condicional em dias de tempestade e reconexão (QP2; Tabela 5)
`raios.todos_25km`: 27,7% (88/318) em [−30, +5) min contra 9,5% (`p_mc` = 0,0001, `p_holm` = 0,0020), e 26,7% (85/318)
em [−30, 0) contra 9,0% (`p_ant_mc` = 0,0001); por grupo em `raios.C1_25km` (22,5% vs. 7,5%) e `raios.C2_25km`
(41,4% vs. 14,2%). Dias distintos e permutação por unidade diária em `raios.dias_distintos_25km`: total 35/127 dias
(`p_dia_mc` = 0,0001); C2 22/54 (`p_dia_mc` = 0,0001; Fisher diário OR = 2,28, p = 0,0096); C1 16/93 (`p_dia_mc` = 0,0245).
Testes condicionais restritos aos 75 dias com relâmpago em `raios.teste_condicional_dias_tempestade`: permutação entre
dias de tempestade preservando hora do dia = 55,7% vs. 24,7% (`p` = 0,0001; C2 67,9% vs. 32,4%, `p` = 0,0001; C1 49,5%
vs. 19,1%, `p` = 0,0002); deslocamento circular intradiário dentro da faixa 13h–19h = 68,1% vs. 47,8% (`p` = 0,0014;
C2 70,5% vs. 44,7%, `p` = 0,0034; C1 70,3% vs. 54,9%, `p` = 0,0656). Sensibilidade a 50 km (`C1_50km`: `p_bh` = 0,0165,
`p_holm` = 0,0744), limiar de grupo 70/30–95/5 (`raios.sens_limiar_grupo`) e sazonalidade (`raios.sazonalidade_qp2`:
jan–fev 47,0% vs. abr–jun 7,4%). Regimes de reconexão em `religamento_eventos` e `rotina_0500_reconexao`: controle das
05:00 = 0,40 min (24 s; IQR 18–27 s); C2 só relâmpago = 1,74 min (IQR 1,65–1,93 min, 100% ≤3 min); sem gatilho = 1,94
min em C1 (IQR 1,01–15,99) e 2,01 min em C2 (IQR 1,79–32,31); C1 com ANEEL = 12,49 min (IQR 2,71–34,38); `NAS-Reboot` =
100,4 min. Múltiplos testes (Holm e BH nos 20 testes) em `qp2_multiplos_testes`. Chuva auxiliar em
`chuva.estacao_proxima_65km` (18,6% vs. 15,9%; Fisher p = 0,846).

### Reivindicação 4 — métricas simples igualam regressão logística na recorrência e empatam em novos instáveis (QP3; Tabela 6)
`qp3_detectores.csv` (K = 120, alvo `dias10` na coorte comum retrospectiva `U`, IC 95% por *cluster bootstrap* por
assinante `B = 2.000` em `qp3_robustez.cluster_bootstrap_B2000`): persistência precisão 0,72 e lift 8,3 (IC 7,5–9,3);
contagem 0,61 e 7,1 (6,5–7,8; diferença bootstrap +0,80 a +1,75, P > 0 = 1,00); IForest 5 atrib. 0,49 e 5,6 (5,1–6,2);
regras 0,47 e 5,4 (4,9–6,0); IForest 6 atrib. 0,35 e 4,0 (3,4–4,6); aleatório 0,10 e 1,1 (0,8–1,3). Regressão Logística
supervisionada (4 pares `fev–jun`, `t−1→t` testado em `t→t+1`, `qp3_logreg_4pares`): lift 8,35 em recorrência (empate
exato com persistência 8,35; contagem 7,09) e 5,91 em novos instáveis (empatando dentro do ruído amostral com
persistência 5,93 e contagem 6,10; nos 5 pares: contagem 5,8 e persistência 5,7). Perfil de reconexão dos crônicos em
`qp3_ablacao`; coorte `U`, testes do sinal e sementes em `qp3_coorte`, `qp3_pares` e `qp3_robustez`.

## Estrutura do repositório
- `dados/sessoes_pseudonimizadas_2022H1.csv.gz` — 283.397 sessões PPPoE (jan–jun/2022) de 1.922 assinantes.
  Colunas: `assinante` (A0001–A1922), `grupo` (C1/C2), `inicio`, `fim` (truncados ao minuto), `duracao_min`,
  `religamento_s` (segundos até a próxima sessão do mesmo assinante, calculado antes do truncamento), `causa`.
- `dados/energia_interrupcoes_2022H1.csv` — interrupções de energia de 2022 (base pública da ANEEL) das áreas dos
  municípios A (UTC−3) e B (UTC−4): `inicio` truncado ao minuto, `uc` discretizado nos limiares avaliados
  (`1`, `200`, `500`, `1000`), `tipo` e `fato`.
- `dados/chuva_*_2022H1.csv` — precipitação horária (INMET, UTC) de três estações: município B, estação completa mais
  próxima (≈65 km) e estação de conferência.
- `dados/raios_glm_2022H1.csv` — 44.116 relâmpagos do sensor GLM do GOES-16 (`flash_quality_flag` = 0) a até 50 km do
  centro da área atendida: `hora` truncada ao minuto (UTC−3) e faixa `dist_km` (`25` para ≤25 km; `50` para 25–50 km),
  sem coordenadas nem distâncias exatas que permitam trilateração.
- `codigo/pipeline.py` — todas as análises (QP1, QP2, QP3, Monte Carlo, ablação, tabelas e figuras).
- `codigo/teste_minimo.py` — teste rápido de integridade e reprodução.
- `codigo/obter_raios_glm.py` — regenera `raios_glm_2022H1.csv` a partir do repositório público da NOAA (`--centro LAT LON`).

## Pseudonimização e Sanitização (Nível 1)
Os relatórios originais do sistema de gestão do provedor contêm dados pessoais e foram processados exclusivamente em
ambiente local dos autores; eles não fazem parte deste artefato. Antes da publicação:
1. Nome, login, endereço IP, endereço MAC (inclusive o fabricante) e volumes de tráfego foram removidos.
2. Cada assinante recebeu um identificador sequencial por permutação aleatória, sem tabela de correspondência.
3. Do endereço IP restou apenas o grupo de assinantes (`C1` ou `C2`).
4. Horários de início e fim foram truncados ao minuto (duração ao minuto inteiro; `religamento_s` calculado antes).
5. Nas bases públicas, foram removidos códigos/nomes de conjuntos elétricos, alimentadores, subestações, distribuidoras
   e estações; adicionalmente, os horários de energia e relâmpagos foram truncados ao minuto, as unidades consumidoras
   discretizadas nos limiares `{1, 200, 500, 1000}` e as distâncias do GLM discretizadas nas faixas `{25, 50}` km,
   impedindo trilateração espacial do centro e busca exata por contagem de consumidores.

Risco residual: mantidos os horários reais ao minuto de jan–jun/2022 para reprodutibilidade mensal e cruzamento temporal,
o confronto exaustivo com as bases nacionais completas da ANEEL e do INMET ainda poderia restringir a região geográfica
do provedor, e quem souber ao minuto diversas quedas de uma conexão específica poderia localizar seu identificador
pseudônimo (sem acesso a nome, endereço ou tráfego).

## Definições (iguais às do artigo)
- Queda de instabilidade: `causa` ∈ {Lost-Carrier, NAS-Error, NAS-Reboot}. NAS-Request às 00:30 (bloqueio por
  inadimplência) e User-Request às 05:00 (reinício programado) são rotinas confirmadas pelo provedor.
- Evento em massa: ≥10 assinantes distintos com queda no mesmo intervalo de 2 min; intervalos consecutivos são fundidos.
- Coincidência com energia (Tabela 3): ≥10 assinantes distintos do grupo com queda entre −5 e +10 min do início de
  interrupção não programada (mais verificação estrita por evento em massa em intervalo de 2 min). Hipótese nula
  avaliada tanto por 30 deslocamentos rígidos (±1 a ±15 dias, restritos ao semestre) quanto por permutação Monte Carlo em
  blocos diários (`B = 10.000` réplicas, deslocando em conjunto todos os registros do mesmo dia), com correções de Holm e
  Benjamini-Hochberg sobre os 20 testes da QP2.
- QP3: atributos do mês `t` e avaliação em `t+1` restritos à coorte comum `U = act[t] ∩ act[t+1]` (`1.655–1.692`
  assinantes/par), calculados sobre quedas individuais (com `short_ind` unificado em regras e Isolation Forest e
  `User-Request` indexado pelo mês de encerramento); ablação adicional do Isolation Forest com 5 variáveis exclusivas de
  queda (sem `User-Request`).

## LICENSE
Dados cedidos pelo provedor, que autorizou seu uso em pesquisa na forma pseudonimizada aqui publicada. Código sob
licença MIT; dados sob licença Creative Commons Atribuição 4.0 (CC BY 4.0). Ao usar este material, cite o artigo e este
depósito. Pedimos que não se tente reidentificar assinantes, o provedor ou os municípios.
