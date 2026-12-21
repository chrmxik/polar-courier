(async () => {
    "use strict";

    const { width, height, boardBase, registers: r, levels, program } = DATA;
    const messages = ["", "Стена перекрывает путь.", "Переключи полярность, чтобы пройти.",
        "Выход откроется после сбора всех батарей.", "Батарея собрана.", "Полярность переключена."];
    const tiles = {
        "#": ["wall", ""], ".": ["floor", ""], "*": ["battery", "▰"],
        "+": ["positive", "+"], "-": ["negative", "−"], "E": ["exit", "↗"],
    };
    const keys = { ArrowUp: 1, w: 1, ArrowDown: 2, s: 2, ArrowLeft: 3, a: 3,
        ArrowRight: 4, d: 4, f: 5, ц: 1, ы: 2, ф: 3, в: 4, а: 5 };
    const elements = Object.fromEntries(["board", "level", "level-name", "message",
        "energy", "remaining", "polarity", "next", "reset"].map(id => [id, document.getElementById(id)]));
    const buttons = [...document.querySelectorAll("[data-action]")];

    try {
        function report(detail) {
            if (typeof window !== "undefined" && window.parent !== window && location.protocol === "http:") {
                window.parent.postMessage(detail, location.origin);
            }
        }
        const words = boardBase + width * height;
        let buffer, stateAddress, turn;
        if (typeof createPolar === "function") {
            // Emscripten reserves the low addresses for its own runtime.
            const core = await createPolar();
            stateAddress = core._malloc(4 * (words + program.length));
            if (!stateAddress) throw Error("Allocation failed");
            buffer = core.HEAP32.buffer;
            turn = core._vm_run;
        } else {
            // The freestanding offline module owns all of linear memory.
            const bytes = Uint8Array.from(atob(WASM), character => character.charCodeAt(0));
            const module = await WebAssembly.compile(bytes);
            const instance = await WebAssembly.instantiate(module);
            stateAddress = 0;
            buffer = instance.exports.memory.buffer;
            turn = instance.exports.vm_run;
            report({ exports: Object.keys(instance.exports), size: bytes.length });
        }
        const state = new Int32Array(buffer, stateAddress, words);
        const programAddress = stateAddress + 4 * words;
        new Int32Array(buffer, programAddress, program.length).set(program);
        let level = 0;

        const cells = Array.from({ length: width * height }, () => document.createElement("span"));
        elements.board.append(...cells);

        function draw() {
            elements.level.textContent = `${level + 1} / ${levels.length}`;
            elements["level-name"].textContent = levels[level].name;
            elements.energy.textContent = state[r.energy];
            elements.remaining.textContent = state[r.remaining];
            elements.polarity.textContent = state[r.polarity] ? "−" : "+";

            for (const [index, cell] of cells.entries()) {
                const tile = String.fromCharCode(state[boardBase + index]);
                const [kind, mark] = tiles[tile];
                const isPlayer = index === state[r.player];
                cell.className = "tile " + (isPlayer ? "drone" : kind);
                cell.textContent = isPlayer ? "◆" : mark;
                if (!isPlayer && tile === "E" && state[r.remaining]) cell.classList.add("locked");
            }

            const status = state[r.status];
            buttons.forEach(button => { button.disabled = status !== 0; });
            const last = level === levels.length - 1;
            elements.next.hidden = status !== 1 || last;
            elements.message.textContent = status === 1
                ? (last ? "Все маршруты пройдены." : "Маршрут пройден.")
                : status === 2 ? "Энергия закончилась. Начни маршрут заново."
                    : messages[state[r.message]];
        }

        function load() {
            const stage = levels[level];
            state.fill(0);
            state[r.player] = stage.start;
            state[r.energy] = stage.energy;
            state[r.remaining] = stage.cells;
            for (let index = 0; index < stage.board.length; ++index) {
                state[boardBase + index] = stage.board.charCodeAt(index);
            }
            draw();
        }

        function act(action) {
            if (state[r.status]) return;
            state[r.action] = action;
            const before = state[r.energy];
            const result = turn(stateAddress, programAddress, program.length / 4);
            report({ action, result, before, energy: state[r.energy], polarity: state[r.polarity] });
            if (result !== 0) {
                elements.message.textContent = "Ошибка игровой логики. Перезапусти маршрут.";
                return;
            }
            draw();
        }

        function reset() {
            if (state[r.status] === 1 && level === levels.length - 1) level = 0;
            load();
        }

        function next() {
            if (state[r.status] === 1 && level < levels.length - 1) {
                level++;
                load();
            }
        }

        buttons.forEach(button => button.addEventListener("click", () => act(Number(button.dataset.action))));
        elements.reset.addEventListener("click", reset);
        elements.next.addEventListener("click", next);
        document.addEventListener("keydown", event => {
            if (event.altKey || event.ctrlKey || event.metaKey) return;
            const key = event.key.length === 1 ? event.key.toLowerCase() : event.key;
            if (Object.hasOwn(keys, key) || ["r", "к", "n", "т"].includes(key)) {
                event.preventDefault();
                if (event.repeat) return;
                if (Object.hasOwn(keys, key)) act(keys[key]);
                else if (key === "r" || key === "к") reset();
                else next();
            }
        });
        load();
    } catch (error) {
        elements.message.textContent = "Не удалось запустить WebAssembly.";
        console.error(error);
    }
})();
