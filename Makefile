.PHONY: all teste setup
all:
	python3 codigo/pipeline.py
teste:
	python3 codigo/teste_minimo.py
	python3 codigo/verificar_revisao.py
	python3 codigo/verificar_v312.py
	python3 codigo/verificar_v313.py
setup:
	python3 -m pip install -r requirements-lock.txt
