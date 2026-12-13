# Artefato SBRC 2027 - versao 3.14

**O que o relatorio PPPoE revela sobre quedas em um provedor regional: energia, relampagos e triagem de assinantes instaveis.**

PDF e fontes: [manuscrito/main.pdf](manuscrito/main.pdf), [main.tex](manuscrito/main.tex). Versao: [v3.14](https://github.com/wesleythereza/sbrc2027-quedas-pppoe-artefato/releases/tag/v3.14). As versoes publicadas anteriores permanecem historicas.

## Instalar e conferir o pacote

Python 3.12.10 no Windows foi usado na execucao desta revisao; versoes exatas em [requirements-lock.txt](requirements-lock.txt). Instalar dependencias requer rede; a analise usa somente os dados locais, CPU e nenhuma GPU.

```sh
python -m venv .venv
# Ativar conforme o sistema operacional.
python -m pip install -r requirements-lock.txt
python codigo/verificar_manifesto.py
python codigo/teste_minimo.py
```

O teste minimo reconstitui corpus, assinantes, 52% de quedas coletivas e 318 eventos. O manifesto verifica os bytes exatos de TODOS os arquivos finais do pacote, incluindo PDFs; execute-o antes de regenerar arquivos. O checksum externo identifica especificamente o ZIP da release.

## Reproduzir sem sobrescrever a distribuicao

```sh
python -I codigo/pipeline.py --output resultados-regenerados
python codigo/comparar_resultados.py --candidate resultados-regenerados --report comparacao-local.json
python codigo/verificar_revisao.py --output resultados-regenerados --reports verificacoes-locais
python codigo/verificar_v312.py --output resultados-regenerados --reports verificacoes-locais
python codigo/verificar_v313.py --output resultados-regenerados --reports verificacoes-locais
python codigo/verificar_v314.py --output resultados-regenerados --reports verificacoes-locais
```

A execucao integral inclui 50.000 reamostragens pareadas da ablacao, 20.000 simulacoes dos nulos do detector e a nova sensibilidade. Reserve dezenas de minutos conforme a CPU. Definir OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1 e MKL_NUM_THREADS=1 antes de executar ajuda a controlar desempenho. Nao e necessario estar na pasta codigo nem depender do sys.path do launcher. O comando sem --output conserva o comportamento antigo de gravar em resultados/; prefira sempre a pasta separada.

CSV e CSV.GZ usam LF explicito; gzip usa mtime=0. As figuras usam DejaVu Serif distribuida com Matplotlib e omitem datas PDF variaveis. Os cinco fig_*_dados.json registram curvas, rotulos e limites dos eixos. O comparador exige o mesmo conjunto de saidas, colunas, linhas e rotulos; tolerancias numericas rtol=1e-10 e atol=1e-12. Apenas ambiente_v311 e ambiente_v312 sao separados como metadados ambientais, conservados no relatorio de comparacao. Nao sao ignorados campos cientificos.

Integridade binaria e reproducao cientifica sao verificacoes diferentes: o comparador nao exige os mesmos bytes dos PDFs, mas exige os dados das cinco figuras. Inspecao visual de fontes, legendas e layout continua necessaria. Nao excluir PDFs do manifesto nem normalizar silenciosamente seus hashes. Plataformas de entrega podem reprocessar copias avulsas: o PDF dentro do ZIP e identificado pelo manifesto estrito.

## Resultados e perguntas do artigo

| Resultado | Arquivo/chave em resultados/ |
|---|---|
| Corpus e separacao coletiva/individual | qp1_mes.csv; results.json: sessoes, assinantes, quedas, eventos, pct_massa |
| Amplitude e volume | eventos_volume_v313.csv; qp1_amplitude_volume_v313.csv |
| Nulos do sincronismo | detector_nulos_resumo_v312.csv; detector_nulos_replicas_v312.csv.gz |
| Coincidencia e excesso externo principal | results.json: raios.cobertura_nulo_excesso e raios.cobertura_excesso_dias_tempestade |
| Nova sensibilidade por amplitude | qp2_amplitude_sensibilidade_v314.csv; qp2_sensibilidade_amplitude_v314 em results.json |
| Familia primaria de oito testes QP2 | qp2_familia_primaria_8 e qp2_familia_primaria_8_episodio em results.json |
| Contraste pareado em A | contraste_A_pareado.csv |
| Reconexao, sobreviventes e GLM intenso | c2_sessoes_ativas_e_dispersao, religamento_equivalencia_e_regressao e tost_exposicao_intensa_v311 em results.json |
| Triagem dos sete metodos | qp3_4pares_unificado em results.json; tab_qp3.tex |
| Ablacao, alertas e oito ICs ajustados | ablacao_coletivas_por_mes.csv; ablacao_coletivas_alertas.csv; ablacao_inferencia_familiar_v312.csv |
| 50.000 replicas dos oito contrastes | ablacao_bootstrap_lift_v312.csv.gz |
| Dados das cinco figuras | fig_*_dados.json; PDFs fig_*.pdf |

Os ICs ajustados da ablacao sao bootstrap basico/Bonferroni, condicionados aos rankings. Os ICs percentis marginais historicos v3.11 nao sao a inferencia conjunta da Tabela 7. Ausencia de exclusao de zero nao demonstra equivalencia. As diferencas de lift sao calculadas antes do arredondamento.

## Protocolo, evidencias e limites

- [PROTOCOLO_V314.md](PROTOCOLO_V314.md): nove recortes x tres categorias, 10.000 replicas por celula, sementes e operadores. A estratificacao e exploratoria e posterior a observacao dos resultados. Mantem os 318 eventos e nao muda detector, alvo ou familia principal. ICs nominais nao corrigem selecao ou multiplicidade.
- [docs/REGISTRO_V314.md](docs/REGISTRO_V314.md): mudancas e validacoes desta revisao. Evidencias atuais em docs/evidencias/ e verificadores em docs/verificacoes/.
- [docs/historico/](docs/historico/): protocolos, registros, verificacoes e reproducoes anteriores. Os caminhos e declaracoes desses documentos referem-se as respectivas versoes historicas.
- [COMPILACAO.md](COMPILACAO.md): compilar o artigo com estilo SBC original, autores explicitos e 14 paginas no maximo.

O estudo e observacional: um provedor, janeiro-junho/2022. Excesso temporal nao atribui causas e seu complemento nao e fracao de causas internas. Maximo simulado 29 nao classifica eventos individuais nem valida fisicamente os maiores. A nova sensibilidade nao demonstra robustez de todos os estimandos QP2/QP3. H1/H2 permanecem hipoteses; recorrencia e composicao C2 nao equivalem a defeitos confirmados por chamados. Novos provedores, periodos, topologia e validacao de manutencao sao trabalhos futuros.

Nao foi executada reproducao Linux nesta revisao. O parecer da v3.13 relata execucao em Linux/Python 3.13, com diferencas de serializacao/fontes e concordancia cientifica; esse relato e atribuido ao avaliador, nao apresentado como execucao propria. Nao ha reivindicacao de selo CTA ou DOI.

## Dados, licencas e privacidade

dados/ conserva os seis insumos sanitizados da v3.13. Codigo MIT; dados CC BY 4.0 conforme autorizacao previamente descrita. Os relatorios originais com dados pessoais nao sao distribuidos. Nome, login, IP, MAC e volumes foram removidos; IDs pseudonimos nao tem tabela de correspondencia; horarios foram truncados ao minuto apos calcular reconexao. Nas fontes externas, identificadores de conjuntos/estacoes/distribuidoras foram removidos, UCs discretizadas e distancias GLM agrupadas em 25/50 km. Essa sanitizacao reduz, mas nao elimina, risco de reidentificacao temporal. Nao tentar identificar assinantes, provedor ou municipios A/B. O artigo preserva autoria academica explicita.
