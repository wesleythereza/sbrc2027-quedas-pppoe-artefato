# Reproduz todos os números, tabelas e figuras do artigo a partir dos dados pseudonimizados.
.PHONY: all teste setup clean
all: resultados/results.json
resultados/results.json: codigo/pipeline.py $(wildcard dados/*)
	python3 codigo/pipeline.py
teste:
	python3 codigo/teste_minimo.py
setup:
	python3 -m pip install -r requirements.txt
clean:
	rm -rf resultados
