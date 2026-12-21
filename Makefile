.DEFAULT_GOAL := all
.DELETE_ON_ERROR:

CLANG ?= clang
PYTHON ?= python3
NODE ?= node
NATIVE_FLAGS = -std=c11 -O2 -Wall -Wextra -Werror
DOS_CC ?= $(CLANG) --target=i386-none-elf
DOS_FLAGS = -m16 -march=i386 -mno-sse -mno-mmx -std=c11 -Os -ffreestanding -fno-pic -fno-stack-protector -fno-jump-tables -fno-asynchronous-unwind-tables
WIN_FLAGS = --target=i386-none-elf -std=c11 -Os -ffreestanding -fno-pic -fno-stack-protector -fno-jump-tables -fno-asynchronous-unwind-tables
WIN_OBJECTS = build/windows.win.o build/terminal.win.o build/vm.win.o
DOS_OBJECTS = build/dos-start.o build/terminal.dos.o build/dos.dos.o build/vm.dos.o

ifeq ($(OS),Windows_NT)
SHELL := cmd.exe
# Keep GCC and its helper DLLs together even when Make is called by full path.
RKPS_BIN := C:/RKPS/mingw64/bin
ifneq ($(wildcard $(RKPS_BIN)/gcc.exe),)
export PATH := C:\RKPS\mingw64\bin;$(PATH)
endif
ifeq ($(origin CC),default)
CC := gcc
ifneq ($(wildcard $(RKPS_BIN)/gcc.exe),)
CC := $(RKPS_BIN)/gcc.exe
else ifneq ($(wildcard C:/msys64/mingw64/bin/gcc.exe),)
CC := C:/msys64/mingw64/bin/gcc.exe
else ifneq ($(wildcard C:/msys64/ucrt64/bin/gcc.exe),)
CC := C:/msys64/ucrt64/bin/gcc.exe
endif
endif
ADAPTER = src/windows.c
RUN = .\$(GAME)

EXE = .exe
else
ifeq ($(origin CC),default)
CC = gcc
endif
ADAPTER = src/unix.c
RUN = ./$(GAME)
endif
GAME = polar-courier$(EXE)

.PHONY: all native run
all: native
native: $(GAME)

# Recompile on every classroom demonstration, even with an existing executable.
.PHONY: force-compile
force-compile:

$(GAME): force-compile src/terminal.c src/vm.c $(ADAPTER) generated/data.h Makefile
	$(CC) -std=c11 -O2 -Wall -Wextra -Igenerated src/terminal.c src/vm.c $(ADAPTER) -o $@

run: native
	$(RUN)

.PHONY: platforms mac web dos windows test clean
platforms: mac web-offline dos windows
mac: dist/polar-courier
# Emscripten build for a local HTTP server. Always recompile for a live demo.
EMCC ?= $(if $(wildcard .emsdk/upstream/emscripten/emcc),.emsdk/upstream/emscripten/emcc,emcc)
.PHONY: serve web-offline
web: src/vm.c web/game.js web/index.html web/style.css tools/assemble.py game/rules.relay game/levels.json
	mkdir -p build/web
	$(PYTHON) tools/assemble.py build/web-data
	$(EMCC) -std=c11 -O1 src/vm.c --no-entry -sENVIRONMENT=web -sMODULARIZE=1 -sEXPORT_NAME=createPolar \
		-sEXPORTED_FUNCTIONS=_vm_run,_malloc -sEXPORTED_RUNTIME_METHODS=HEAP32 \
		--extern-post-js build/web-data/data.js --extern-post-js web/game.js -o build/web/polar_courier.js
	$(PYTHON) tools/package_web.py --server

serve: web
	@echo http://127.0.0.1:8000/
	$(PYTHON) -m http.server 8000 --bind 127.0.0.1 --directory build/web

web-offline: dist/play.html
dos: dist/POLAR.COM
windows: dist/PolarCourier.exe

build dist:
	mkdir -p $@

build/data.h: game/rules.relay game/levels.json tools/assemble.py | build
	$(PYTHON) tools/assemble.py

build/data.js: build/data.h
	@test -f $@ || $(PYTHON) tools/assemble.py

dist/polar-courier: src/unix.c src/terminal.c src/vm.c build/data.h | dist
	$(CC) $(NATIVE_FLAGS) -Ibuild src/unix.c src/terminal.c src/vm.c -o $@

build/vm.wasm.o: src/vm.c | build
	$(CLANG) --target=wasm32 -Os -ffreestanding -fno-jump-tables -c $< -o $@

build/vm.wasm: build/vm.wasm.o tools/link_wasm.py
	$(PYTHON) tools/link_wasm.py $< $@

dist/play.html: build/vm.wasm build/data.js web/index.html web/game.js web/style.css tools/package_web.py | dist
	$(PYTHON) tools/package_web.py

build/%.dos.o: src/%.c build/data.h | build
	$(DOS_CC) $(DOS_FLAGS) -Ibuild -c $< -o $@

build/dos-start.o: src/dos-start.S | build
	$(DOS_CC) -m16 -c $< -o $@

dist/POLAR.COM: $(DOS_OBJECTS) tools/link_com.py | dist
	$(PYTHON) tools/link_com.py $@ $(DOS_OBJECTS)

build/%.win.o: src/%.c build/data.h | build
	$(CLANG) $(WIN_FLAGS) -Ibuild -c $< -o $@

dist/PolarCourier.exe: $(WIN_OBJECTS) tools/link_pe.py tools/link_com.py | dist
	$(PYTHON) tools/link_pe.py $@ $(WIN_OBJECTS)

build/vm-native-test: tests/vm_driver.c src/vm.c | build
	$(CC) $(NATIVE_FLAGS) $^ -o $@

build/win-console-test: tests/win_console.c src/windows.c src/terminal.c src/vm.c build/data.h | build
	$(CC) $(NATIVE_FLAGS) -DWIN_CONSOLE_TEST -Ibuild tests/win_console.c src/windows.c src/terminal.c src/vm.c -o $@

test: native build/data.js build/vm-native-test build/win-console-test
	$(NODE) --test tests/game.test.cjs

clean:
ifeq ($(OS),Windows_NT)
	if exist "$(GAME)" del /q "$(GAME)"
else
	rm -rf build $(GAME)
endif

.PHONY: demo-web
demo-web:
	$(PYTHON) -u tools/demo_web.py

.PHONY: proof proof-build
proof-build:
	$(PYTHON) -u tools/proof.py
proof: proof-build
	@echo http://127.0.0.1:8001/
	$(PYTHON) -m http.server 8001 --bind 127.0.0.1 --directory build/proof
