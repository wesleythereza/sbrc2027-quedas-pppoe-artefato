# Sensibilidade exploratoria da QP2 por amplitude - v3.14

13/12/2026. Definido para a execucao final desta revisao, depois de observar dados, parecer e conferencia focal. Nao e pre-registro. O corte 30 foi motivado pelo maximo do nulo por dias inteiros; nao foi escolhido por maximizar associacao externa. Nao redefine o detector (>=10 assinantes em 2 min).

## Recortes e estimandos

Manter a analise principal dos 318 eventos. Publicar todos, >=30 e <30; em C1, C2 e ambos, publicar os dois estratos. Nove recortes, cada qual com ANEEL, so GLM (prioridade ANEEL) e uniao: 27 celulas. Preservar recortes pequenos e resultados negativos.

Por celula: eventos, volume de registros de quedas coletivas, dias, mediana de pico, coincidencia observada, media nula, excesso por evento e ponderado por volume, intervalos Monte Carlo e bootstrap. ANEEL nao programada >=500 UCs, B+1h, GLM <=25km. Manter operadores historicos: ANEEL no intervalo [-10,+5] relativo ao inicio do evento; GLM [-30,+5). Deslocamentos +/-1 a +/-15 dias; aceitar para cada dia somente deslocamentos que mantenham todos os seus eventos no semestre [01/01,01/07).

## Simulacao e incerteza

Usar exatamente a implementacao de blocos diarios da v3.13, extraida para nulos_qp2.py e compartilhada pela pipeline e nova analise. A analise principal conserva a mesma sequencia RNG global. Na sensibilidade, reinicializar RNG numpy.default_rng(42) em cada celula, executar 10.000 replicas MC, depois 10.000 reamostragens diarias com o mesmo RNG. Categorias no mesmo recorte recebem os mesmos sorteios. Estimar IC percentil nominal de 95% do bootstrap diario de observado menos media exata do nulo por dia, dividido pelo total reamostrado de eventos/volume. Nao confundir com intervalo da distribuicao Monte Carlo.

Nao realizar novos testes de significancia nem apresentar os recortes como nova familia confirmatoria. Os ICs sao nominais e nao controlam selecao posterior ou multiplicidade. Nao inferir diferenca entre estratos comparando sobreposicao dos ICs. Nao afirmar equivalencia entre recortes, validacao fisica, taxa real de falso alarme ou robustez de toda QP2/QP3. A sintese no manuscrito descreve a permanencia do excesso estimado no estrato maior; valores completos, inclusive negativos, ficam no CSV/JSON.

## Integridade e comparacao

Manter insumos sanitizados e resultados principais. Extrair modulo comum sem alterar operacoes ou ordem da simulacao; comparar seu retorno ao codigo anterior em dados fixos antes da execucao integral. Executar pipeline em pasta separada com --output, comparar resultados numericos e dados das figuras com tolerancias documentadas e campos ambientais explicitamente separados. MANIFEST.sha256 permanece estrito e independente da comparacao cientifica.
