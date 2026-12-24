/**
 * Free serverless Telegram Bot API & webhook relay for Equipage Studio (Render Web Service).
 * Zero external dependencies (Node >= 20 built-in http, crypto, fetch).
 *
 * Environment variables:
 *   PORT               - bound HTTP port (Render sets 10000 by default)
 *   TELEGRAM_BOT_TOKEN - required; restricts /bot<token>/* requests strictly to this bot
 *   WEBHOOK_TARGET_URL - optional; defaults to https://equipage-studio.ru/api/telegram/webhook/
 */

import http from "node:http";
import crypto from "node:crypto";

const PORT = Number(process.env.PORT || 10000);
const TELEGRAM_API_ORIGIN = "https://api.telegram.org";
const DEFAULT_WEBHOOK_TARGET = "https://equipage-studio.ru/api/telegram/webhook/";
const MAX_BODY_BYTES = 20 * 1024 * 1024;

function safeTimingEqual(a, b) {
  const bufA = Buffer.from(String(a || ""), "utf8");
  const bufB = Buffer.from(String(b || ""), "utf8");
  if (bufA.length !== bufB.length || bufA.length === 0) {
    return false;
  }
  return crypto.timingSafeEqual(bufA, bufB);
}

function readRawBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let total = 0;
    req.on("data", (chunk) => {
      total += chunk.length;
      if (total > MAX_BODY_BYTES) {
        reject(new Error("Payload Too Large"));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on("end", () => resolve(Buffer.concat(chunks)));
    req.on("error", reject);
  });
}

function sendJson(res, status, data) {
  const body = JSON.stringify(data);
  res.writeHead(status, {
    "content-type": "application/json; charset=utf-8",
    "content-length": Buffer.byteLength(body),
  });
  res.end(body);
}

async function forwardUpstream(res, targetUrl, method, headers, bodyBuffer) {
  const init = { method, headers };
  if (method !== "GET" && method !== "HEAD" && bodyBuffer && bodyBuffer.length > 0) {
    init.body = bodyBuffer;
  }
  const upstream = await fetch(targetUrl, init);
  const resBuf = Buffer.from(await upstream.arrayBuffer());
  res.writeHead(upstream.status, {
    "content-type": upstream.headers.get("content-type") || "application/json; charset=utf-8",
    "content-length": resBuf.length,
  });
  res.end(resBuf);
}

const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url || "/", `http://${req.headers.host || "localhost"}`);
    const path = url.pathname;

    if (path === "/" || path === "/health") {
      sendJson(res, 200, { ok: true, service: "equipage-telegram-relay" });
      return;
    }

    // 1. Incoming Telegram webhook proxy -> Django on equipage-studio.ru
    if (path === "/webhook" || path === "/webhook/") {
      if (req.method !== "POST") {
        sendJson(res, 405, { ok: false, error: "Method Not Allowed" });
        return;
      }
      const target = (process.env.WEBHOOK_TARGET_URL || DEFAULT_WEBHOOK_TARGET).trim();
      const body = await readRawBody(req);
      const headers = {
        "content-type": req.headers["content-type"] || "application/json",
      };
      const tgSecret = req.headers["x-telegram-bot-api-secret-token"];
      if (typeof tgSecret === "string" && tgSecret) {
        headers["x-telegram-bot-api-secret-token"] = tgSecret;
      }
      await forwardUpstream(res, target, "POST", headers, body);
      return;
    }

    // 2. Outbound Telegram Bot API proxy -> https://api.telegram.org/bot<token>/<method>
    if (path.startsWith("/bot")) {
      const allowedToken = (process.env.TELEGRAM_BOT_TOKEN || "").trim();
      if (!allowedToken) {
        sendJson(res, 503, { ok: false, description: "TELEGRAM_BOT_TOKEN is not set in relay env" });
        return;
      }

      const slashIdx = path.indexOf("/", 4);
      const reqToken = slashIdx > 4 ? path.slice(4, slashIdx) : "";
      if (!reqToken || !safeTimingEqual(reqToken, allowedToken)) {
        sendJson(res, 403, { ok: false, description: "Forbidden bot token" });
        return;
      }

      const targetUrl = `${TELEGRAM_API_ORIGIN}${path}${url.search}`;
      const headers = {};
      if (typeof req.headers["content-type"] === "string" && req.headers["content-type"]) {
        headers["content-type"] = req.headers["content-type"];
      }
      const body = req.method !== "GET" && req.method !== "HEAD" ? await readRawBody(req) : null;
      await forwardUpstream(res, targetUrl, req.method || "POST", headers, body);
      return;
    }

    sendJson(res, 404, { ok: false, error: "Not Found" });
  } catch (err) {
    console.error("Relay error:", err);
    if (!res.headersSent) {
      sendJson(res, 502, { ok: false, error: "Upstream relay failure" });
    }
  }
});

server.listen(PORT, "0.0.0.0", () => {
  console.log(`Equipage Telegram relay listening on 0.0.0.0:${PORT}`);
});
