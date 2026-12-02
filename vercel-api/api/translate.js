/* Alo Đài — Vercel Serverless Translation API (pinned to Tokyo hnd1, 6 directions: vi <-> zh-TW <-> en) */
"use strict";

const ALLOWED_LANGS = new Set(["vi", "zh", "en"]);
const MAX_CHARS = 500;
const RETRYABLE_STATUSES = new Set([429, 500, 502, 503, 504]);

const LANG_NAMES = {
  vi: "Vietnamese (natural, polite everyday Vietnamese)",
  zh: "Taiwanese Traditional Chinese (繁體中文, natural spoken Taiwan Mandarin)",
  en: "English (natural, clear everyday English)",
};

function isAllowedOrigin(origin) {
  if (!origin) return true;
  if (origin === "https://tuanvu219.github.io") return true;
  return /^http:\/\/(?:localhost|127\.0\.0\.1)(?::\d+)?$/.test(origin);
}

function setCorsHeaders(req, res) {
  const origin = req.headers.origin || "";
  res.setHeader("Vary", "Origin");
  res.setHeader("Access-Control-Allow-Methods", "POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type");
  if (origin && isAllowedOrigin(origin)) {
    res.setHeader("Access-Control-Allow-Origin", origin);
  }
}

function parseBody(req) {
  if (req.body && typeof req.body === "object") return req.body;
  if (typeof req.body === "string") {
    try {
      return JSON.parse(req.body);
    } catch {
      return null;
    }
  }
  return null;
}

function resolveLangs(body) {
  let sourceLang = body && typeof body.sourceLang === "string" ? body.sourceLang.trim().toLowerCase() : "";
  let targetLang = body && typeof body.targetLang === "string" ? body.targetLang.trim().toLowerCase() : "";

  if ((!ALLOWED_LANGS.has(sourceLang) || !ALLOWED_LANGS.has(targetLang)) && typeof body.direction === "string") {
    const parts = body.direction.trim().toLowerCase().split("-");
    if (parts.length === 2) {
      sourceLang = parts[0];
      targetLang = parts[1];
    }
  }

  if (!ALLOWED_LANGS.has(sourceLang) || !ALLOWED_LANGS.has(targetLang) || sourceLang === targetLang) {
    return null;
  }
  return { sourceLang, targetLang };
}

const VI_DOCBOI_DISALLOWED_RE =
  /[^a-zA-ZÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚĂĐĨŨƠàáâãèéêìíòóôõùúăđĩũơƯĂẠẢẤẦẨẪẬẮẰẲẴẶẸẺẼỀỀỂưăạảấầẩẫậắằẳẵặẹẻẽềềểỄỆỈỊỌỎỐỒỔỖỘỚỜỞỠỢỤỦỨỪễệỉịọỏốồổỗộớờởỡợụủứừỬỮỰỲỴÝỶỸửữựỳỵýỷỹ0-9\s.,!?;:\-–()'"/]/g;

function sanitizeDocBoi(text) {
  return String(text || "")
    .normalize("NFC")
    .replace(VI_DOCBOI_DISALLOWED_RE, "")
    .replace(/\s{2,}/g, " ")
    .trim();
}

function buildSystemInstruction(sourceLang, targetLang) {
  return [
    "You are Alo Đài, an expert translator for Vietnamese people living, studying, and traveling in Taiwan.",
    `Translate the user's text from ${LANG_NAMES[sourceLang]} into ${LANG_NAMES[targetLang]}.`,
    "STRICT TAIWAN RULES (mandatory whenever Traditional Chinese appears):",
    "- Use 100% Traditional Chinese (繁體中文) and natural Taiwanese everyday spoken phrasing.",
    "- NEVER use Mainland China terms. Always use Taiwan terms: 馬鈴薯 (not 土豆), 公車 (not 公交車), 捷運 (not 地鐵), 計程車 (not 出租車), 外送 (not 外賣), 外帶 (not 打包 for takeout), 高麗菜 (not 捲心菜/包菜), 番茄 (not 西紅柿), 冬粉 (not 粉絲), 店員 (not 服務員), 機車 (not 摩托車), 鳳梨 (not 菠蘿), 優格 (not 酸奶).",
    "Return ONLY valid JSON with these exact 5 string keys: translated, pinyin, ipa, docBoi, note.",
    "- translated: the natural translation.",
    "- pinyin: Hanyu Pinyin with tone marks if targetLang is 'zh' (or pinyin of source if sourceLang is 'zh'), otherwise empty string ''.",
    "- ipa: IPA pronunciation enclosed in /.../ ONLY when targetLang is 'en', otherwise empty string ''.",
    "- docBoi: ONLY when targetLang is 'zh' (otherwise ''). STRICT RULES: use ONLY standard Vietnamese alphabet letters with Vietnamese tone marks, spaces, and basic punctuation/hyphens. ABSOLUTELY NO English letters like w, f, j, z and NO Thai, Chinese, or other foreign scripts. Transcribe close to natural Vietnamese pronunciation of Taiwan Mandarin (examples: wǒ -> uổ, nǎichá -> nải chá, dōngfěn -> tung phẩn, wàidài -> oai tai, xièxie -> xia xịa, gōngchē -> cung chơ, zhēnzhū -> chân chu).",
    "- note: a concise, natural 1-sentence cultural or vocabulary tip written 100% in natural Vietnamese if genuinely helpful (otherwise ''). When citing a Taiwanese term, write ONLY the Traditional Chinese word with Pinyin in parentheses like 外帶 (wàidài); NEVER invent odd phonetic glosses or fake translations like 'ngoài đà'.",
  ].join("\n");
}

function extractJsonObject(rawText) {
  const trimmed = String(rawText || "").trim();
  if (!trimmed) return null;
  try {
    return JSON.parse(trimmed);
  } catch {}
  const cleaned = trimmed.replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/i, "").trim();
  try {
    return JSON.parse(cleaned);
  } catch {}
  const start = cleaned.indexOf("{");
  const end = cleaned.lastIndexOf("}");
  if (start >= 0 && end > start) {
    try {
      return JSON.parse(cleaned.slice(start, end + 1));
    } catch {}
  }
  return null;
}

async function callGeminiModel({ apiKey, model, text, sourceLang, targetLang }) {
  const endpoint = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent?key=${encodeURIComponent(apiKey)}`;

  const generationConfig = {
    temperature: 0.2,
    responseMimeType: "application/json",
  };
  if (model.startsWith("gemini-2.5")) {
    generationConfig.thinkingConfig = { thinkingBudget: 0 };
  }

  const payload = {
    systemInstruction: {
      parts: [{ text: buildSystemInstruction(sourceLang, targetLang) }],
    },
    contents: [
      {
        role: "user",
        parts: [{ text }],
      },
    ],
    generationConfig,
  };

  const resp = await fetch(endpoint, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!resp.ok) {
    let detail = "";
    try {
      const errJson = await resp.json();
      detail = (errJson && errJson.error && errJson.error.message) || JSON.stringify(errJson);
    } catch {
      detail = await resp.text().catch(() => "");
    }
    return { ok: false, status: resp.status, detail: String(detail).slice(0, 300) };
  }

  const data = await resp.json();
  const candidateText =
    data &&
    data.candidates &&
    data.candidates[0] &&
    data.candidates[0].content &&
    data.candidates[0].content.parts &&
    data.candidates[0].content.parts.map((p) => p.text || "").join("");

  const parsed = extractJsonObject(candidateText);
  if (!parsed || !String(parsed.translated || "").trim()) {
    return { ok: false, status: 502, detail: "Invalid JSON translation output from model" };
  }

  return {
    ok: true,
    result: {
      translated: String(parsed.translated || "").trim(),
      pinyin: String(parsed.pinyin || "").trim(),
      ipa: String(parsed.ipa || "").trim(),
      docBoi: targetLang === "zh" ? sanitizeDocBoi(parsed.docBoi) : "",
      note: String(parsed.note || "").trim(),
    },
  };
}

module.exports = async function handler(req, res) {
  setCorsHeaders(req, res);

  const origin = req.headers.origin || "";
  if (origin && !isAllowedOrigin(origin)) {
    return res.status(403).json({ error: "Origin not allowed" });
  }

  if (req.method === "OPTIONS") {
    return res.status(204).end();
  }

  if (req.method !== "POST") {
    return res.status(405).json({ error: "Method not allowed" });
  }

  const region = process.env.VERCEL_REGION || "unknown";
  const apiKey = process.env.GEMINI_API_KEY;
  if (!apiKey) {
    return res.status(502).json({
      error: "Upstream AI error",
      status: 500,
      region,
      detail: "GEMINI_API_KEY is not configured",
    });
  }

  const body = parseBody(req);
  if (!body) {
    return res.status(400).json({ error: "Invalid JSON body" });
  }

  const text = typeof body.text === "string" ? body.text.trim() : "";
  if (!text || text.length > MAX_CHARS) {
    return res.status(400).json({ error: `Text must be between 1 and ${MAX_CHARS} characters` });
  }

  const langs = resolveLangs(body);
  if (!langs) {
    return res.status(400).json({ error: "Invalid sourceLang/targetLang (allowed: vi, zh, en)" });
  }

  const models = process.env.GEMINI_MODEL
    ? [process.env.GEMINI_MODEL]
    : ["gemini-2.5-flash", "gemini-3.5-flash-lite"];

  let lastError = { status: 502, detail: "No models attempted" };

  for (let i = 0; i < models.length; i += 1) {
    const model = models[i];
    try {
      const attempt = await callGeminiModel({
        apiKey,
        model,
        text,
        sourceLang: langs.sourceLang,
        targetLang: langs.targetLang,
      });

      if (attempt.ok) {
        return res.status(200).json({
          ...attempt.result,
          sourceLang: langs.sourceLang,
          targetLang: langs.targetLang,
          engine: "ai",
          model,
          region,
        });
      }

      lastError = { status: attempt.status, detail: attempt.detail };
      if (!RETRYABLE_STATUSES.has(attempt.status) && attempt.status !== 404) {
        break;
      }
    } catch (err) {
      lastError = { status: 502, detail: String((err && err.message) || err).slice(0, 300) };
    }
  }

  return res.status(502).json({
    error: "Upstream AI error",
    status: lastError.status,
    region,
    detail: lastError.detail,
  });
};
