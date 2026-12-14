# Artefato SBRC 2027 - versão 3.15

**O que o relatório PPPoE revela sobre quedas em um provedor regional: energia, relâmpagos e triagem de assinantes instáveis.**

Artigo e fontes: [PDF](manuscrito/main.pdf), [LaTeX](manuscrito/main.tex). Distribuição congelada: [release v3.15](https://github.com/wesleythereza/sbrc2027-quedas-pppoe-artefato/releases/tag/v3.15). Versões anteriores são históricas e não foram movidas.

## 1. Conteúdo e requisitos

Dados sanitizados de 283.397 sessões e 1.922 assinantes, janeiro-junho/2022; código, resultados, fontes e manifesto SHA-256. A análise usa somente dados locais, CPU e nenhuma GPU. A instalação inicial das dependências requer Internet; versões exatas estão em [requirements-lock.txt](requirements-lock.txt).

Ambiente de execução própria: Windows/Python 3.12.10. Tempos medidos, limitações da medição de memória, comandos e limites das verificações estão em [docs/VALIDACAO_V315.json](docs/VALIDACAO_V315.json). Também testado em Linux/Python 3.13.18 com o mesmo requirements-lock.txt: pipeline integral em 859 s (uma thread BLAS), comparador aprovado e todos os CSV, TEX, CSV.GZ e fig_*_dados.json regenerados byte-idênticos aos distribuídos; results.json difere só nos campos de ambiente e os PDFs de figura só em bytes. Os tempos caracterizam as máquinas usadas, não outra CPU.

## 2. Instalação e teste mínimo

Extraia o ZIP da release ou obtenha a tag v3.15. A política [.gitattributes](.gitattributes) fixa LF para os CSVs textuais e os fontes atuais; arquivos binários e evidências históricas preservam seus bytes. O manifesto deve passar nas duas formas de distribuição.

```sh
python -m venv .venv
# Ative o ambiente conforme seu sistema operacional.
python -m pip install -r requirements-lock.txt
python codigo/verificar_manifesto.py
python codigo/teste_minimo.py
```

O teste mínimo confere corpus, assinantes, 52% de quedas coletivas e 318 eventos. Seu tempo medido está no registro de validação. O manifesto verifica os bytes exatos de todos os arquivos finais, incluindo PDFs. Execute-o antes de regenerar saídas. O checksum externo identifica o ZIP específico da release.

## 3. Reprodução integral em pasta separada

No ambiente do shell, defina OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1 e MKL_NUM_THREADS=1 para limitar as bibliotecas numéricas a uma thread. Na raiz do artefato:

```sh
python -I codigo/pipeline.py --output resultados-regenerados
python codigo/comparar_resultados.py --candidate resultados-regenerados --report comparacao-local.json
python codigo/verificar_revisao.py --output resultados-regenerados --reports verificacoes-locais
python codigo/verificar_v312.py --output resultados-regenerados --reports verificacoes-locais
python codigo/verificar_v313.py --output resultados-regenerados --reports verificacoes-locais
python codigo/verificar_v314.py --output resultados-regenerados --reports verificacoes-locais
python codigo/verificar_v315.py --output resultados-regenerados --reports verificacoes-locais
```

A execução inclui 50.000 reamostragens pareadas da ablação, 20.000 simulações dos nulos do detector e 27 células da sensibilidade por amplitude. Reserve dezenas de minutos conforme a CPU. A opção --output evita sobrescrever a distribuição; sem ela, a pipeline grava em resultados/. Os módulos são resolvidos por caminho derivado de __file__, inclusive sob python -I.

## 4. Integridade e comparação científica

CSV/CSV.GZ gerados usam LF, gzip usa mtime=0 e figuras usam DejaVu Serif fornecida com Matplotlib, sem datas PDF variáveis. Os cinco fig_*_dados.json registram linhas, barras, caixas, rótulos e eixos. O comparador exige as mesmas 30 saídas, colunas, linhas e rótulos; tolerâncias rtol=1e-10 e atol=1e-12. Os campos ambiente_v311 e ambiente_v312 são comparados como metadados ambientais separados, conservados no relatório; nenhum campo científico é excluído.

SHA-256 da distribuição e reprodução científica são contratos distintos. O comparador científico não exige os mesmos bytes dos PDFs regenerados, mas exige os dados das cinco figuras. Inspeção visual permanece necessária. O manifesto é estrito: não normaliza hashes nem exclui PDFs. A cópia avulsa de um PDF pode ser reprocessada pela plataforma que o entrega; o PDF contido no ZIP é certificado pelo manifesto desse ZIP.

## 5. Experimentos por tabela e figura

| Artigo | Resultados em resultados/ |
|---|---|
| Tabelas 1-2; corpus e separação | results.json; qp1_mes.csv; tab_qp1.tex |
| Figura 1; amplitude e horário | fig_eventos*, fig_horario*; eventos_volume_v313.csv; qp1_amplitude_volume_v313.csv |
| Nulos do sincronismo, §5.1 | detector_nulos_resumo_v312.csv; detector_nulos_replicas_v312.csv.gz |
| Tabela 3; coincidência e excesso | results.json: raios.cobertura_por_gatilho, cobertura_nulo_excesso, cobertura_excesso_dias_tempestade |
| Sensibilidade por amplitude, §5.2 | qp2_amplitude_sensibilidade_v314.csv; results.json: qp2_sensibilidade_amplitude_v314 |
| Tabela 4; oito testes primários | results.json: qp2_familia_primaria_8, energia, raios; energia.csv |
| Figura 2; energia e pareamento | fig_energia*; contraste_A_pareado.csv; results.json: contraste_A_pareado_v311 |
| Tabela 5; controles externos | results.json: energia, raios, qp2_familia_primaria_8_episodio |
| Reconexão e sobreviventes, §5.2 | results.json: c2_sessoes_ativas_e_dispersao, religamento_por_tamanho, religamento_equivalencia_e_regressao, tost_exposicao_intensa_v311 |
| Tabela 6; sete métodos | results.json: qp3_4pares_unificado; tab_qp3.tex; fig_lift* |
| Tabela 7; ablação e oito ICs | ablacao_coletivas_por_mes.csv; ablacao_coletivas_alertas.csv; ablacao_inferencia_familiar_v312.csv; ablacao_bootstrap_lift_v312.csv.gz |
| Tetos e resultados mensais | qp3_tetos_por_mes.csv; qp3_lift_teto_por_mes_v312.csv |
| Figura do procedimento, documentação | fig_metodo* |

## 6. Validação e limites de uso

[REGISTRO_V315](docs/REGISTRO_V315.md) descreve alterações e a normalização LF, sem mudança do conteúdo científico. [VALIDACAO_V315](docs/VALIDACAO_V315.json) registra reprodução, tempos e comparações. Os verificadores estão em codigo/ e seus relatórios em docs/verificacoes/. [COMPILACAO](COMPILACAO.md) documenta a geração do PDF com modelo SBC original e até 14 páginas. O histórico está em docs/historico/ e nos registros de versões anteriores; suas afirmações e hashes referem-se àquelas versões.

O estudo é observacional e retrospectivo, de um provedor e um semestre. Excesso temporal não atribui causas, e seu complemento não é fração de causas internas. O máximo simulado 29 não classifica eventos reais nem calibra falsos alarmes. A sensibilidade por amplitude é pós-análise, com ICs nominais; não demonstra diferenças entre estratos nem robustez universal de QP2/QP3. H1/H2 permanecem hipóteses. A inferência da ablação condiciona nos rankings e usa oito ICs básicos/Bonferroni; os ICs marginais históricos não substituem esse ajuste. Diferenças são calculadas antes do arredondamento. Ausência de ganho detectado não demonstra equivalência de classificadores.

Novos provedores, períodos, topologia, chamados e eficácia de manutenção são trabalhos futuros. Não há DOI nem selo CTA reivindicado.

## 7. Dados, licenças e segurança

Código MIT; dados CC BY 4.0, conforme autorização descrita no artigo. Os relatórios originais com dados pessoais não são distribuídos. Nomes, logins, IPs, MACs e volumes foram removidos; IDs aleatórios não têm tabela de correspondência. Horários foram truncados ao minuto após o cálculo de reconexão. Identificadores de conjuntos/estações foram removidos, UCs discretizadas e distâncias GLM agrupadas em 25/50 km.

A sanitização reduz, mas não elimina, risco de reidentificação temporal. Não tentar identificar assinantes, provedor ou municípios A/B. A pipeline lê os arquivos locais e escreve somente na pasta de saída escolhida; não instala serviços, não requer administrador, não usa credenciais e não transmite dados durante as análises. Instale dependências em ambiente virtual e preserve os originais antes de regenerar resultados. Autoria acadêmica explícita e declaração de IA estão no artigo. Não houve manifestação formal de CEP sobre o enquadramento do estudo; autorização do provedor e sanitização não são apresentadas como dispensa institucional nem como certificação jurídica.
