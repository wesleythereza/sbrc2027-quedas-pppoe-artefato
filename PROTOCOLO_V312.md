# Protocolo da revisão v3.12 — 12/12/2026

Definido antes da execução das novas análises desta versão. Revisão exploratória posterior à inspeção da v3.11; não constitui pré-registro nem converte achados anteriores em confirmatórios.

## Ablação: família e estimando

Manter os quatro pares fevereiro–junho, K=120, coortes elegíveis, alvos individuais, exclusão do top 5% atual e rankings ajustados da ablação v3.11. A comparação é pareada: individual menos todas. A família contém exatamente oito diferenças de lift médio mensal: quatro métodos (persistência, contagem, regressão logística e IForest de cinco atributos) por dois alvos (recorrência e novos instáveis). Precisão, cobertura e composição C2 são descritivas.

Reamostrar assinantes com reposição, preservando conjuntamente seus registros nos quatro pares e usando os mesmos pesos para todos os métodos, modos e alvos. B=50.000, semente 312. Condicionar nos rankings ajustados, sem reestimar modelos ou K em cada réplica. Recalcular os denominadores e prevalências com os pesos. Para cada contraste, usar IC bootstrap básico (reverse percentile): [2*estimativa - q(1-alpha/2), 2*estimativa - q(alpha/2)]. Apresentar IC95% marginal e intervalos Bonferroni de nível individual 1-0,05/8=99,375%, cuja cobertura familiar é nominalmente 95%, condicionada à calibração do bootstrap. Relatar os oito contrastes, inclusive intervalos que incluam zero. Não tratar esses intervalos como garantia finita ou como inferência sobre outros provedores/meses.

Pressupostos: assinantes são unidades de reamostragem intercambiáveis, preservando dependência intrassinante; dependência residual entre assinantes, seleção retrospectiva da coorte e treinamento fixo limitam a cobertura. O ajuste controla a família somente na medida em que os ICs individuais estejam calibrados. Não misturar essa família exploratória com os oito testes primários da QP2.

## Nulos de sincronismo do detector

Usar todas as 140.440 quedas de instabilidade, incluindo coletivas, e o semestre completo de 181 dias. Identificar assinantes distintos em grade fixa de dois minutos (limiar >=10); relatar blocos e eventos resultantes da fusão de blocos consecutivos. Não usar somente as quedas classificadas como individuais para construir o nulo empírico.

Dois cenários, B=10.000 cada, semente 312 para minutos e 313 para dias. Cada réplica aplica um deslocamento circular independente por assinante a toda sua série: (1) número inteiro de minutos uniforme no semestre; (2) número inteiro de dias uniforme em 0,...,180. O cenário de minutos preserva o padrão circular intrassinante e seu total, mas rompe hora/calendário; o de dias preserva a hora do dia e o total, mas rompe alinhamento de dia da semana/mês. Nenhum preserva toda a estrutura não estacionária. Documentar emendas circulares e não selecionar o cenário por produzir menos detecções.

Exportar todas as réplicas, média, desvio padrão, erro Monte Carlo da média, intervalo normal aproximado para a média da simulação e quantis. Comparar blocos com blocos e eventos fundidos com eventos fundidos. As simulações medem sensibilidades a sincronismo sob nulos especificados; não são taxas reais de falso alarme, nem prova de segurança do detector. A conta Poisson histórica permanece apenas no artefato, identificada como referência idealizada e selecionada a partir de quedas individuais.

## Preservação editorial

Manter autores, afiliação, estilo SBC, margens e tamanhos. Preservar as 41 referências existentes. Aplicar inglês ao abstract, vírgulas protegidas em matemática, arredondamento decimal explícito, janela ANEEL [-5,+10), links URI reais. Enxugar repetições sem retirar limites materiais. Nova coleta e matriz 2x2 de alvos/atributos não integram esta execução.
