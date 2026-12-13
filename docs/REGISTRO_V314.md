# Registro da revisao v3.13 para v3.14 - SBRC 2027

13/12/2026. Executados os seis itens autorizados pelo autor, sem nova coleta, alteracao do detector, dos alvos ou das familias inferenciais principais. Mantidos os tres autores, 41 referencias, estilo SBC original e 14 paginas.

| Item | Alteracao e evidencia |
|---|---|
| 1. Clareza | Reescritas 5.1 e 5.2; conclusoes empiricas antes dos detalhes, estatisticas repetidas remetidas a tabelas/artefato. Limites materiais preservados. |
| 2. Sensibilidade | Protocolo V314 explicitamente pos-analise; nove recortes por amplitude/particao x tres categorias externas, 27 celulas, 10.000 replicas MC e bootstrap diario por celula, RNG 42 reiniciado. Funcao compartilhada com a analise principal, cuja ordem RNG foi preservada. |
| 3. Sintese | Corpo relata excesso de volume 37,1 p.p. [25,9;48,1] nos eventos >=30 e 12,8 [-0,8;28,5] nos menores, com ICs nominais. CSV/JSON completos incluem C2 pequeno e efeitos negativos. Nao afirma equivalencia, causas ou falso alarme real. |
| 4. Forma | Alvo da triagem definido como binario, >=10 dias no mes seguinte. Ajuste de multiplicidade explicito nos resumos. Diferenca correta 1,18 preservada; legenda da Tabela 7 esclarece calculo antes do arredondamento. Abstract 9 linhas, Resumo 10. |
| 5. Reproducao | Saida separada por --output; modulos novos carregados por caminho absoluto antes dos calculos caros; execucao -I realizada. CSVs LF, gzip mtime=0, fonte DejaVu Serif e datas PDF omitidas. Comparador cientifico separado do manifesto SHA-256 estrito. Dados das cinco figuras incluem linhas, barras e caixas; 48 barras do perfil horario. README reorganizado, historico em docs/historico. |
| 6. Fechamento | Execucao integral em pasta separada no Windows, comparacao dos seis insumos, JSON principal e 18 tabelas anteriores, 162 checagens e teste minimo. Cinco figuras novamente geradas em execucao dirigida para registrar barras/caixas, com PDFs identicos aos da integral. PDF final compilado, 14 paginas inspecionadas, manifesto/ZIP conferidos. Publicacao remota e download de retorno ficam no recibo externo, sem presumir sucesso neste registro. |

## Ciencia e interpretacao

O CSV qp2_amplitude_sensibilidade_v314.csv e a chave qp2_sensibilidade_amplitude_v314 documentam a nova sensibilidade. Na celula todos dessa sensibilidade, a reinicializacao de semente produz excesso por evento 23,5 p.p., enquanto a analise principal preserva 23,4 p.p. e seus intervalos originais. Sao sequencias Monte Carlo distintas, documentadas; a nova celula nao substitui silenciosamente a Tabela 3. Categorias no mesmo recorte compartilham sorteios; nao inferir diferencas entre recortes por sobreposicao dos ICs. Maximo simulado 29 nao virou limiar nem rotulo de verdade. Nenhuma nova familia confirmatoria foi criada.

## Evidencias atuais

docs/evidencias/REPRODUCAO_V314.json registra comparacao com a v3.13, preservacao dos seis insumos e controles do comparador: alteracao numerica em CSV e em curva foram rejeitadas; diferenca CRLF/LF foi aceita. COMPARACAO_CIENTIFICA_V314.json confere as 30 saidas publicadas. docs/verificacoes registra 45 + 43 + 22 + 52 = 162 checagens. O manifesto certifica os bytes dos arquivos finais, incluindo os PDFs; nunca foi tornado tolerante nem teve os PDFs excluidos.

Nao se executou Linux nesta revisao: WSL retornou acesso negado e nao havia daemon Docker disponivel. Nenhuma protecao foi alterada. O parecer v3.13 relata Linux/Python 3.13 e concordancia cientifica, com diferencas de fontes/serializacao; isso continua como relato atribuido ao avaliador, nao certificacao propria. Novos provedores, periodos, topologia e validacao de manutencao permanecem trabalhos futuros. Nao ha DOI, selo CTA ou probabilidade de aceite reivindicados.

## Distribuicao

A nova tag/release prevista e v3.14; v3.13 nao deve ser movida. Artigo, fontes, resultados, codigo e manifesto foram integrados antes do empacotamento. O recibo externo de publicacao identifica commit, digests exibidos e o alcance da conferencia remota. O pacote nao inclui caches, auxiliares de compilacao ou uma copia de .git.
