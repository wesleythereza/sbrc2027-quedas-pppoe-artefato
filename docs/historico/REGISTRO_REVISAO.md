# Registro da revisão v3.10 para v3.11 - SBRC 2027

Data: 12/12/2026. Revisão autorizada pelo autor, mantendo autoria explícita. Não há promessa de aceite.

## Correções e verificações

| Ponto | Ação concluída |
|---|---|
| Densidade e contribuição | Resumo/abstract e conclusão reescritos; introdução organiza separação coletiva, associação externa e triagem individual. |
| Residual causal | Removido limite superior de causas internas. Complemento de excesso é residual estatístico; faixa principal 63,6%-67,9%, sensibilidade 70,5%, sem confusão com IC. |
| Pareamento A-C1/C2 | Recalculado a partir dos registros, não de números fixados: 17 interrupções em 16 dias; McNemar exato e inversão de sinal por dia p=0,0001220703125. Substitui Fisher. Contraste exploratório fora dos oito testes primários. |
| NAS/Lost-Carrier | Eliminadas afirmações de prova de continuidade e de identidade do equipamento. Hipóteses H1/H2 preservadas como possibilidades não identificadas. |
| Equivalência | Margem de 15 s descrita como tolerância analítica, não calibrada em hardware. Separados rótulos observados e mecanismos físicos. |
| Sensibilidade GLM | Regra >=3 flashes nos dez minutos anteriores, <=25 km: 24 expostos e 11 controles. HL -3,25 s, IC95% -12 a +4 s; TOST p=0,0061/0,0392/0,1240 para 15/12/9 s. Resultado dependente da margem explicitado. Não é pré-registro público. |
| Poisson | Conservada conta como referência idealizada sob independência; retirada interpretação como falso alarme empírico. Calibração empírica independente permanece limitação, não executada nesta revisão. |
| Persistência e regressão | Removidos empate literal e equivalência de classificadores. Ganho da regressão não detectado nas condições avaliadas. Precisão 0,74 e cobertura 59,5% explicitadas como distintas. |
| Ablação coletiva/individual | Executada com alvos individuais, coortes, K e treino fixos. Quatro métodos, dois alvos, quatro pares; 64 linhas de resultados e alertas auditáveis. |
| Tetos | Calculados por mês e alvo: recorrência 10,64-12,35 de lift máximo. Novos instáveis usam elegíveis após excluir top 5% atual. |
| Apresentação | Tabela 3 separa contagens, proporções, nulo e diferenças em p.p.; QP2 dividida por mensagem. Incluída Tabela 7 com a ablação. |
| Trabalhos relacionados | Comparação explícita de fonte, unidade, tarefa e validação; removida generalização de que todos exigem telemetria física ou chamados. Todos os 41 itens citados originalmente preservados. |
| Limitações | Preservados um provedor/semestre, seleção pós-tratamento, ausência de topologia e chamados; adicionados limites do bootstrap condicionado e análises exploratórias. |
| Artefato | Módulo de revisão integrado ao comando principal; ambiente fixado, protocolo, CSVs, checks, fontes e manifesto; release v3.11 para correspondência ao PDF. |
| Formatação e autoria | Estilo SBC, tamanhos e margens preservados; autores e afiliação mantidos. Seção não numerada Disponibilidade de Artefatos após conclusão. Declaração de IA inclui ChatGPT/OpenAI. |

## Resultado da reprodução

Todos os campos do `results.json` original foram reproduzidos sem diferenças antes da modificação. O pipeline revisado integrado foi executado novamente. O teste mínimo e 45 checks de consistência da revisão passaram. As análises novas são exploratórias e os ICs da ablação são marginais, sem ajuste de multiplicidade, condicionados aos rankings ajustados. Não houve coleta nova nem validação por chamados.

Na recorrência, o lift todas/individual foi: persistência 8,06/8,35; contagem 6,74/7,09; regressão 7,89/8,35; IForest-5 4,43/5,62. Em novos instáveis, o IC de ganho inclui zero para regressão e IForest. Não se afirma benefício uniforme.

## Conferência editorial

Chamada oficial consultada no navegador: https://sbrc.sbc.org.br/2027/index.php/trilha-principal/ . Limite de 14 páginas incluindo referências, PDF e modelo SBC. Registro até 11/01/2027; artigo até 18/01/2027, conforme página consultada em 12/12/2026. O autor confirmou inexistência de exigência de anonimato. A revisão não realizou submissão no JEMS.

A conferência visual verificou as 14 páginas; preservadas figuras vetoriais e fontes incorporadas. Não houve alteração de fonte, margens ou espaçamentos do estilo SBC para caber no limite. Reorganização e condensação textual preservam método, efeitos, incerteza e controles relevantes.

Referências primárias adicionais conferidas para a interpretação: RFC 2866 §5.10; documentação de McNemar do statsmodels; página de CableMon na Duke; artigo Trinocular dos autores. A revisão não fez auditoria independente do conteúdo integral de todas as 41 referências ou da classificação ética institucional já declarada pelos autores.
