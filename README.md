# Artefato — "O que o relatório PPPoE revela sobre quedas em um provedor regional: energia, relâmpagos e triagem de assinantes instáveis" (SBRC 2027)

**Resumo do artigo.** Provedores regionais monitoram fibra via PPPoE, mas esse dado mínimo explica apenas metade das
quedas coletivas sem telemetria de planta. Cruzando seis meses de relatórios (283.397 sessões, 1.922 assinantes em dois
municípios conurbados de até 30 mil habitantes cada) com bases públicas de energia e relâmpagos por satélite, gatilhos
externos explicam 47,4% do volume de quedas em massa (33,3% de 318 eventos) e um único `NAS-Reboot` explica 0,6% (0,3%
dos eventos), enquanto 52,0% das quedas (66,4% dos eventos) ficam sem gatilho e 99,4% colapsam no código `Lost-Carrier`
por expiração de *keepalive*. Interrupções em A coincidem com C1 (14/17 vs. 2,3%) e nunca com C2 (0/17). Relâmpagos a
25 km antecedem 26,7% dos eventos (27,7% em [−30, +5) min; vs. 9,0%–9,5%) em 35 dias distintos e persistem dentro dos 75
dias de tempestade (55,7% vs. 24,7%, p = 0,0001; intradiário 13h–19h: 68,1% vs. 47,8%, p = 0,0014); controlando pelo
tamanho do evento, grandes eventos em C2 (n ≥ 300) reconectam em 1,8 min com ou sem relâmpago (p = 0,62), separando-se
de ANEEL (12,5 min), falhas localizadas em C2 (40,7 min) e `NAS-Reboot` (100,4 min). Na triagem mensal de quedas
individuais (4 pares homogêneos fev–jun, K = 120), a persistência empata com a regressão logística (lift 8,35 vs. 8,35;
novos instáveis 5,91–6,10).

**Resumo do artefato.** Dados pseudonimizados de sessões PPPoE, recortes sanitizados (Nível 1) das bases públicas
(ANEEL, INMET, GOES-16 GLM) e um único script, `codigo/pipeline.py`, que gera todos os números, testes de robustez,
tabelas e figuras do artigo em ~75 s (`v3.5`, incluindo coincidência pré-classificação `coincidencia_pre_classificacao`,
estratificação da reconexão por tamanho `religamento_por_tamanho`, tabela QP3 unificada nos 4 pares com *cluster
bootstrap* para todos os 7 métodos `qp3_4pares_unificado`, cobertura por gatilho `cobertura_por_gatilho`, testes
condicionais nos 75 dias de tempestade `teste_condicional_dias_tempestade`, análise de `Acct-Terminate-Cause`, controle
das 05:00 e unidade diária).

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

### Reivindicação 1 — metade das quedas ocorre em eventos em massa e 99,4% colapsam em `Lost-Carrier` (QP1; Tabela 2, Figura 1)
`pct_massa` = 52,0; `eventos` = 318 (`eventos_grupo`: predominantemente C1 204, predominantemente C2 87, ambos 27);
coincidência pré-classificação (detecção independente por partição antes do corte 80/20) em
`coincidencia_pre_classificacao` (C1: 225 eventos, 20 coincidentes em ±10 min = 8,9%; C2: 101 eventos, 18 coincidentes =
17,8%; 18 dos 318 eventos fundidos têm ≥10 assinantes em ambos); sensibilidade em `sens` (50,3–57,8%); composição de
causas em `causas_massa_vs_ind` (`Lost-Carrier` 72.630 = 99,4% e 317/318 eventos; único `NAS-Reboot` de 456 assinantes
em C2 com reconexão mediana de 100,4 min; `NAS-Error` 1 em massa e 163 em individuais); concentração por mês em
`qp1_mes.csv` (top 5% = 44,9–49,1% das quedas individuais; Gini 0,73–0,75).

### Reivindicação 2 — cobertura por gatilho e grandes interrupções de energia (QP2; Tabelas 3 e 4, Figura 2)
Cobertura completa por gatilho em `raios.cobertura_por_gatilho` (318 eventos / 73.089 quedas em massa): gatilhos
externos = 33,3% dos eventos / 47,4% das quedas (ANEEL 23 = 7,2% ev. / 13,7% quedas; só relâmpago 83 = 26,1% / 33,7%;
57,8% das quedas em C2), `NAS-Reboot` 1 (0,3% / 0,6%; 1,6% em C2) e sem gatilho externo 211 (66,4% / 52,0%; 70,1% dos
eventos e 60,3% das quedas em C1; 56,3% dos eventos e 40,6% das quedas em C2). `energia.csv` / `energia` (critério
primário: ≥10 assinantes distintos em [−5, +10) min; blocos diários): município A, ≥500 UC, C1: 14 de 17 (82,4%; 13/17 =
76,5% com evento em massa de 2 min) contra 2,3% no deslocamento rígido dentro do semestre (máx. 13,3%; p empírico 0,032;
Monte Carlo em blocos diários `B = 10.000`: média 2,30%, `p_mc` = 0,0001, `p_holm` = 0,0020) vs. C2 = 0/17 (0,0%);
município B, C1: 13 de 62 (21,0%; 13/62 em 2 min) contra 2,54% (`p_mc` = 0,0001), C2: 6 de 62 (9,7%; 6/62 em 2 min)
contra 0,82% (`p_mc` = 0,0001). Varredura de fuso em `fuso_varredura` (verificação da hora legal: A em 0 h confirmando
UTC−3 do servidor, B máximo em +1 h). Cobertura e detalhamento dos 3 episódios de B (1 alimentador exclusivo de C2 + 2
blecautes regionais em `ambos`) em `energia_cobertura` e `energia_episodios_B_C2`.

### Reivindicação 3 — atividade convectiva em dias de tempestade e reconexão controlada por tamanho (QP2; Tabela 5)
`raios.todos_25km`: 27,7% (88/318) em [−30, +5) min contra 9,5% (`p_mc` = 0,0001, `p_holm` = 0,0020), e 26,7% (85/318)
em [−30, 0) contra 9,0% (`p_ant_mc` = 0,0001); por grupo em `raios.C1_25km` (22,5% vs. 7,5%) e `raios.C2_25km`
(41,4% vs. 14,2%). Dias distintos e permutação por unidade diária em `raios.dias_distintos_25km`: total 35/127 dias
(`p_dia_mc` = 0,0001); C2 22/54 (`p_dia_mc` = 0,0001; Fisher diário OR = 2,28, p = 0,0096); C1 16/93 (`p_dia_mc` = 0,0245).
Testes condicionais restritos aos 75 dias com relâmpago em `raios.teste_condicional_dias_tempestade`: permutação entre
dias de tempestade preservando hora do dia = 55,7% vs. 24,7% (`p` = 0,0001; C2 67,9% vs. 32,4%, `p` = 0,0001; C1 49,5%
vs. 19,1%, `p` = 0,0002); deslocamento circular intradiário dentro da faixa 13h–19h = 68,1% vs. 47,8% (`p` = 0,0014;
C2 70,5% vs. 44,7%, `p` = 0,0034; C1 70,3% vs. 54,9%, `p` = 0,0656). Estratificação da reconexão por tamanho do evento
em `religamento_por_tamanho`: em C2 grande (`n ≥ 300`), só relâmpago (`N = 32`, 1,76 min) e sem gatilho (`N = 23`, 1,80
min) são indistinguíveis (Mann-Whitney `p = 0,6206`); na regressão OLS nos 67 eventos curtos (`≤ 3 min`), `log(n)` é
positivo (`t = 3,28`; Spearman `ρ = 0,385`, `p = 0,0203` em só relâmpago) e relâmpago é nulo (`t = −1,12`); os 18
eventos de C2 sem gatilho com mediana `> 3 min` são falhas pequenas e prolongadas (mediana 18 assinantes, 40,66 min, IQR
25,48–85,78). Demais regimes em `religamento_eventos` e `rotina_0500_reconexao`: controle 05:00 = 0,40 min (24 s; IQR
18–27 s); C1 com ANEEL = 12,49 min (IQR 2,71–34,38); `NAS-Reboot` = 100,4 min. Família primária de 20 testes (12 energia
+ 8 relâmpagos, Holm/BH) em `qp2_multiplos_testes`. Chuva auxiliar a ~65 km em `chuva.estacao_proxima_65km` (não
informativa para células convectivas locais; mantida no artefato para transparência).

### Reivindicação 4 — métricas simples igualam regressão logística na triagem mensal (QP3; Tabela 6)
Comparação homogênea dos 7 métodos sobre quedas individuais nos mesmos 4 pares de teste (`fev–jun`, `K = 120`, coorte
comum retrospectiva `U`, IC 95% por *cluster bootstrap* por assinante `B = 2.000` em `qp3_4pares_unificado`, gerado em
`resultados/tab_qp3.tex`): Dias com queda precisão 0,74 e lift 8,35 (IC 7,45–9,46; novos 5,93 [4,82–7,11]); Regressão
Logística 0,74 e 8,35 (7,46–9,43; novos 5,91 [4,85–7,09]; diferença pareada IC −0,23 a +0,24, P = 0,50); Contagem 0,63 e
7,09 (6,40–7,93; novos 6,10 [5,04–7,29]; diferença vs. persistência IC +0,81 a +1,78, P = 1,00); IForest 5 atrib. 0,50 e
5,62 (5,01–6,29); Regras 0,49 e 5,49 (4,93–6,16); IForest 6 atrib. 0,34 e 3,85 (3,26–4,50); Aleatório 0,10 e 1,14
(0,84–1,44). Fração de C2 entre crônicos `dias10` (excluídas quedas em massa): 31,0% vs. 28,5% na base. Os valores dos 5
pares não supervisionados (`qp3_detectores.csv`, `qp3_robustez`) são praticamente idênticos (persistência 8,29; contagem
7,06). Perfil de reconexão dos crônicos em `qp3_ablacao`.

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
