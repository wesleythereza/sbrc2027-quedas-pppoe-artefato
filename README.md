# Artefato — "Energia, raios ou rede? Quedas PPPoE de um provedor regional analisadas por sessões de assinantes e dados públicos de energia e relâmpagos" (SBRC 2027)

**Resumo do artigo.** Provedores pequenos veem a rede de acesso só pelo relatório de conexões. Cruzamos seis meses
desses relatórios de um provedor (283.397 sessões PPPoE, por assinante) com registros públicos de energia, chuva e
relâmpagos de satélite. Eventos em massa respondem por 52% das quedas. Em um município, 14 de 17 grandes interrupções
de energia coincidem com ≥10 assinantes em queda (13 com evento em massa de 2 min), contra 2,3% ao acaso; relâmpagos a
até 25 km ocorrem próximos a 27,7% dos eventos (26,7% estritamente nos 30 min anteriores), contra 9,5%, mas a chuva de
estações distantes não. A maioria dos eventos de um grupo não tem interrupção registrada, e muitos ocorrem próximos a relâmpagos com
religamento mediano abaixo de 2 min, pouco compatível com apagões prolongados abrangentes. Como aplicação, a
persistência lidera na recorrência (lift de 8,3 na coorte comum retrospectiva; desempenho próximo ao da contagem em
novos instáveis: 5,7 vs. 5,8).

**Resumo do artefato.** Dados pseudonimizados de sessões PPPoE, recortes sanitizados (Nível 1) das bases públicas
(ANEEL, INMET, GOES-16 GLM) e um único script, `codigo/pipeline.py`, que gera todos os números, testes de robustez,
tabelas e figuras do artigo em cerca de 1 min. Versão documental sincronizada com o manuscrito `v3.2` (código, dados e
saídas gerados sem alteração desde o commit de cálculo `b54727b`).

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
- Tempo total da reprodução: ~60 s numa CPU comum. Não usa GPU nem rede.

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
`default_rng(7)`; permutação Monte Carlo em blocos diários `default_rng(42)` (`B = 10.000` réplicas). Cada número do artigo
está em `resultados/results.json` ou nos CSVs de `resultados/`. Figuras geradas: `fig_metodo.pdf` = Figura 1;
`fig_eventos.pdf` e `fig_horario.pdf` = Figura 2 (a e b); `fig_energia.pdf` = Figura 3; `fig_lift.pdf` é suplementar.

### Reivindicação 1 — metade das quedas ocorre em eventos em massa (QP1; Tabela 2, Figura 2)
`pct_massa` = 52,0; `eventos` = 318 (`eventos_grupo`: predominantemente C1 204, predominantemente C2 87, ambos 27);
sensibilidade em `sens` (50,3–57,8%); concentração por mês em `qp1_mes.csv` (top 5% = 44,9–49,1% das quedas individuais;
Gini 0,73–0,75).

### Reivindicação 2 — grandes interrupções de energia coincidem com quedas de múltiplos assinantes (QP2; Tabela 3, Figura 3)
`energia.csv` / `energia` (critério primário: ≥10 assinantes distintos em [−5, +10) min; blocos diários): município A,
≥500 UC, C1: 14 de 17 (82,4%; 13/17 = 76,5% com evento em massa de 2 min) contra 2,3% no deslocamento rígido dentro do
semestre (máx. 13,3%; p empírico 0,032; Monte Carlo em blocos diários `B = 10.000`: média 2,30%, `p_mc` = 0,0001,
`p_holm` = 0,0020); município B, C1: 13 de 62 (21,0%; 13/62 em 2 min) contra 2,54% (`p_mc` = 0,0001), C2: 6 de 62 (9,7%;
6/62 em 2 min) contra 0,82% (`p_mc` = 0,0001). Varredura de fuso em `fuso_varredura` (B máximo em +1 h). Cobertura e
detalhamento dos 3 episódios de B em `energia_cobertura` e `energia_episodios_B_C2`.

### Reivindicação 3 — relâmpagos próximos associam-se a eventos em massa e religamento mediano curto é pouco compatível com apagões prolongados; chuva distante não (QP2)
`raios.todos_25km`: 27,7% (88/318) em [−30, +5) min contra 9,5% (máx. 16,9%; `p_mc` = 0,0001, `p_holm` = 0,0020), e 26,7%
(85/318) na janela estritamente antecedente [−30, 0) contra 9,0% (`p_ant_mc` = 0,0001); por grupo em `raios.C1_25km`
(22,5% vs. 7,5%) e `raios.C2_25km` (41,4% vs. 14,2%). Na sensibilidade a 50 km, `todos` e `C2` permanecem significativos
por Holm e BH (`p_holm` = 0,002), enquanto `C1_50km` (`p_mc` = 0,0124) passa por BH (`p_bh` = 0,0165), mas não por Holm
(`p_holm` = 0,0744). Composição dos eventos em `raios.composicao_C1/C2` (C2: 36 só com raio, 55,2% do volume acumulado de
picos de desconexão, contra 12,0 esperados). Duração de religamento em `religamento_eventos`: C2 só com raio tem mediana
das medianas 1,74 min e 100% dos eventos ≤5 min (76,9% das quedas ≤3 min), contra 12,49 min nos 20 eventos de C1 com
interrupção ANEEL (18,4% ≤3 min), pouco compatível com apagões prolongados abrangentes; contudo, eventos sem gatilho
externo (`nenhum`) também religam rapidamente (1,94 min em C1; 2,01 min em C2), de modo que os dados não distinguem, por
si, interrupções elétricas momentâneas de reinício rápido de ativo. Múltiplos testes (Holm e Benjamini-Hochberg sobre os
20 testes da QP2) em `qp2_multiplos_testes`. Chuva: `chuva.estacao_proxima_65km` (18,6% contra 15,9%; Fisher p = 0,846).

### Reivindicação 4 — a persistência simples lidera na recorrência (QP3; Tabela 4)
`qp3_detectores.csv` (K = 120, alvo `dias10` na coorte comum retrospectiva `U` entre `t` e `t+1`, `short_ind` unificado):
persistência precisão 0,72 e lift 8,3 (IC 95% aproximado: 7,9–8,7; amplitude 7,9–8,9 nos 5 pares); contagem 0,61 e 7,1
(6,6–7,5); regras 0,47 e 5,4; Isolation Forest (6 variáveis) 0,35 e 4,0; aleatório 0,10 e 1,1. Em "novos instáveis",
contagem (lift 5,8) e persistência (5,7) apresentam desempenho próximo. Ablação simétrica sem `User-Request` (5 contagens
de queda; lift 5,6), perfil de religamento dos crônicos em `qp3_ablacao`; coorte `U`, testes do sinal (unilateral p =
0,03125; bilateral p = 0,0625) e sementes em `qp3_coorte`, `qp3_pares` e `qp3_robustez`.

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
