const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const fs = require("node:fs");
const test = require("node:test");
const vm = require("node:vm");
const { width, height, boardBase, registers: r, levels, program } =
    vm.runInNewContext(fs.readFileSync("build/data.js", "utf8") + "\nDATA;");
const page = fs.readFileSync("dist/play.html", "utf8");
const encoded = page.match(/const WASM = "([^"]+)"/)[1];
const { exports: wasm } = new WebAssembly.Instance(new WebAssembly.Module(Buffer.from(encoded, "base64")));
const address = 512;
new Int32Array(wasm.memory.buffer, address, program.length).set(program);
const memory = new Int32Array(wasm.memory.buffer, 0, boardBase + width * height);
const directions = [0, -width, width, -1, 1];
const keys = " wsadf";

function initial(level) {
    const state = Array(memory.length).fill(0);
    state[r.player] = level.start;
    state[r.energy] = level.energy;
    state[r.remaining] = level.cells;
    [...level.board].forEach((tile, index) => { state[boardBase + index] = tile.charCodeAt(0); });
    return state;
}

function turn(state, action) {
    memory.set(state);
    memory[r.action] = action;
    assert.equal(wasm.vm_run(0, address, program.length / 4), 0);
    return [...memory];
}

// Independent functional model for checking the VM over randomized command sequences.
function model(state, action) {
    const next = state.slice();
    next[r.action] = action;
    next[r.message] = 0;
    if (state[r.status]) return next;

    if (action === 5) {
        next[r.polarity] = 1 - state[r.polarity];
        next[r.message] = 5;
    } else {
        next[r.target] = state[r.player];
        if (action < 1 || action > 4) return next;
        const target = state[r.player] + directions[action];
        const position = boardBase + target;
        const tile = String.fromCharCode(state[position]);
        next[r.target] = target;
        next[r.address] = position;
        next[r.tile] = state[position];

        if (tile === "#") next[r.message] = 1;
        else if ((tile === "+" && state[r.polarity]) || (tile === "-" && !state[r.polarity]))
            next[r.message] = 2;
        else if (tile === "E" && state[r.remaining]) next[r.message] = 3;
        if (next[r.message]) return next;

        if (tile === "*") {
            next[position] = next[r.tile] = ".".charCodeAt(0);
            next[r.remaining]--;
            next[r.message] = 4;
        }
        if (tile === "E") next[r.status] = 1;
        next[r.player] = target;
    }
    next[r.energy]--;
    if (next[r.energy] === 0 && next[r.status] === 0) next[r.status] = 2;
    return next;
}

function runNative(programWords, cases) {
    const result = spawnSync("build/vm-native-test", [], {
        input: [programWords.length / 4, ...programWords, ...cases.flat()].join(" "),
        encoding: "utf8",
        maxBuffer: 4 * 1024 * 1024,
    });
    assert.ifError(result.error);
    assert.equal(result.status, 0, result.stderr);
    return result.stdout.trim().split("\n").map(row => row.split(" ").map(Number));
}

test("instruction limit, invalid opcode and arithmetic", () => {
    assert.equal(runNative([8, 0, 0, 0], [initial(levels[0])])[0][0], -1);
    assert.equal(runNative([99, 0, 0, 0], [initial(levels[0])])[0][0], -1);
    const result = runNative([1, 1, 8, 0, 3, 1, -3, 0, 0, 0, 0, 0], [initial(levels[0])])[0];
    assert.equal(result[0], 0);
    assert.equal(result[2], 5);
});

test("wall, polarity gate, pickup, locked exit, loss, and victory on last turn", () => {
    const start = initial(levels[0]);
    assert.equal(turn(start, 1)[r.message], 1);
    assert.equal(turn(start, 1)[r.energy], start[r.energy]);

    const gate = start.slice();
    gate[r.player] = 2 * width + 3;
    assert.equal(turn(gate, 2)[r.message], 2);
    assert.equal(turn(turn(gate, 5), 2)[r.player], 3 * width + 3);

    const pickup = start.slice();
    pickup[r.player] = width + 3;
    assert.equal(turn(pickup, 4)[r.remaining], start[r.remaining] - 1);

    const exit = start.slice();
    exit[r.player] = 5 * width + 6;
    exit[r.energy] = 1;
    assert.equal(turn(exit, 4)[r.message], 3);
    assert.equal(turn(exit, 5)[r.status], 2);
    exit[r.remaining] = 0;
    assert.equal(turn(exit, 4)[r.status], 1);
});

test("6,000 seeded transitions agree across the C and WASM builds and the model", () => {
    let seed = 0x218cb7f;
    const random = limit => {
        seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
        return seed % limit;
    };
    const cases = [];
    const expected = [];
    for (let sequence = 0; sequence < 120; sequence++) {
        let state = initial(levels[sequence % levels.length]);
        for (let step = 0; step < 50; step++) {
            const action = random(7);
            const next = model(state, action);
            assert.deepEqual(turn(state, action), next);
            const input = state.slice();
            input[r.action] = action;
            cases.push(input);
            expected.push([0, ...next]);
            state = next;
        }
    }
    const native = runNative(program, cases);
    assert.equal(native.length, expected.length);
    native.forEach((state, index) => assert.deepEqual(state, expected[index], `transition ${index}`));
});

// Breadth-first search finds the shortest solution within the energy limit.
function solve(level) {
    const start = initial(level);
    const queue = [{ state: start, path: "" }];
    const seen = new Set();
    for (let index = 0; index < queue.length; index++) {
        const { state, path } = queue[index];
        if (state[r.status] === 1) return path;
        if (state[r.status]) continue;

        for (let action = 1; action <= 5; action++) {
            const next = model(state, action);
            if (next[r.energy] === state[r.energy]) continue;
            const key = [next[r.player], next[r.polarity], next.slice(boardBase).join(",")].join("|");
            if (seen.has(key)) continue;
            seen.add(key);
            queue.push({ state: next, path: path + keys[action] });
        }
    }
    return null;
}

test("the Unix terminal and Win32 adapter can both play all three routes", context => {
    const solutions = levels.map(level => {
        const path = solve(level);
        assert.ok(path, `No solution for ${level.title}`);
        context.diagnostic(`${level.title}: ${path.length} / ${level.energy} turns`);
        return path;
    });
    for (const executable of ["./polar-courier", "./build/win-console-test"]) {
        const result = spawnSync(executable, [], {
            input: solutions.join("n") + "q", encoding: "utf8",
        });
        assert.ifError(result.error);
        assert.equal(result.status, 0, result.stderr);
        assert.equal((result.stdout.match(/Route complete!/g) || []).length, 2);
        assert.match(result.stdout, /All routes complete!/);
    }
});

test("offline web page boots WASM, reacts to buttons and keyboard, and advances levels", async () => {
    class Element {
        handlers = {};
        children = [];
        classList = { add() {} };
        append(...children) { this.children.push(...children); }
        addEventListener(name, callback) { this.handlers[name] = callback; }
        click() { this.handlers.click(); }
    }
    const elements = new Map();
    const buttons = Array.from({ length: 5 }, (_, index) => Object.assign(new Element(), {
        dataset: { action: String(index + 1) },
    }));
    const document = Object.assign(new Element(), {
        getElementById(id) {
            if (!elements.has(id)) elements.set(id, new Element());
            return elements.get(id);
        },
        querySelectorAll() { return buttons; },
        createElement() { return new Element(); },
    });
    const script = page.match(/<script>([\s\S]+)<\/script>/)[1];
    await vm.runInNewContext(script, { document, WebAssembly, atob, console });
    assert.equal(elements.get("board").children.length, width * height);
    buttons[4].click();
    assert.equal(elements.get("polarity").textContent, "−");
    elements.get("reset").click();
    assert.equal(elements.get("polarity").textContent, "+");
    for (const key of solve(levels[0])) document.handlers.keydown({ key, preventDefault() {} });
    assert.equal(elements.get("message").textContent, "Маршрут пройден.");
    assert.equal(elements.get("next").hidden, false);
    elements.get("next").click();
    assert.equal(elements.get("level").textContent, "2 / 3");
});
