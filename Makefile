CLANG ?= clang
PYTHON ?= python3
NODE ?= node
NATIVE_FLAGS = -std=c11 -O2 -Wall -Wextra -Werror
DOS_FLAGS = --target=i386-none-elf -m16 -std=c11 -Os -ffreestanding -fno-pic -fno-stack-protector -fno-jump-tables -fno-asynchronous-unwind-tables
DOS_OBJECTS = build/dos-start.o build/terminal.dos.o build/dos.dos.o build/vm.dos.o

.PHONY: all mac web dos test clean
all: mac web dos
mac: dist/polar-courier
web: dist/play.html
dos: dist/POLAR.COM

build dist:
	mkdir -p $@

build/data.h: game/rules.relay game/levels.json tools/assemble.py | build
	$(PYTHON) tools/assemble.py

build/data.js: build/data.h
	@test -f $@ || $(PYTHON) tools/assemble.py

dist/polar-courier: src/unix.c src/terminal.c src/vm.c build/data.h | dist
	$(CLANG) $(NATIVE_FLAGS) -Ibuild src/unix.c src/terminal.c src/vm.c -o $@

build/vm.wasm.o: src/vm.c | build
	$(CLANG) --target=wasm32 -Os -ffreestanding -fno-jump-tables -c $< -o $@

build/vm.wasm: build/vm.wasm.o tools/link_wasm.py
	$(PYTHON) tools/link_wasm.py $< $@

dist/play.html: build/vm.wasm build/data.js web/index.html web/game.js web/style.css tools/package_web.py | dist
	$(PYTHON) tools/package_web.py

build/%.dos.o: src/%.c build/data.h | build
	$(CLANG) $(DOS_FLAGS) -Ibuild -c $< -o $@

build/dos-start.o: src/dos-start.S | build
	$(CLANG) --target=i386-none-elf -m16 -c $< -o $@

dist/POLAR.COM: $(DOS_OBJECTS) tools/link_com.py | dist
	$(PYTHON) tools/link_com.py $@ $(DOS_OBJECTS)

build/vm-native-test: tests/vm_driver.c src/vm.c | build
	$(CLANG) $(NATIVE_FLAGS) $^ -o $@

test: all build/vm-native-test
	$(NODE) --test tests/game.test.cjs

clean:
	rm -rf build dist
