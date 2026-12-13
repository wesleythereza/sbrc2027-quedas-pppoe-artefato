# Registro da revisão v3.11 → v3.12 — SBRC 2027

Revisão autorizada pelo autor em 12/12/2026. Mantidos autores, afiliação, 41 referências, estilo SBC e limite de 14 páginas. Não houve submissão ao evento nem nova coleta.

| Encaminhamento autorizado | Implementação e localização |
|---|---|
| 1. Consistência e acesso | Janela ANEEL [-5,+10) em método, resultados, Tabela 4 e Figura 2; vírgulas protegidas em matemática; 31,25% apresentado como 31,3%; abstract com idioma inglês; p pareado escrito uma vez; link URI para v3.12. |
| 2. Conclusões proporcionais | Resumos quantificam medianas 1,76/1,80 min; QP3 explica persistência autorregressiva; resultados e conclusão distinguem ganhos pontuais e inferência ajustada. |
| 3. Inferência da ablação | Oito diferenças de lift (4 métodos x 2 alvos), IC bootstrap básico pareado por assinante, B=50.000, semente 312, Bonferroni com cobertura familiar nominal 95%; todos publicados na Tabela 7 e CSVs. |
| 4. Detector | Todas as 140.440 quedas, 10.000 réplicas por cenário, sementes 312/313; blocos e eventos fundidos separados, erro Monte Carlo, limites e emendas circulares documentados; Poisson retirado da narrativa principal. |
| 5. Redação | Reduzidas repetições em QP3/Discussão; preservados limites materiais, inclusive causalidade, mistura, dependência entre clientes e rankings fixos. |
| 6. Distribuição | Fontes e resultados integrados, segunda execução completa com JSON idêntico, checks e manifesto. Commit/tag/release devem ser verificados pelo recibo de publicação; não se presume publicação apenas pela criação local deste pacote. |

## Resultado científico que mudou

Na recorrência, os ganhos pontuais permanecem 0,29 (Dias), 0,35 (Contagem), 0,46 (Regressão) e 1,18 (IForest). Apenas IForest tem IC ajustado inteiramente acima de zero. Em novos instáveis, todos os ICs ajustados incluem zero. Isso não demonstra ausência de benefício nem equivalência; limita a força da afirmação de melhora. Os ICs v3.12 são básicos, e os v3.11 eram percentis: método, número de réplicas e ajuste mudaram, conforme protocolo definido antes desta execução.

## Validação

43 verificações novas aprovadas, além do teste mínimo e das 45 anteriores. Segunda execução integral na mesma plataforma e ambiente, em pasta separada: JSON de resultados idêntico. Não é reprodução por outro pesquisador ou validação externa. Conferência do PDF: 14 páginas e link URI v3.12 presente. Conferência visual realizada antes da entrega; sem alteração de fonte ou margens do SBC.

## Fora desta execução

Matriz 2x2 de alvos/atributos continua complementar; nova rede, períodos, chamados e topologia são trabalhos futuros. Não foram inventados dados, DOI, calibração física ou probabilidades de aceite.

## Fontes técnicas consultadas

- SciPy, `scipy.stats.bootstrap`: método básico e reamostragem pareada — https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html
- R, `p.adjust`: distinção entre família de testes e ajuste — https://stat.ethz.ch/R-manual/R-devel/library/stats/html/p.adjust.html
- Yuan e Shou (2024), DOI 10.1371/journal.pbio.3002758: cautela geral com pressupostos de deslocamentos temporais; não valida automaticamente estes nulos do detector.


Nota histórica da v3.13: a correção v3.12 da Figura 2 atingiu a legenda externa, mas deixou a interna fechada. A v3.13 corrige o gerador e o PDF; não interpretar o item 1 acima como comprovação da correção interna já na v3.12. A disponibilidade remota da v3.12 ficou pendente; não foi criada tag v3.12 por este registro.
