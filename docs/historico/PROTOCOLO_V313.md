# Revisão v3.13 — 13/12/2026

Revisão posterior à leitura dos dados e do parecer v3.12; não constitui pré-registro. Mantidos limiar >=10 assinantes/2 min, fusão de blocos consecutivos, alvos individuais, coortes, rankings, família de oito contrastes, sementes e todas as análises inferenciais v3.12. Não há nova coleta.

## Sensibilidade descritiva de amplitude

Reconstruir os 318 eventos e conferir início e pico contra eventos.csv. Associar todos os registros de quedas nos blocos coletivos a seus eventos fundidos. Para pico <30, <50 e <100, exportar número de eventos, soma dos picos, volume real de quedas e denominadores. O primeiro corte é motivado pelo máximo observado nas simulações já inspecionadas; os demais contextualizam a sensibilidade. São análises pós-análise descritivas; não estimam taxa de falso alarme nem redefinem o detector. Não recalcular/selecionar os demais estimandos para sustentar alegação não planejada de robustez global. Usar 3,06% do volume coletivo e 50,45% de todas as quedas como concentração descritiva do corte 30, não como causalidade ou validação dos eventos.

## Figura e reprodução

Corrigir somente o texto da legenda interna para [-5,+10), preservando as curvas e coordenadas. O gerador mantém o cálculo em intervalos semiabertos. Conferir dados de cada curva contra a geração anterior.

A verificação atual deve repetir a decomposição em pasta separada, comparar todos os insumos e resultados inferenciais preservados com a v3.12 já reproduzida integralmente, executar os verificadores e compilar/inspecionar o PDF. Diferenciar essa reprodução dirigida da revisão de uma nova execução integral da pipeline de 20.000 nulos/50.000 reamostragens. Após publicação, baixar o ZIP e conferir manifesto, árvore da tag e os verificadores no pacote baixado.
