# Registro da revisão v3.14 para v3.15

14/12/2026. Mantidos os três autores, 41 referências, template SBC original e 14 páginas. Os seis itens abaixo e as correções finais (item 7) estão concluídos.

1. Tabela 4: oito contrastes primários com observado/N, nulo Monte Carlo diário, p_MC e p_Holm; unidades ANEEL/GLM separadas. Variante por episódios permanece adicional.
2. Amplitude: excesso por evento nos 188 maiores e 130 menores, com IC nominal, além do volume. Todas as 27 células preservadas; sem prova de diferença entre estratos ou calibração de falsos alarmes. Principal mantém 318 eventos.
3. F1-F3: medianas 1,76/1,80 e N=32/23; contagem esperada versus observada; sugere exposição diferenciada. Editados reconexão, discussão, ameaças e conclusão, sem ampliar inferência.
4. Dois insumos históricos diferiam do Git apenas por CRLF/LF: energia e GLM. Normalizados em LF; seis dataframes exatos e código científico byte a byte preservado. .gitattributes fixa a política. Novo manifesto local; tags e hashes anteriores não reescritos.
5. README autônomo com instalação, teste mínimo, reprodução, recursos medidos e segurança. Execução em Linux registrada no item 7. Sem DOI ou selo CTA reivindicado.
6. Execução integral com python -I, 30 saídas comparadas e 190 asserções científicas. PDF com 30 verificações documentais e inspeção visual das 14 páginas. Manifesto/ZIP estritos locais. Evidências em VALIDACAO_V315.json.

## Ética: correção adicional confirmada pelo autor

O autor confirmou não haver manifestação formal de CEP. Removida a declaração anterior de dispensa e de amparo jurídico certificado. O artigo registra a autorização do provedor, as medidas técnicas e a ausência de manifestação formal; a redução de precisão geográfica não é garantia de anonimato. O enquadramento institucional permanece a documentar, sem certificação jurídica por esta revisão.

## Resultados e proveniência

A pipeline e seus seis módulos científicos permanecem idênticos à v3.14. Os arquivos em resultados/ preservam a distribuição científica anterior, comparada com as 30 saídas regeneradas da execução própria atual. Metadados de ambiente são separados; não se exigem bytes de PDF regenerado para identidade científica. O manifesto certifica bytes de todos os arquivos distribuídos, incluindo PDFs.

Os sufixos v311-v314 nos nomes de resultados, protocolos e registros identificam componentes históricos preservados. Não renomeá-los sem atualizar seus consumidores. O protocolo pós-análise de amplitude e as oito diferenças da ablação permanecem exploratórios. Ganho IForest é 1,18 antes do arredondamento. Nulo não identifica causa física; IC não detectando ganho não prova equivalência. O limite simulado 29 não é rótulo real. Não foram executados novos provedores, períodos, chamados ou manutenção.

## 7. Correções finais antes da submissão

- Disponibilidade de Artefatos: removido "Publicação pendente"; o artigo aponta para a release v3.15.
- Sensibilidades fora da família primária (cortes ANEEL 200/1.000 UCs, partição 70/30–95/5, GLM a 50 km) resumidas em uma frase da Seção 5.2; valores em results.json.
- Tabela 4: p no piso Monte Carlo como "≤ 0,0001" e "≤ 0,0008"; demais com três casas. Tabela 7: sinal de menos tipográfico e duas casas.
- Para manter 14 páginas, saíram uma frase que repetia a Tabela 4 e duas remissões ao artefato em 5.2.
- verificar_v315.py passou a derivar as linhas das Tabelas 4 e 7 dos resultados (39 checagens) e a recusar caminhos absolutos locais nos registros.
- VALIDACAO_V315.json sem caminhos absolutos locais; reprodução Linux/Python 3.13.18 registrada (859 s, 201 checagens, saídas textuais byte-idênticas).
- PDF recompilado com XeLaTeX (ver COMPILACAO.md); 14 páginas.

## Distribuição

Tag e release v3.15 no GitHub; main e a branch revisao-v3.15 apontam para o mesmo commit da tag. O hash do ZIP da release fica na página da release, fora do manifesto, para evitar ciclo de hash.
