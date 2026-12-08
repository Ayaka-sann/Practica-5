CC      = gcc
CFLAGS  = -O2 -std=c11 -Wall -Wextra -pthread -Iinclude
BIN     = bin
PROGS   = $(BIN)/knapsack $(BIN)/coin_change $(BIN)/lcs

all: $(PROGS)

$(BIN)/%: src/%.c include/common.h
	@mkdir -p $(BIN)
	$(CC) $(CFLAGS) -o $@ $<

# Pruebas: casos conocidos + comparación cruzada de las tres versiones en instancias aleatorias
test: all
	./$(BIN)/knapsack test
	./$(BIN)/coin_change test
	./$(BIN)/lcs test

# Experimentos completos (tarda unos minutos) y reporte PDF
bench: all
	python3 scripts/run_experiments.py

report:
	python3 scripts/build_report.py

clean:
	rm -rf $(BIN)

.PHONY: all test bench report clean
