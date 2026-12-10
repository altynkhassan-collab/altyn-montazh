// Дүкен боты (dukeni-bot скиллі): каталог → өлшем → себет → «мұнымен жарасады» → жеткізу → Kaspi → чек → иесі растайды → статус
let CAT = {}, CFG = {};
let DELIV = 1000, DISC_FROM = 3, DISC = 0.1;
const fmt = (n) => n.toLocaleString("ru-RU").replace(/,/g, " ") + " ₸";
const esc = (s) => String(s || "").replace(/[<>&]/g, (c) => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;" }[c]));

async function tg(env, m, b) {
  const r = await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/${m}`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(b) });
  return r.json();
}
const send = (env, chat_id, text, kb) => tg(env, "sendMessage", { chat_id, text, parse_mode: "HTML", ...(kb ? { reply_markup: kb } : {}) });
const ik = (rows) => ({ inline_keyboard: rows });

const getJ = async (env, k, d) => JSON.parse((await env.SITE.get(k)) || JSON.stringify(d));
const putJ = (env, k, v) => env.SITE.put(k, JSON.stringify(v));

function totals(cart) {
  const sum = cart.reduce((a, x) => a + CAT[x.id].p * x.q, 0);
  const cnt = cart.reduce((a, x) => a + x.q, 0);
  const disc = DISC && cnt >= DISC_FROM ? Math.round(sum * DISC) : 0;
  return { sum, cnt, disc, total: sum - disc };
}
function cartText(cart, deliv) {
  if (!cart.length) return "🛒 Себет бос.";
  const t = totals(cart);
  let s = "🛒 <b>Себетіңіз:</b>\n" + cart.map((x, i) => `${i + 1}. ${CAT[x.id].n}${x.sz ? " · " + x.sz : ""} × ${x.q} — ${fmt(CAT[x.id].p * x.q)}`).join("\n");
  s += `\n\nСомасы: ${fmt(t.sum)}`;
  if (!DISC) {} else if (t.disc) s += `\n🎁 Жеңілдік (${DISC_FROM}+ зат, −10%): −${fmt(t.disc)}`;
  else s += `\n💡 Тағы ${DISC_FROM - t.cnt} зат қоссаңыз — <b>${Math.round(DISC * 100)}% жеңілдік</b>`;
  if (deliv) s += `\n🚚 Жеткізу: ${fmt(DELIV)}`;
  s += `\n<b>Барлығы: ${fmt(t.total + (deliv ? DELIV : 0))}</b>`;
  return s;
}
const MAIN = ik([[{ text: "👗 Каталог", callback_data: "cat" }, { text: "🛒 Себет", callback_data: "cart" }], [{ text: "💬 Иесіне жазу", callback_data: "ask" }]]);

async function showItem(env, chat, id, base) {
  const it = CAT[id];
  const rows = [];
  if (it.sz.length) rows.push(it.sz.map((z) => ({ text: z, callback_data: `add:${id}:${z}` })));
  else rows.push([{ text: "➕ Себетке салу", callback_data: `add:${id}:` }]);
  rows.push([{ text: "✨ Немен жарасады?", callback_data: `pair:${id}` }]);
  rows.push([{ text: "⬅ Каталог", callback_data: "cat" }, { text: "🛒 Себет", callback_data: "cart" }]);
  return tg(env, "sendPhoto", { chat_id: chat, photo: `${base}/img/${CAT[id].img || id + ".jpg"}`, parse_mode: "HTML",
    caption: `<b>${it.n}</b>\n💰 ${fmt(it.p)}${it.d ? "\n" + esc(it.d) : ""}\n\n${it.sz.length ? "Өлшемді таңдаңыз 👇" : "Себетке салу 👇"}`, reply_markup: ik(rows) });
}
async function showPairs(env, chat, id, added) {
  const it = CAT[id];
  const rows = (it.pair || []).filter((p) => CAT[p]).map((p) => [{ text: `${CAT[p].n} — ${fmt(CAT[p].p)}`, callback_data: `i:${p}` }]);
  rows.push([{ text: "🛒 Себетке өту", callback_data: "cart" }, { text: "⬅ Каталог", callback_data: "cat" }]);
  const txt = (added ? `✅ <b>${it.n}</b> себетке қосылды!\n\n` : "") +
    (rows.length > 1 ? `✨ <b>${it.n} — немен жарасады:</b>\n<i>${esc(it.why || "")}</i>\n\n` : "") +
    (DISC ? `🎁 ${DISC_FROM} зат алсаңыз — ${Math.round(DISC * 100)}% жеңілдік` : "");
  return send(env, chat, txt || "👇", ik(rows));
}

async function onUpdate(env, u, base) {
  const ADMIN = String(CFG.ADMIN_ID);
  if (u.callback_query) {
    const q = u.callback_query, uid = q.from.id, [a, x, y] = (q.data || "").split(":");
    await tg(env, "answerCallbackQuery", { callback_query_id: q.id });
    if (a === "cat") return send(env, uid, "👗 <b>Каталог</b> — киімді таңдаңыз:", ik(Object.entries(CAT).map(([k, v]) => [{ text: `${v.n} — ${fmt(v.p)}`, callback_data: `i:${k}` }])));
    if (a === "i") return showItem(env, uid, x, base);
    if (a === "pair") return showPairs(env, uid, x, false);
    if (a === "add") {
      const cart = await getJ(env, "cart_" + uid, []);
      const f = cart.find((c) => c.id === x && c.sz === (y || ""));
      f ? f.q++ : cart.push({ id: x, sz: y || "", q: 1 });
      await putJ(env, "cart_" + uid, cart);
      return showPairs(env, uid, x, true);
    }
    if (a === "cart") {
      const cart = await getJ(env, "cart_" + uid, []);
      return send(env, uid, cartText(cart), cart.length ? ik([[{ text: "✅ Рәсімдеу", callback_data: "co" }], [{ text: "👗 Тағы қосу", callback_data: "cat" }, { text: "🗑 Тазалау", callback_data: "clr" }]]) : MAIN);
    }
    if (a === "clr") { await env.SITE.delete("cart_" + uid); return send(env, uid, "🗑 Себет тазаланды.", MAIN); }
    if (a === "ask") { await putJ(env, "st_" + uid, { s: "ask" }); return send(env, uid, "💬 Сұрағыңызды жазыңыз — иесіне жіберемін."); }
    if (a === "co") {
      await putJ(env, "st_" + uid, { s: "name" });
      return send(env, uid, "📝 Рәсімдейміз!\n1/3. Аты-жөніңіз?");
    }
    if (a === "dv") {
      const st = await getJ(env, "st_" + uid, {});
      st.deliv = x === "1";
      if (st.deliv) { st.s = "addr"; await putJ(env, "st_" + uid, st); return send(env, uid, "📍 Жеткізу мекенжайы (көше, үй, пәтер):"); }
      return pay(env, uid, st);
    }
    // --- иесінің батырмалары
    if (String(uid) !== ADMIN) return;
    const o = await getJ(env, "ord_" + x, null);
    if (!o) return;
    const cust = o.uid;
    let note, kb;
    if (a === "ok") { note = "✅ Төлем расталды"; await send(env, cust, `✅ <b>Тапсырысыңыз №${x} қабылданды!</b>\n${o.deliv ? "Ертең жеткіземіз 🚚" : "Дүкеннен алып кете аласыз 🏬" + (CFG.PICKUP_ADDR ? "\n📍 " + esc(CFG.PICKUP_ADDR) : "")}\nРақмет! 🤍`, MAIN);
      kb = ik([[{ text: o.deliv ? "🚚 Жолда" : "📦 Дайын", callback_data: `way:${x}` }]]); }
    else if (a === "no") { note = "❌ Бас тартылды"; await send(env, cust, "😔 Төлем табылмады. Чекті қайта жіберіңіз немесе сұрағыңызды жазыңыз."); }
    else if (a === "way") { note = o.deliv ? "🚚 Жолда" : "📦 Алып кетуге дайын"; await send(env, cust, o.deliv ? `🚚 Тапсырыс №${x} жолда! Курьер жақында хабарласады.` : `📦 Тапсырыс №${x} дайын, алып кетуге болады.` + (CFG.PICKUP_ADDR ? "\n📍 " + esc(CFG.PICKUP_ADDR) : ""));
      kb = ik([[{ text: "✅ Жеткізілді", callback_data: `done:${x}` }]]); }
    else if (a === "done") { note = "✅ Жеткізілді"; await send(env, cust, `🎉 Тапсырыс №${x} жеткізілді. Киім ұнаса — Instagram-да белгілеңіз! 🤍`); }
    return tg(env, "editMessageReplyMarkup", { chat_id: q.message.chat.id, message_id: q.message.message_id, reply_markup: kb || ik([[{ text: note, callback_data: "x" }]]) });
  }

  const m = u.message;
  if (!m || m.chat.type !== "private") return;
  const uid = m.chat.id, text = (m.text || "").trim();
  if (text === "/id") return send(env, uid, `Сіздің ID: <code>${uid}</code>`);
  if (!CFG.ADMIN_ID) return send(env, uid, "⚙️ Бот бапталып жатыр. Иесі: /id жазып, санын Claude-қа жіберіңіз.");
  if (text.startsWith("/start")) {
    await env.SITE.delete("st_" + uid);
    if (CFG.cover) await tg(env, "sendPhoto", { chat_id: uid, photo: `${base}/img/${CFG.cover}` });
    const lines = [`👋 Сәлеметсіз бе! <b>${esc(CFG.SHOP_NAME || "Дүкен")}</b>-ға қош келдіңіз.`, CFG.SHOP_DESC ? esc(CFG.SHOP_DESC) : "",
      "👗 Каталогтан таңдаңыз — бот <b>немен жарасатынын</b> өзі ұсынады.",
      DISC ? `🎁 ${DISC_FROM} зат алсаңыз — ${Math.round(DISC * 100)}% жеңілдік.` : "",
      DELIV ? `🚚 Жеткізу${CFG.DELIVERY_CITY ? " (" + esc(CFG.DELIVERY_CITY) + ")" : ""} — ${fmt(DELIV)}.` : "🚚 Жеткізу — тегін."].filter(Boolean);
    return send(env, uid, lines.join("\n"), MAIN);
  }
  const st = await getJ(env, "st_" + uid, null);
  if (st && st.s === "ask" && text) {
    await env.SITE.delete("st_" + uid);
    await send(env, CFG.ADMIN_ID, `💬 ${esc(m.from.first_name)} (<code>${uid}</code>):\n${esc(text)}`);
    return send(env, uid, "✅ Жіберілдi, жақында жауап береміз.", MAIN);
  }
  if (st && st.s === "name" && text) {
    st.name = text.slice(0, 80); st.s = "phone"; await putJ(env, "st_" + uid, st);
    return tg(env, "sendMessage", { chat_id: uid, text: "2/3. Телефон нөміріңіз:", reply_markup: { keyboard: [[{ text: "📱 Нөмірді жіберу", request_contact: true }]], resize_keyboard: true, one_time_keyboard: true } });
  }
  if (st && st.s === "phone" && (m.contact || text)) {
    st.phone = m.contact ? m.contact.phone_number : text.slice(0, 30); st.s = "dv"; await putJ(env, "st_" + uid, st);
    await tg(env, "sendMessage", { chat_id: uid, text: "✓", reply_markup: { remove_keyboard: true } });
    return send(env, uid, "3/3. Қалай аласыз?", ik([[{ text: DELIV ? `🚚 Жеткізу (${fmt(DELIV)})` : "🚚 Жеткізу (тегін)", callback_data: "dv:1" }], [{ text: "🏬 Өзім алып кетемін" + (CFG.PICKUP_ADDR ? " · " + CFG.PICKUP_ADDR : ""), callback_data: "dv:0" }]]));
  }
  if (st && st.s === "addr" && text) { st.addr = text.slice(0, 200); return pay(env, uid, st); }
  if (m.photo || m.document) {
    const o = await getJ(env, "pend_" + uid, null);
    if (!o) return send(env, uid, "Алдымен тапсырысты рәсімдеңіз 🙂", MAIN);
    const cart = o.cart, t = totals(cart);
    await send(env, CFG.ADMIN_ID, `🛍 <b>Жаңа тапсырыс №${o.id}</b>\n👤 ${esc(o.name)}\n📱 ${esc(o.phone)}\n${o.deliv ? "🚚 " + esc(o.addr) : "🏬 Өзі алып кетеді"}\n\n` +
      cart.map((x) => `• ${CAT[x.id].n}${x.sz ? " · " + x.sz : ""} × ${x.q}`).join("\n") + `\n\n💰 <b>${fmt(t.total + (o.deliv ? DELIV : 0))}</b> — Kaspi-ге түскенін тексеріңіз:`);
    await tg(env, "copyMessage", { chat_id: CFG.ADMIN_ID, from_chat_id: uid, message_id: m.message_id,
      reply_markup: ik([[{ text: "✅ Растау", callback_data: `ok:${o.id}` }, { text: "❌ Бас тарту", callback_data: `no:${o.id}` }]]) });
    await env.SITE.delete("pend_" + uid); await env.SITE.delete("cart_" + uid);
    return send(env, uid, "🧾 Чек қабылданды! Тексеріп, жақында хабарласамыз.");
  }
  return send(env, uid, "Мәзірден таңдаңыз 👇", MAIN);
}

async function pay(env, uid, st) {
  const cart = await getJ(env, "cart_" + uid, []);
  if (!cart.length) { await env.SITE.delete("st_" + uid); return send(env, uid, "Себет бос.", MAIN); }
  const id = String(Date.now()).slice(-6);
  const o = { id, uid, name: st.name, phone: st.phone, deliv: !!st.deliv, addr: st.addr || "", cart };
  await putJ(env, "ord_" + id, o); await putJ(env, "pend_" + uid, o); await env.SITE.delete("st_" + uid);
  const t = totals(cart), sum = t.total + (o.deliv ? DELIV : 0);
  if (!CFG.KASPI_URL) return send(env, uid, cartText(cart, o.deliv) + `\n\n1️⃣ Kaspi-ге <b>${fmt(sum)}</b> аударыңыз:\n📱 <code>${esc(CFG.KASPI_PHONE || "")}</code>${CFG.KASPI_NAME ? " (" + esc(CFG.KASPI_NAME) + ")" : ""}\n2️⃣ Чекті осы чатқа жіберіңіз`);
  return send(env, uid, cartText(cart, o.deliv) + `\n\n1️⃣ Kaspi арқылы <b>${fmt(sum)}</b> төлеңіз\n2️⃣ Чекті осы чатқа жіберіңіз`,
    ik([[{ text: `💳 Kaspi — ${fmt(sum)}`, url: CFG.KASPI_URL }]]));
}

export default {
  async fetch(req, env0) {
    const url = new URL(req.url), base = url.origin;
    const env = { ...env0, BOT_TOKEN: (await env0.SITE.get("_bot_token")) || "" };
    CFG = JSON.parse((await env0.SITE.get("_config")) || "{}");
    CAT = {}; for (const p of CFG.products || []) CAT[p.id] = { n: p.name, p: Number(p.price), sz: p.sizes || [], pair: p.pairs || [], why: p.why || "", d: p.desc || "", img: p.img };
    DELIV = Number(CFG.DELIVERY ?? 1000); DISC_FROM = Number(CFG.DISCOUNT_FROM ?? 3); DISC = Number(CFG.DISCOUNT_PERCENT ?? 10) / 100;
    if (url.pathname === "/tg" && req.method === "POST") {
      if (req.headers.get("x-telegram-bot-api-secret-token") !== (await env0.SITE.get("_secret"))) return new Response("no", { status: 403 });
      try { await onUpdate(env, await req.json(), base); } catch (e) { console.log(e.stack || e); }
      return new Response("ok");
    }
    if (url.pathname.startsWith("/img/")) {
      const b = await env.SITE.get(url.pathname.slice(1), "arrayBuffer");
      const ext = url.pathname.split(".").pop().toLowerCase(), ct = { png: "image/png", webp: "image/webp" }[ext] || "image/jpeg";
      return b ? new Response(b, { headers: { "content-type": ct, "cache-control": "public, max-age=3600" } }) : new Response("404", { status: 404 });
    }
    if (url.pathname === "/setup") {
      const page = (m) => new Response(`<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width"><body style="font:20px system-ui;padding:24px">${m}</body>`, { headers: { "content-type": "text/html; charset=utf-8" } });
      if (env.BOT_TOKEN) return page("✅ Токен бұрын қойылған.");
      if (req.method === "POST") {
        const tok = String((await req.formData()).get("token") || "").trim();
        const me = await (await fetch(`https://api.telegram.org/bot${tok}/getMe`)).json().catch(() => ({}));
        if (!me.ok) return page("❌ Токен қате.<br><a href=/setup>Қайта</a>");
        const sec = crypto.randomUUID().replace(/-/g, "");
        const r = await (await fetch(`https://api.telegram.org/bot${tok}/setWebhook`, { method: "POST", headers: { "content-type": "application/json" },
          body: JSON.stringify({ url: `${base}/tg`, secret_token: sec, allowed_updates: ["message", "callback_query"] }) })).json();
        if (!r.ok) return page("⏳ Бот жаңа ғана жасалды, Telegram оны әлі таппай тұр. 2–3 минуттан кейін токенді қайта қойып көріңіз.<br><br><a href=/setup>Қайта көру</a>");
        await env.SITE.put("_bot_token", tok); await env.SITE.put("_secret", sec);
        return page(`✅ Бот қосылды: @${me.result.username}`);
      }
      return page(`<b>Дүкен ботының токенін қойыңыз</b><br><small>BotFather берген токен. Чатқа жазбаңыз — тек осында.</small><br><br><form method=post><input name=token placeholder="123456:AA..." autocomplete=off style="width:100%;font-size:18px;padding:12px;border:2px solid #1d1d1f;border-radius:12px"><br><br><button style="width:100%;font-size:20px;padding:14px;background:#1d1d1f;color:#fff;border:0;border-radius:12px">Сақтау</button></form>`);
    }
    return new Response("shop bot");
  },
};
