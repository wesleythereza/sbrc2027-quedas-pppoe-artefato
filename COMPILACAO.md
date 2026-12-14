# Compilação do artigo v3.15

O projeto LaTeX está em `manuscrito/`, com documento principal `main.tex`, bibliografia `referencias.bib`, estilo SBC original e cinco figuras vetoriais. Autores e afiliação permanecem explícitos.

Opções usadas nesta revisão: Tectonic 0.17.0+20260731 nas rodadas intermediárias e, no PDF final, XeLaTeX (TeX Live 2023/Debian) com BibTeX e três passagens. Nessa distribuição o hyperref conflita com o babel instalado, então o build final usou o caminho de `links.tex` sem hyperref, o mesmo de Tectonic (specials de link do dvipdfmx). Com Tectonic, na pasta `manuscrito/`:

```sh
tectonic --keep-logs main.tex
```

Em distribuição TeX com `latexmk`:

```sh
latexmk -pdf main.tex
```

Regenerar primeiro as análises com `python -I codigo/pipeline.py --output resultados-regenerados`, na raiz do artefato. As figuras distribuídas em `manuscrito/` correspondem às cópias de `resultados/`; após uma reprodução, copie os cinco PDFs `fig_*.pdf` para `manuscrito/` se desejar recompilar usando as novas cópias. Os números no texto e nas tabelas foram conferidos contra `results.json` e os CSVs; não há conexão de rede durante a análise científica.

O PDF submetível é `manuscrito/main.pdf`. Não alterar margens, tamanho da fonte ou espaçamento para fazê-lo caber. A versão final desta revisão deve ter no máximo 14 páginas, incluindo referências, e um link URI funcional para a release v3.15.

O idioma inglês do abstract é registrado por `babelprovide` usando as regras inglesas disponíveis no formato TeX. `links.tex` prefere hyperref quando instalado; no ambiente Tectonic com cache reduzido usa os specials de link URI de dvipdfmx. A presença e o destino da anotação URI são conferidos no PDF compilado.

Resumo e Abstract devem ocupar no máximo 10 linhas cada na primeira página. Conferir a legenda interna [-5,+10) dos dois painéis da Figura 2, a URL impressa e seu link. O estilo SBC distribuído foi preservado.

A partir da v3.14, executar a comparacao cientifica do README antes de copiar os cinco PDFs regenerados. Os cinco fig_*_dados.json registram os dados das curvas, rotulos e eixos. Figuras usam DejaVu Serif distribuida com Matplotlib e datas PDF omitidas; nao se exige identidade binaria de PDFs compilados em outro ambiente. As diferencas da Tabela 7 usam valores antes do arredondamento.
