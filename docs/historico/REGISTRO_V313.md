# Registro da revisão v3.12 → v3.13 — SBRC 2027

13/12/2026. Executados os seis encaminhamentos autorizados pelo autor. Nenhuma nova coleta, mudança de detector, alvo ou família inferencial. Mantidos três autores, afiliação, 41 referências e template SBC original.

| Encaminhamento | Alteração e evidência |
|---|---|
| 1. Conformidade | Resumos reescritos e contados no PDF compilado; PPPoE sem quebra; Figura 2 corrigida nos dois painéis, no gerador e nas duas cópias. Conferir VALIDACAO_PDF.json. |
| 2. Detector | QP1 distingue 394 blocos/318 eventos de 529,6/529,1 sob nulo por dias; introduz sensibilidade exploratória com 188/130 eventos, 2.237 quedas pequenas (3,06% do coletivo) e 70.852 nos maiores (50,45% do total). Os cortes não redefinem o detector. Dois CSVs e chave qp1_sensibilidade_amplitude_v313 em results.json. |
| 3. Triagem/ablação | §5.3 explicita estrutura autorregressiva e alinhamento de atributos em t com alvo individual em t+1; apenas IForest com cinco atributos na recorrência conserva IC ajustado positivo. Explicação de mecanismo permanece hipótese; preservados rankings e inferência condicional. |
| 4. Texto | Cortadas repetições do falso alarme, frases de réplica e lift/teto redundante. Limites gerais concentrados em Ameaças; preservadas condições necessárias junto aos resultados de reconexão/ablação. |
| 5. Distribuição | VERSION=3.13; fontes, resultados e documentação integrados, manifesto e ZIP gerados. URL legível e link para a release v3.13. A efetiva publicação deve ser comprovada pelo recibo externo; este registro não a presume. |
| 6. Validação | Teste mínimo, 45 checks v3.11, 43 checks v3.12 e 22 checks v3.13. Nova decomposição repetida em pasta independente; resultados inferenciais anteriores e seis insumos comparados. PDF compilado e inspecionado. A validação do download público fica documentada no recibo externo após publicação. |

## O que não se afirma

Os 130 eventos menores não foram declarados falsos alarmes; máximo 29 simulado não virou limiar. Concentração de volume não prova robustez de todos os estimandos. Não há empate obrigatório, mecanismo físico demonstrado, validação por chamados, selo de artefato, DOI ou probabilidade numérica de aceite. Nova coleta e validação operacional são trabalhos futuros.

## Reprodução e integridade

REPRODUCAO_V313.json documenta reprodução dirigida da revisão, não nova execução integral nem reprodução por outro pesquisador. REPRODUCAO_V312.json preserva as duas execuções integrais anteriores. Os 20.000 nulos e 50.000 reamostragens publicados permanecem idênticos. O manifesto certifica os bytes do PDF dentro do pacote; cópias avulsas podem ser reprocessadas pela plataforma de entrega.
