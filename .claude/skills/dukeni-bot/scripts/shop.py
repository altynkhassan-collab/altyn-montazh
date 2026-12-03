#!/usr/bin/env python3
"""Дүкен боты: каталог → өлшем → «немен жарасады» → себет → жеткізу → Kaspi → чек → иесі растайды → статус.

  python3 .claude/skills/dukeni-bot/scripts/shop.py new     <аты>   # Дүкендер/<аты>/config.json + img/
  python3 .claude/skills/dukeni-bot/scripts/shop.py check   <аты>   # каталогты тексеру, суреттерді кішірейту
  python3 .claude/skills/dukeni-bot/scripts/shop.py publish <аты>   # Cloudflare-ге шығару → setup сілтемесі
  python3 .claude/skills/dukeni-bot/scripts/shop.py status  <аты>   # бот қосылды ма
"""
import sys, os, json, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "sait-jasau", "scripts"))
import sait as S

EXAMPLE = {
  "SHOP_NAME": "", "SHOP_DESC": "", "ADMIN_ID": "",
  "KASPI_URL": "", "KASPI_PHONE": "", "KASPI_NAME": "",
  "DELIVERY": 1000, "DELIVERY_CITY": "", "DISCOUNT_FROM": 3, "DISCOUNT_PERCENT": 10, "cover": "",
  "products": [
    {"id": "p1", "name": "Тауар аты", "price": 10000, "sizes": ["S", "M", "L"], "img": "p1.jpg",
     "desc": "", "pairs": ["p2"], "why": "Неге жарасады — бір сөйлем"}
  ]
}

def d(name): return os.path.join("Дүкендер", name)
def cfgp(name): return os.path.join(d(name), "config.json")

def new(name):
    os.makedirs(os.path.join(d(name), "img"), exist_ok=True)
    if not os.path.exists(cfgp(name)): json.dump(EXAMPLE, open(cfgp(name), "w"), ensure_ascii=False, indent=1)
    print("дайын:", cfgp(name), "— тауарларды толтыр, суреттерді", os.path.join(d(name), "img"), "ішіне сал")

def check(name, quiet=False):
    from PIL import Image
    c = json.load(open(cfgp(name))); errs = []; ids = {p["id"] for p in c.get("products", [])}
    if not c.get("SHOP_NAME"): errs.append("SHOP_NAME жоқ")
    if not (c.get("KASPI_URL") or c.get("KASPI_PHONE")): errs.append("KASPI_URL немесе KASPI_PHONE керек")
    for p in c.get("products", []):
        for k in ("id", "name", "price"):
            if not p.get(k): errs.append(f"{p.get('id','?')}: {k} жоқ")
        for q in p.get("pairs", []):
            if q not in ids: errs.append(f"{p['id']}: pairs ішінде жоқ тауар {q}")
        img = os.path.join(d(name), "img", p.get("img", ""))
        if not p.get("img") or not os.path.exists(img): errs.append(f"{p['id']}: сурет жоқ ({p.get('img')})")
        else:
            im = Image.open(img).convert("RGB")
            if max(im.size) > 1280 or os.path.getsize(img) > 900_000:
                im.thumbnail((1280, 1280)); im.save(img, quality=85)
    if c.get("cover") and not os.path.exists(os.path.join(d(name), "img", c["cover"])): errs.append("cover суреті жоқ")
    if not c.get("ADMIN_ID"): print("⏳ ADMIN_ID әлі жоқ — бот қосылған соң иесі /id жазады")
    for e in errs: print("❌", e)
    if not errs and not quiet: print(f"✅ каталог дұрыс: {len(ids)} тауар")
    return not errs

def publish(name):
    if not check(name, True): sys.exit(1)
    c = json.load(open(cfgp(name)))
    acc = S.account(); sub = S.subdomain(acc, S.slug(name)[:20] + "-site")
    wname = S.slug(name) + "-shop"
    work = os.path.join(".bot", wname); os.makedirs(work, exist_ok=True)
    meta = os.path.join(work, "meta.json"); m = json.load(open(meta)) if os.path.exists(meta) else {}
    if not m.get("ns"):
        lst = S.api("GET", f"/accounts/{acc}/storage/kv/namespaces?per_page=100")
        ns = next((n["id"] for n in lst.get("result", []) if n["title"] == f"shop-{wname}"), None)
        if not ns:
            r = S.api("POST", f"/accounts/{acc}/storage/kv/namespaces", {"title": f"shop-{wname}"})
            if not r.get("success"): print("❌", r.get("errors")); sys.exit(2)
            ns = r["result"]["id"]
        m["ns"] = ns; json.dump(m, open(meta, "w"))
    put = lambda key, path: S.wr(["kv", "key", "put", key, "--path", path, "--namespace-id", m["ns"], "--remote"], work, acc)
    tmp = os.path.join(work, "_config.json"); json.dump(c, open(tmp, "w"), ensure_ascii=False)
    r = put("_config", tmp)
    if r.returncode: print("❌", r.stderr[-300:]); sys.exit(2)
    imgs = os.path.join(d(name), "img")
    for f in os.listdir(imgs):
        if f.startswith("."): continue
        r = put("img/" + f, os.path.join(imgs, f))
        if r.returncode: print("❌ сурет:", f, r.stderr[-200:]); sys.exit(2)
    subprocess.run(["cp", os.path.join(HERE, "worker.js"), os.path.join(work, "worker.js")], check=True)
    open(os.path.join(work, "wrangler.toml"), "w").write(
        f'name = "{wname}"\nmain = "worker.js"\ncompatibility_date = "2025-09-01"\nworkers_dev = true\npreview_urls = false\n\n'
        f'[[kv_namespaces]]\nbinding = "SITE"\nid = "{m["ns"]}"\n')
    r = S.wr(["deploy"], work, acc)
    if r.returncode: print("❌ жариялау қатесі:", (r.stdout + r.stderr)[-600:]); sys.exit(2)
    url = f"https://{wname}.{sub}.workers.dev"
    for i in range(30):
        if subprocess.run(["curl", "-s", "-o", "/dev/null", "-w", "%{http_code}", url + "/"], capture_output=True, text=True).stdout == "200": break
        time.sleep(10)
    json.dump({**m, "url": url}, open(meta, "w"))
    print("✅ дүкен боты жарияланды:", url)
    print("🔑 токен қою беті (бір рет):", url + "/setup")
    print("ℹ️ Жаңа адрес болса, Telegram 2–5 минутта таниды. «⏳» шықса — сәл күтіп қайта қойсын.")

def status(name):
    meta = os.path.join(".bot", S.slug(name) + "-shop", "meta.json")
    if not os.path.exists(meta): print("жарияланбаған"); return
    url = json.load(open(meta))["url"]
    r = subprocess.run(["curl", "-s", url + "/setup"], capture_output=True, text=True).stdout
    print("сілтеме:", url); print("токен:", "✅ қосылған" if "бұрын қойылған" in r else "❌ әлі жоқ — " + url + "/setup")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""; arg = sys.argv[2] if len(sys.argv) > 2 else ""
    {"new": lambda: new(arg), "check": lambda: check(arg), "publish": lambda: publish(arg), "status": lambda: status(arg)}.get(cmd, lambda: print(__doc__))()
