// Exercise the files served by make serve, including the real WebAssembly fetch.
// Run with Node 20+ while the local server is active.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const base = "http://127.0.0.1:8000/";
const elements = new Map();
function element() {
    return {
        handlers: {}, classList: { add() {} }, append() {},
        addEventListener(name, fn) { this.handlers[name] = fn; },
    };
}
const document = Object.assign(element(), {
    currentScript: { src: base + "polar_courier.js" },
    getElementById(id) {
        if (!elements.has(id)) elements.set(id, element());
        return elements.get(id);
    },
    createElement: element, querySelectorAll: () => [],
});

(async () => {
    const page = await (await fetch(base)).text();
    assert.match(page, /src="polar_courier.js"/);
    const script = await (await fetch(document.currentScript.src)).text();
    const fetched = [];
    const context = {
        document, WebAssembly, console, URL, TextDecoder, TextEncoder,
        performance, setTimeout, clearTimeout, location: new URL(base),
        fetch(url, opts) {
            fetched.push(new URL(url, base).pathname);
            return fetch(new URL(url, base), opts);
        }
    };
    context.window = context.parent = context;
    await vm.runInNewContext(script, context);
    assert.ok(fetched.includes("/polar_courier.wasm"));
    assert.equal(elements.get("level").textContent, "1 / 3");
    for (const key of fs.readFileSync("tests/moves.txt", "utf8").trim()) {
        document.handlers.keydown({ key, preventDefault() {} });
    }
    assert.equal(elements.get("message").textContent, "Все маршруты пройдены.");
    console.log("HTTP: loaded JS and separate Wasm, completed all three routes.");
})();
