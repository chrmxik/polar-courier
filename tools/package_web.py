"""Embed the wasm, game data, styles and frontend into one offline HTML file."""
import base64
import sys
from pathlib import Path

page = Path("web/index.html").read_text()
if "--server" in sys.argv:
    start = page.index("<script>")
    end = page.index("</script>", start) + len("</script>")
    page = page[:start] + '<script src="polar_courier.js"></script>' + page[end:]
    page = page.replace("/* STYLE */", Path("web/style.css").read_text())
    Path("build/web/index.html").write_text(page)
    sys.exit(0)

wasm = base64.b64encode(Path("build/vm.wasm").read_bytes()).decode()
chunks = {
    "/* STYLE */": Path("web/style.css").read_text(),
    "/* GAME_DATA */": Path("build/data.js").read_text(),
    "/* WASM_DATA */": f'const WASM = "{wasm}";',
    "/* FRONTEND */": Path("web/game.js").read_text(),
}
for marker, content in chunks.items():
    page = page.replace(marker, content)
Path("dist/play.html").write_text(page)
