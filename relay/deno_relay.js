/**
 * Free serverless Telegram Bot API & webhook relay for Equipage Studio (Deno Deploy).
 * Deploy entrypoint: relay/deno_relay.js
 * Required Deno Deploy environment variable:
 *   TELEGRAM_BOT_TOKEN - authorizes outbound /bot<token>/* requests strictly for this bot
 * Optional environment variable:
 *   WEBHOOK_TARGET_URL - defaults to https://equipage-studio.ru/api/telegram/webhook/
 */

const TELEGRAM_API_ORIGIN = "https://api.telegram.org";
const DEFAULT_WEBHOOK_TARGET = "https://equipage-studio.ru/api/telegram/webhook/";

function safeTimingEqual(a, b) {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) {
    diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  }
  return diff === 0;
}

Deno.serve(async (req) => {
  const url = new URL(req.url);
  const path = url.pathname;

  if (path === "/" || path === "/health") {
    return Response.json({ ok: true, service: "equipage-telegram-relay" });
  }

  // 1. Incoming Telegram webhook proxy -> Django on equipage-studio.ru
  if (path === "/webhook" || path === "/webhook/") {
    if (req.method !== "POST") {
      return new Response("Method Not Allowed", { status: 405 });
    }
    const target = (Deno.env.get("WEBHOOK_TARGET_URL") || DEFAULT_WEBHOOK_TARGET).trim();
    const secretHeader = req.headers.get("x-telegram-bot-api-secret-token") || "";
    const contentType = req.headers.get("content-type") || "application/json";
    const body = await req.arrayBuffer();

    const upstream = await fetch(target, {
      method: "POST",
      headers: {
        "content-type": contentType,
        ...(secretHeader ? { "x-telegram-bot-api-secret-token": secretHeader } : {}),
      },
      body,
    });

    return new Response(upstream.body, {
      status: upstream.status,
      headers: {
        "content-type": upstream.headers.get("content-type") || "application/json",
      },
    });
  }

  // 2. Outbound Telegram Bot API proxy -> https://api.telegram.org/bot<token>/<method>
  if (path.startsWith("/bot")) {
    const allowedToken = (Deno.env.get("TELEGRAM_BOT_TOKEN") || "").trim();
    if (!allowedToken) {
      return Response.json(
        { ok: false, description: "TELEGRAM_BOT_TOKEN is not set in relay env" },
        { status: 503 },
      );
    }

    const slashIdx = path.indexOf("/", 4);
    const reqToken = slashIdx > 4 ? path.slice(4, slashIdx) : "";
    if (!reqToken || !safeTimingEqual(reqToken, allowedToken)) {
      return Response.json({ ok: false, description: "Forbidden bot token" }, { status: 403 });
    }

    const targetUrl = `${TELEGRAM_API_ORIGIN}${path}${url.search}`;
    const headers = new Headers();
    const ct = req.headers.get("content-type");
    if (ct) headers.set("content-type", ct);

    const init = { method: req.method, headers };
    if (req.method !== "GET" && req.method !== "HEAD") {
      init.body = await req.arrayBuffer();
    }

    const upstream = await fetch(targetUrl, init);
    return new Response(upstream.body, {
      status: upstream.status,
      headers: {
        "content-type": upstream.headers.get("content-type") || "application/json",
      },
    });
  }

  return new Response("Not Found", { status: 404 });
});
