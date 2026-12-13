# Artefato SBRC 2027 — versão 3.12

Artigo: **O que o relatório PPPoE revela sobre quedas em um provedor regional: energia, relâmpagos e triagem de assinantes instáveis**.

Esta versão incorpora os seis encaminhamentos autorizados pelo autor em 13/12/2026. Use a tag/release v3.13 e o pacote correspondente. As revisões anteriores permanecem documentadas como históricas. O manifesto identifica os arquivos científicos; metadados de PDFs regenerados podem diferir sem mudança dos resultados.

## Contribuição e limites

Um provedor, janeiro–junho de 2022: 283.397 sessões, 1.922 assinantes, 140.440 quedas e 318 eventos coletivos, que somam 52% das quedas. Energia/GLM apresentam excesso sobre nulos temporais correspondente a 32,1–36,4 pontos percentuais do volume coletivo. O complemento é residual estatístico, sem atribuição a causas internas. Reconexão descreve grupos de coincidência sob margem analítica, sem identificar mecanismos físicos. Recorrência e composição C2 não representam defeitos confirmados por chamados.

Na ablação, os quatro ganhos pontuais de recorrência são positivos. Após intervalos bootstrap básicos com ajuste Bonferroni sobre oito contrastes, apenas IForest de cinco atributos no alvo recorrência tem limite inferior acima de zero. Todos os intervalos ajustados de novos instáveis incluem zero. A inferência é exploratória e condicionada aos rankings, aos meses observados e à intercambialidade entre assinantes; não inclui toda a incerteza do reajuste nem validação em outra rede.

## Reprodução

Ambiente executado: Python 3.12.10 em Windows, versões exatas em `requirements-lock.txt`. Não se reivindica nova execução Linux nesta revisão.

```sh
python -m venv .venv
# Ativar conforme o sistema operacional.
python -m pip install -r requirements-lock.txt
python codigo/verificar_manifesto.py
python codigo/teste_minimo.py
python codigo/pipeline.py
python codigo/verificar_revisao.py
python codigo/verificar_v312.py
python codigo/verificar_v313.py
```

O comando principal executa os módulos `revisoes_v311.py`, `revisoes_v312.py` e `revisoes_v313.py` e grava todas as saídas em `resultados/`. Não usa GPU nem rede depois da instalação. A v3.12 executa 50.000 réplicas pareadas de ablação e 10.000 deslocamentos de cada cenário do detector, portanto demora mais que versões anteriores; reservar dezenas de minutos conforme CPU e ambiente. O uso de um thread BLAS pode reduzir variação de desempenho. Uma segunda execução integral, em pasta separada no mesmo ambiente, foi comparada campo a campo; veja `REPRODUCAO_V312.json`.

Saídas antigas v3.11 e a referência Poisson permanecem por rastreabilidade. Os ICs percentis marginais v3.11 não são a inferência conjunta usada na Tabela 7 v3.12. Os novos ICs usam método básico, mais réplicas e ajuste de família; diferenças em relação à v3.11 não decorrem apenas de multiplicidade. Não interpretar ausência de exclusão de zero como equivalência ou inexistência de efeito.

## Rastreabilidade das reivindicações

| Resultado | Arquivo ou chave em `resultados/` |
|---|---|
| Corpus e separação coletiva | `qp1_mes.csv`; `results.json`: `sessoes`, `assinantes`, `quedas`, `eventos`, `pct_massa` |
| Amplitude e volume dos eventos (sensibilidade v3.13) | `eventos_volume_v313.csv`, `qp1_amplitude_volume_v313.csv`; `qp1_sensibilidade_amplitude_v313` |
| Nulos exploratórios do detector | `detector_nulos_resumo_v312.csv`, `detector_nulos_replicas_v312.csv.gz`; `qp1_nulos_sincronismo_v312` |
| Coincidência e excesso externo | `raios.cobertura_nulo_excesso`, `raios.cobertura_excesso_dias_tempestade` |
| Oito testes primários QP2 com Holm | `qp2_familia_primaria_8`, sensibilidade `qp2_familia_primaria_8_episodio` |
| Contraste pareado em A | `contraste_A_pareado.csv`, `contraste_A_pareado_v311` |
| Reconexão e sobreviventes | `c2_sessoes_ativas_e_dispersao`, `religamento_equivalencia_e_regressao` |
| Exposição GLM intensa | `tost_exposicao_intensa_v311` |
| Triagem dos sete métodos | `qp3_4pares_unificado`, `tab_qp3.tex` |
| Ablação pareada e todos os alertas | `ablacao_coletivas_por_mes.csv`, `ablacao_coletivas_alertas.csv` |
| Oito ICs básicos ajustados, Tabela 7 | `ablacao_inferencia_familiar_v312.csv`; `qp3_ablacao_inferencia_v312` |
| 50.000 réplicas dos oito contrastes | `ablacao_bootstrap_lift_v312.csv.gz` |
| Tetos e normalização mensal | `qp3_tetos_por_mes.csv`, `qp3_lift_teto_por_mes_v312.csv` |
| Referência Poisson histórica | `qp1_poisson_referencia_independencia` — não é falso alarme real |

As duas famílias de oito têm perguntas diferentes: testes primários da QP2 e contrastes exploratórios da ablação QP3. Campos históricos `qp2_multiplos_testes` (20 testes) ou contendo `af` não mudam as definições primárias nem identificam frações causais. Protocolos e pressupostos estão em `PROTOCOLO_REVISAO.md` (v3.11 histórica) e `PROTOCOLO_V312.md`. A sensibilidade descritiva posterior ao parecer está em `PROTOCOLO_V313.md`; ela não altera as famílias inferenciais anteriores.

Na QP2, distinguir operadores: a contagem de assinantes por interrupção (Tabela 4/Figura 2) usa [-5,+10) minutos; a rotulação de coincidência a partir do início do evento usa extremos inclusivos, como na implementação histórica. O método explicita essa diferença. Não redefinimos silenciosamente rótulos e nulos de coincidência da QP2 nesta revisão.

## Nulos do detector

Todas as quedas entram nas simulações. A unidade observada é 394 blocos de dois minutos e 318 eventos após fusão. O deslocamento circular é independente por assinante: minutos rompe hora/calendário; dias inteiros preserva hora e altera alinhamento de mês/dia da semana. As emendas circulares, exposição/atividade e a não estacionariedade limitam ambos. Suas distribuições respondem a nulos distintos; não escolher a distribuição pelo resultado mais baixo. As médias não medem falsos alarmes reais. O intervalo Monte Carlo descreve incerteza da média simulada, não desempenho externo do detector.


## Revisão v3.13: o que mudou

- Resumo e Abstract ajustados para no máximo 10 linhas cada no PDF compilado, sem alterar o estilo SBC; PPPoE protegido contra hifenização.
- Figura 2: legenda interna corrigida para [-5,+10); curvas preservadas. As cópias de resultados e manuscrito correspondem.
- Sensibilidade descritiva pós-análise: 188 eventos com pico >=30 concentram 70.852 quedas (50,45% de todas as quedas). Os 130 menores somam 2.237 quedas (3,06% do volume coletivo). Soma dos picos e volume são medidas distintas. Cortes 50/100 também publicados, sem redefinir o detector.
- Explicado o alinhamento entre atributos individuais em t e alvo individual em t+1. Apenas IForest de cinco atributos na recorrência mantém IC ajustado positivo; a explicação de mecanismo continua hipótese.
- Cortadas repetições e a discussão redundante lift/teto. Mantidos autoria, 41 referências, famílias inferenciais e limites materiais.
- URL legível no PDF, fontes e distribuição na mesma versão. Não há nova coleta, validação de campo ou DOI inventado.

A revisão dirigida reproduziu a nova decomposição em pasta separada e verificou identidade dos seis insumos e dos resultados inferenciais preservados com a v3.12. A execução integral anterior, com 50.000 reamostragens e 20.000 nulos, permanece documentada em `REPRODUCAO_V312.json`. Esta descrição não afirma nova execução integral nem reprodução por outro pesquisador. Veja `REPRODUCAO_V313.json` e `REGISTRO_V313.md`.

Para reproduzir apenas as saídas novas a partir do pacote:

```sh
python codigo/revisoes_v313.py
python codigo/verificar_v313.py
```

Não chamar os eventos menores de falsos alarmes reais nem transferir a concentração de volume para uma afirmação de robustez de todos os estimandos da QP2/QP3.

## Arquivos e licenças

`dados/` contém os mesmos seis arquivos pseudonimizados e sanitizados da versão anterior. `codigo/` contém pipeline e verificações. `manuscrito/` contém fonte, bibliografia, estilo SBC original, figuras e PDF. Veja `COMPILACAO.md`. As 41 referências, autores e afiliação foram preservados; não houve nova coleta.

Código MIT; dados CC BY 4.0, conforme autorização previamente descrita. O pacote não reivindica selo de artefato. Os relatórios originais com dados pessoais não são distribuídos. O acordo do provedor mantém seu nome e os municípios sem identificação.

## Pseudonimização e risco residual

Processamento original local: removidos nome, login, IP, MAC e volumes; IDs pseudônimos sem tabela de correspondência; horários truncados ao minuto, mantendo reconexão calculada antes. Nas bases externas, nomes/códigos de conjuntos, estações e distribuidoras foram removidos, UCs discretizadas e distâncias GLM em 25/50 km. Essa sanitização reduz, mas não elimina, reidentificação por confronto de padrões temporais. Não tentar identificar assinantes, provedor ou municípios.

## Integridade

`MANIFEST.sha256` lista todos os arquivos científicos distribuídos. `VERIFICACAO.json` preserva os 45 checks v3.11; `VERIFICACAO_V312.json` registra as verificações inferenciais e `VERIFICACAO_V313.json` as verificações da revisão atual. O checksum externo identifica o ZIP, sem autorreferência. O manifesto certifica os bytes de `manuscrito/main.pdf` contidos neste pacote. Plataformas de disponibilização podem reprocessar uma cópia avulsa do PDF: nesse caso, deve-se conferir conteúdo e links, e não presumir identidade binária entre cópias. O checksum externo identifica especificamente o ZIP da release.
