"""Preview a dungeon JSON in the web tool, without pressing "Load .json".

    python preview_dungeon.py my-dungeon.json                   # opens your browser on the dungeon (slowly turning)
    python preview_dungeon.py my-dungeon.json --png out.png     # headless screenshot (needs playwright, see below)
    python preview_dungeon.py my-dungeon.json --gif out.gif     # headless turntable GIF
    python preview_dungeon.py my-dungeon.json --online          # opens the ONLINE tool with the dungeon inside the link (no build)
    python preview_dungeon.py my-dungeon.json --link            # only prints that link (a castle with 300 walls is ~2000 characters)

Inside the dungeon-builder repository it serves dist/ (built on the first run with scripts/build_site.py, ~40 s) plus your JSON on a
local port. Anywhere else (the skill copied into another project) it uses the ONLINE tool: no build, no repo needed. Local mode opens
http://127.0.0.1:PORT/?load=__dungeon.json&spin=1 . For --png / --gif:  pip install playwright pillow && playwright install chromium
"""
import argparse
import base64
import functools
import gzip
import http.server
import os
import subprocess
import sys
import threading
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))


def find_repo():
    """the dungeon-builder repository (with scripts/build_site.py) above this file, or None when the skill was copied elsewhere"""
    d = HERE
    for _ in range(6):
        if os.path.isfile(os.path.join(d, "scripts", "build_site.py")) and os.path.isdir(os.path.join(d, "generator")):
            return d
        d = os.path.dirname(d)
    return None


ROOT = find_repo()
DIST = os.path.join(ROOT, "dist") if ROOT else None
ONLINE = "https://giuliopisani1989.github.io/dungeon-builder/"


def online_link(path):
    raw = gzip.compress(open(path, "rb").read(), 9, mtime=0)
    return ONLINE + "#d=" + base64.urlsafe_b64encode(raw).decode().rstrip("=")


def ensure_dist():
    if not os.path.isfile(os.path.join(DIST, "index.html")) or not os.path.isdir(os.path.join(DIST, "meshes")):
        print("building the site (first run, ~40 s)...", flush=True)
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "build_site.py")], check=True)
    else:                                                       # keep the page itself fresh without a full rebuild
        import shutil
        for f in os.listdir(os.path.join(ROOT, "site")):
            src = os.path.join(ROOT, "site", f)
            if os.path.isfile(src):
                shutil.copy2(src, os.path.join(DIST, f))


def serve(json_path):
    class H(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            if self.path.split("?")[0] == "/__dungeon.json":
                data = open(json_path, "rb").read()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            else:
                super().do_GET()

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=DIST))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, "http://127.0.0.1:%d/" % srv.server_address[1]


ORBIT_JS = """(a) => {
  const b = window.__b7, t = window.__t0 = window.__t0 || {p: b.camera.position.clone(), c: b.controls.target.clone()};
  const dx = t.p.x - t.c.x, dy = t.p.y - t.c.y, co = Math.cos(a), si = Math.sin(a);
  b.camera.position.set(t.c.x + dx * co - dy * si, t.c.y + dx * si + dy * co, t.p.z);
  b.controls.target.copy(t.c); b.controls.update(); b.renderer.render(b.scene, b.camera);
}"""


def capture(base, png, gif, size, frames, url=None):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("--png/--gif need playwright:  pip install playwright pillow && playwright install chromium")
    w, h = size
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        pg = br.new_page(viewport={"width": w, "height": h})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(url or (base + "?load=__dungeon.json&clean=1"))
        pg.wait_for_function("window.__b7 && document.getElementById('load').style.display === 'none'", timeout=180000)
        pg.wait_for_timeout(4000 if url else 1500)                               # camera fly-in + a last repaint
        if png:
            pg.screenshot(path=png, timeout=300000)
            print("wrote", png)
        if gif:
            from PIL import Image
            import io
            pg.evaluate("() => { window.__b7.controls.autoRotate = false; }")
            ims = []
            for k in range(frames):
                pg.evaluate(ORBIT_JS, 2 * 3.14159265 * k / frames)
                ims.append(Image.open(io.BytesIO(pg.screenshot(timeout=300000))).convert("RGB").resize((w * 2 // 3, h * 2 // 3)))
            pal = ims[0].quantize(colors=128, dither=Image.NONE)
            fr = [im.quantize(palette=pal, dither=Image.NONE) for im in ims]
            fr[0].save(gif, save_all=True, append_images=fr[1:], duration=70, loop=0, optimize=True, disposal=1)
            print("wrote", gif)
        br.close()
        for e in errs:
            print("page error:", e)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json")
    ap.add_argument("--png")
    ap.add_argument("--gif")
    ap.add_argument("--size", default="1280x720")
    ap.add_argument("--frames", type=int, default=48)
    ap.add_argument("--link", action="store_true", help="print a link to the online tool with the dungeon inside")
    ap.add_argument("--online", action="store_true", help="open the ONLINE tool in your browser with the dungeon inside the link (no local build)")
    a = ap.parse_args()
    path = os.path.abspath(a.json)
    if a.link or a.online:
        url = online_link(path)
        print(url)
        if a.online:
            if len(url) > 8000:
                sys.exit("the link is too long for a browser: use the local preview or drop the .json on the page")
            webbrowser.open(url)
        return
    size = tuple(int(v) for v in a.size.split("x"))
    if ROOT is None:                                            # portable skill: online tool
        url = online_link(path)
        if a.png or a.gif:
            capture(None, a.png, a.gif, size, a.frames, url=url.replace(ONLINE, ONLINE + "?clean=1", 1))
        else:
            print(url)
            webbrowser.open(url)
        return
    ensure_dist()
    srv, base = serve(path)
    if a.png or a.gif:
        capture(base, a.png, a.gif, size, a.frames)
        return
    url = base + "?load=__dungeon.json&spin=1"
    print("preview:", url, "\n(Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
