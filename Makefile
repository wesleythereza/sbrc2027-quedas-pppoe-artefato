.PHONY: all teste setup comparar
all:
	python3 -I codigo/pipeline.py --output resultados-regenerados
comparar:
	python3 codigo/comparar_resultados.py --candidate resultados-regenerados --report comparacao-local.json
teste:
	python3 codigo/verificar_manifesto.py
	python3 codigo/teste_minimo.py
	python3 codigo/verificar_revisao.py
	python3 codigo/verificar_v312.py
	python3 codigo/verificar_v313.py
	python3 codigo/verificar_v314.py
	python3 codigo/verificar_v315.py
setup:
	python3 -m pip install -r requirements-lock.txt
