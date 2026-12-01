/* Alo Đài — NTNU Taipei 7-Day Weather (Open-Meteo CC BY 4.0, inline pastel SVG icons, 60-min localStorage cache) */
(function () {
  "use strict";

  const DEFAULT_LOCATION = { name: "Đài Bắc · NTNU", lat: 25.0261, lon: 121.5275 };
  function buildWeatherUrl(loc) {
    const target = loc && Number.isFinite(Number(loc.lat)) && Number.isFinite(Number(loc.lon))
      ? loc
      : DEFAULT_LOCATION;
    return `https://api.open-meteo.com/v1/forecast?latitude=${encodeURIComponent(target.lat)}&longitude=${encodeURIComponent(target.lon)}&current=temperature_2m,weather_code,is_day&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max&timezone=auto&forecast_days=7`;
  }
  const WEATHER_URL = buildWeatherUrl(DEFAULT_LOCATION);
  const CACHE_KEY = "alodai_weather_ntnu_v1";
  const CACHE_TTL_MS = 60 * 60 * 1000; // 60 minutes

  // Flat, rounded 2-3 pastel-color inline SVGs matching Alo Đài palette
  // (#FFF8F5 bg, #7B61A8 taro, #F6B93B sun, #5B9BD5 rain, #A4B0BE cloud, #7C8B9C storm)
  const WEATHER_ICONS = {
    sun: `<svg class="w-ic" viewBox="0 0 40 40" aria-hidden="true">
      <circle cx="20" cy="20" r="8.5" fill="#F6B93B"/>
      <g stroke="#F6B93B" stroke-width="2.8" stroke-linecap="round">
        <line x1="20" y1="5" x2="20" y2="8.5"/>
        <line x1="20" y1="31.5" x2="20" y2="35"/>
        <line x1="5" y1="20" x2="8.5" y2="20"/>
        <line x1="31.5" y1="20" x2="35" y2="20"/>
        <line x1="9.4" y1="9.4" x2="11.9" y2="11.9"/>
        <line x1="28.1" y1="28.1" x2="30.6" y2="30.6"/>
        <line x1="30.6" y1="9.4" x2="28.1" y2="11.9"/>
        <line x1="11.9" y1="28.1" x2="9.4" y2="30.6"/>
      </g>
    </svg>`,
    "partly-cloudy": `<svg class="w-ic" viewBox="0 0 40 40" aria-hidden="true">
      <circle cx="16" cy="15" r="6.5" fill="#F6B93B"/>
      <g stroke="#F6B93B" stroke-width="2.2" stroke-linecap="round">
        <line x1="16" y1="5" x2="16" y2="7"/>
        <line x1="7" y1="15" x2="5" y2="15"/>
        <line x1="9.2" y1="8.2" x2="10.8" y2="9.8"/>
        <line x1="22.8" y1="8.2" x2="21.2" y2="9.8"/>
      </g>
      <path d="M14 29h15.5a5.5 5.5 0 0 0 .8-10.9A7.2 7.2 0 0 0 16.5 16a5.8 5.8 0 0 0-2.5 13Z" fill="#FFFFFF" stroke="#A4B0BE" stroke-width="2.2" stroke-linejoin="round"/>
    </svg>`,
    moon: `<svg class="w-ic" viewBox="0 0 40 40" aria-hidden="true">
      <path d="M25.5 28.2A10.5 10.5 0 0 1 15.8 11a10.5 10.5 0 1 0 13.7 13.7 10.4 10.4 0 0 1-4 3.5Z" fill="#F7D774" stroke="#E6B84C" stroke-width="1.6" stroke-linejoin="round"/>
      <circle cx="28.5" cy="12" r="1.5" fill="#7B61A8" opacity="0.65"/>
      <circle cx="32" cy="17.5" r="1.1" fill="#F6B93B"/>
    </svg>`,
    "partly-cloudy-night": `<svg class="w-ic" viewBox="0 0 40 40" aria-hidden="true">
      <path d="M19.5 19.2a6.6 6.6 0 0 1-5.8-9.8 6.8 6.8 0 1 0 8.8 8.7 6.5 6.5 0 0 1-3 1.1Z" fill="#F7D774" stroke="#E6B84C" stroke-width="1.4" stroke-linejoin="round"/>
      <circle cx="26.5" cy="10.5" r="1.2" fill="#7B61A8" opacity="0.6"/>
      <path d="M14 29.5h15.5a5.5 5.5 0 0 0 .8-10.9A7.2 7.2 0 0 0 16.5 16.5a5.8 5.8 0 0 0-2.5 13Z" fill="#FFFFFF" stroke="#A4B0BE" stroke-width="2.2" stroke-linejoin="round"/>
    </svg>`,
    cloudy: `<svg class="w-ic" viewBox="0 0 40 40" aria-hidden="true">
      <path d="M12 22h14a4.5 4.5 0 0 0 .6-8.9A6 6 0 0 0 15 11.5a4.8 4.8 0 0 0-3 10.5Z" fill="#DCE4EC"/>
      <path d="M11 30h17.5a5.5 5.5 0 0 0 .8-10.9A7.4 7.4 0 0 0 15 17a5.8 5.8 0 0 0-4 13Z" fill="#A4B0BE"/>
    </svg>`,
    fog: `<svg class="w-ic" viewBox="0 0 40 40" aria-hidden="true">
      <path d="M11 23h17a5 5 0 0 0 .8-9.9A6.8 6.8 0 0 0 15.5 11a5.3 5.3 0 0 0-4.5 12Z" fill="#A4B0BE"/>
      <g stroke="#7B61A8" stroke-width="2.4" stroke-linecap="round" opacity="0.65">
        <line x1="9" y1="27.5" x2="28" y2="27.5"/>
        <line x1="12" y1="31.5" x2="31" y2="31.5"/>
        <line x1="10" y1="35.5" x2="25" y2="35.5"/>
      </g>
    </svg>`,
    drizzle: `<svg class="w-ic" viewBox="0 0 40 40" aria-hidden="true">
      <path d="M11 23h17.5a5.2 5.2 0 0 0 .7-10.3A7 7 0 0 0 15.5 10.5a5.5 5.5 0 0 0-4.5 12.5Z" fill="#A4B0BE"/>
      <g fill="#5B9BD5">
        <circle cx="14" cy="28.5" r="2"/>
        <circle cx="20.5" cy="31" r="2"/>
        <circle cx="26.5" cy="28.5" r="2"/>
      </g>
    </svg>`,
    rain: `<svg class="w-ic" viewBox="0 0 40 40" aria-hidden="true">
      <path d="M11 22.5h17.5a5.2 5.2 0 0 0 .7-10.3A7 7 0 0 0 15.5 10a5.5 5.5 0 0 0-4.5 12.5Z" fill="#A4B0BE"/>
      <g stroke="#5B9BD5" stroke-width="2.6" stroke-linecap="round">
        <line x1="14.5" y1="26.5" x2="12.5" y2="32.5"/>
        <line x1="21" y1="26.5" x2="19" y2="32.5"/>
        <line x1="27.5" y1="26.5" x2="25.5" y2="32.5"/>
      </g>
    </svg>`,
    "heavy-rain": `<svg class="w-ic" viewBox="0 0 40 40" aria-hidden="true">
      <path d="M10.5 22h18a5.2 5.2 0 0 0 .8-10.3A7.2 7.2 0 0 0 15.2 9.5a5.6 5.6 0 0 0-4.7 12.5Z" fill="#7C8B9C"/>
      <g stroke="#5B9BD5" stroke-width="2.6" stroke-linecap="round">
        <line x1="12.5" y1="25.5" x2="10" y2="33"/>
        <line x1="18" y1="25.5" x2="15.5" y2="33"/>
        <line x1="23.5" y1="25.5" x2="21" y2="33"/>
        <line x1="29" y1="25.5" x2="26.5" y2="33"/>
      </g>
    </svg>`,
    thunder: `<svg class="w-ic" viewBox="0 0 40 40" aria-hidden="true">
      <path d="M10.5 21.5h18a5 5 0 0 0 .8-9.9A7 7 0 0 0 15.2 9.5a5.4 5.4 0 0 0-4.7 12Z" fill="#7C8B9C"/>
      <polygon points="21,21 15.5,29 20,29 18,36 25.5,26.5 20.8,26.5" fill="#F6B93B"/>
      <g stroke="#5B9BD5" stroke-width="2.3" stroke-linecap="round">
        <line x1="12" y1="25.5" x2="10.5" y2="31"/>
        <line x1="28.5" y1="25.5" x2="27" y2="31"/>
      </g>
    </svg>`,
    snow: `<svg class="w-ic" viewBox="0 0 40 40" aria-hidden="true">
      <path d="M11 22.5h17.5a5.2 5.2 0 0 0 .7-10.3A7 7 0 0 0 15.5 10a5.5 5.5 0 0 0-4.5 12.5Z" fill="#A4B0BE"/>
      <g stroke="#5B9BD5" stroke-width="2.1" stroke-linecap="round">
        <line x1="14" y1="26.5" x2="14" y2="32.5"/>
        <line x1="11.4" y1="29.5" x2="16.6" y2="29.5"/>
        <line x1="25" y1="26.5" x2="25" y2="32.5"/>
        <line x1="22.4" y1="29.5" x2="27.6" y2="29.5"/>
      </g>
    </svg>`,
  };

  const DROPLET_ICON = `<svg class="w-drop-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.69l5.66 5.66a8 8 0 1 1-11.31 0z" fill="#5B9BD5"/></svg>`;

  const RAIN_CODES = new Set([51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99]);

  function mapWmoCode(code, isDay) {
    const c = Number(code);
    const night = isDay === 0 || isDay === false;
    if (c === 0) {
      return night
        ? { key: "moon", label: "Trời quang", svg: WEATHER_ICONS.moon }
        : { key: "sun", label: "Nắng đẹp", svg: WEATHER_ICONS.sun };
    }
    if (c === 1) {
      return night
        ? { key: "partly-cloudy-night", label: "Ít mây", svg: WEATHER_ICONS["partly-cloudy-night"] }
        : { key: "partly-cloudy", label: "Nắng nhẹ", svg: WEATHER_ICONS["partly-cloudy"] };
    }
    if (c === 2) {
      return night
        ? { key: "partly-cloudy-night", label: "Ít mây", svg: WEATHER_ICONS["partly-cloudy-night"] }
        : { key: "partly-cloudy", label: "Ít mây", svg: WEATHER_ICONS["partly-cloudy"] };
    }
    if (c === 3) return { key: "cloudy", label: "Nhiều mây", svg: WEATHER_ICONS.cloudy };
    if (c === 45 || c === 48) return { key: "fog", label: "Sương mù", svg: WEATHER_ICONS.fog };
    if (c === 51 || c === 53 || c === 55 || c === 56 || c === 57) {
      return { key: "drizzle", label: "Mưa phùn", svg: WEATHER_ICONS.drizzle };
    }
    if (c === 61 || c === 63 || c === 80 || c === 81) {
      return { key: "rain", label: "Mưa rào", svg: WEATHER_ICONS.rain };
    }
    if (c === 65 || c === 82) {
      return { key: "heavy-rain", label: "Mưa to", svg: WEATHER_ICONS["heavy-rain"] };
    }
    if (c === 95 || c === 96 || c === 99) {
      return { key: "thunder", label: "Dông / Sấm sét", svg: WEATHER_ICONS.thunder };
    }
    if ((c >= 71 && c <= 77) || c === 85 || c === 86) {
      return { key: "snow", label: "Mưa lạnh / Tuyết", svg: WEATHER_ICONS.snow };
    }
    return { key: "cloudy", label: "Nhiều mây", svg: WEATHER_ICONS.cloudy };
  }

  function getWeatherAdvice(code, minTemp, maxTemp, precipProb, curTemp) {
    const c = Number(code);
    const rainPct = Number(precipProb || 0);
    const hasCur = curTemp !== undefined && curTemp !== null && Number.isFinite(Number(curTemp));
    const cur = hasCur ? Number(curTemp) : null;
    const minT = Number.isFinite(Number(minTemp)) ? Number(minTemp) : null;
    const maxT = Number.isFinite(Number(maxTemp)) ? Number(maxTemp) : null;

    if (rainPct >= 50 || RAIN_CODES.has(c)) {
      return "Nhớ mang ô nhé";
    }
    // Only warn "Trời lạnh" when current temp is actually chilly (<=18) or daytime max is cool (<=20)
    if ((cur !== null && cur <= 18) || (maxT !== null && maxT <= 20)) {
      return "Trời lạnh, nhớ mặc áo ấm";
    }
    // Warm daytime now (>=22) but chilly night (<=16): practical light jacket reminder
    if (cur !== null && cur >= 22 && minT !== null && minT <= 16) {
      return `Ngày ấm, tối se lạnh ${Math.round(minT)}°, mang áo khoác mỏng`;
    }
    // Fallback when curTemp isn't passed and minTemp <= 17
    if (cur === null && minT !== null && minT <= 17) {
      return "Trời lạnh, nhớ mặc áo ấm";
    }
    if ((cur !== null && cur >= 32) || (maxT !== null && maxT >= 32)) {
      return "Trời nắng, nhớ che nắng & uống nước";
    }
    return "Thời tiết dễ chịu";
  }

  function formatTimeHHMM(ts) {
    try {
      const d = new Date(ts);
      const hh = String(d.getHours()).padStart(2, "0");
      const mm = String(d.getMinutes()).padStart(2, "0");
      return `${hh}:${mm}`;
    } catch {
      return "--:--";
    }
  }

  function formatDayLabel(isoDate, idx) {
    const parts = String(isoDate || "").split("-");
    const ddmm = parts.length === 3 ? `${parts[2]}/${parts[1]}` : isoDate;
    if (idx === 0) return { title: "Hôm nay", date: ddmm };
    if (idx === 1) return { title: "Ngày mai", date: ddmm };
    try {
      const d = new Date(`${isoDate}T12:00:00+08:00`);
      const weekdays = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"];
      return { title: weekdays[d.getDay()] || ddmm, date: ddmm };
    } catch {
      return { title: ddmm, date: "" };
    }
  }

  function getActiveLocation() {
    if (window.ALODAI_WEATHER_LOCATIONS && window.ALODAI_WEATHER_LOCATIONS.getSavedLocation) {
      return window.ALODAI_WEATHER_LOCATIONS.getSavedLocation();
    }
    return Object.assign({}, DEFAULT_LOCATION);
  }

  function makeLocKey(loc) {
    const target = loc || DEFAULT_LOCATION;
    return `${Number(target.lat).toFixed(3)},${Number(target.lon).toFixed(3)}`;
  }

  function clearCache() {
    try {
      localStorage.removeItem(CACHE_KEY);
    } catch {}
  }

  function readCache(loc) {
    try {
      const raw = localStorage.getItem(CACHE_KEY);
      if (!raw) return null;
      const parsed = JSON.parse(raw);
      if (parsed && parsed.data && parsed.data.daily && Array.isArray(parsed.data.daily.time)) {
        const expectedKey = makeLocKey(loc || getActiveLocation());
        if (parsed.locKey && parsed.locKey !== expectedKey) {
          return null;
        }
        if (!parsed.locKey && expectedKey !== makeLocKey(DEFAULT_LOCATION)) {
          return null;
        }
        return parsed;
      }
      return null;
    } catch {
      return null;
    }
  }

  function writeCache(data, loc) {
    const target = loc || getActiveLocation();
    const entry = {
      fetchedAt: Date.now(),
      locKey: makeLocKey(target),
      location: { name: target.name, lat: target.lat, lon: target.lon },
      data,
    };
    try {
      localStorage.setItem(CACHE_KEY, JSON.stringify(entry));
    } catch {}
    return entry;
  }

  function normalizePayload(entry, stale) {
    const d = entry.data;
    const daily = d.daily || {};
    const times = daily.time || [];
    const days = times.slice(0, 7).map((iso, idx) => {
      const code = (daily.weather_code || [])[idx];
      const maxT = Math.round(Number((daily.temperature_2m_max || [])[idx]));
      const minT = Math.round(Number((daily.temperature_2m_min || [])[idx]));
      const rain = Math.round(Number((daily.precipitation_probability_max || [])[idx] || 0));
      const info = mapWmoCode(code);
      const lbl = formatDayLabel(iso, idx);
      return {
        iso,
        dayTitle: lbl.title,
        dateLabel: lbl.date,
        code,
        iconKey: info.key,
        label: info.label,
        svg: info.svg,
        minTemp: minT,
        maxTemp: maxT,
        precipProb: rain,
      };
    });

    const cur = d.current || {};
    const today = days[0] || {};
    const curCode = cur.weather_code != null ? cur.weather_code : today.code;
    const isDay = cur.is_day === 0 ? 0 : 1;
    const curInfo = mapWmoCode(curCode, isDay);
    const curTemp = cur.temperature_2m != null ? Math.round(Number(cur.temperature_2m)) : today.maxTemp;
    const advice = getWeatherAdvice(curCode, today.minTemp, today.maxTemp, today.precipProb, curTemp);

    return {
      ok: true,
      stale: Boolean(stale),
      fetchedAt: entry.fetchedAt,
      updatedTime: formatTimeHHMM(entry.fetchedAt),
      current: {
        temp: curTemp,
        code: curCode,
        iconKey: curInfo.key,
        label: curInfo.label,
        svg: curInfo.svg,
        minTemp: today.minTemp,
        maxTemp: today.maxTemp,
        precipProb: today.precipProb || 0,
        advice,
      },
      days,
    };
  }

  async function loadWeather(forceRefresh, customLoc) {
    const loc = customLoc || getActiveLocation();
    const cached = readCache(loc);
    if (!forceRefresh && cached && Date.now() - cached.fetchedAt < CACHE_TTL_MS) {
      const norm = normalizePayload(cached, false);
      norm.location = loc;
      return norm;
    }
    try {
      const resp = await fetch(buildWeatherUrl(loc), { cache: "no-store" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const json = await resp.json();
      if (!json || !json.daily || !Array.isArray(json.daily.time)) {
        throw new Error("Invalid Open-Meteo payload");
      }
      const saved = writeCache(json, loc);
      const norm = normalizePayload(saved, false);
      norm.location = loc;
      return norm;
    } catch {
      if (cached) {
        const norm = normalizePayload(cached, true);
        norm.location = loc;
        return norm;
      }
      return { ok: false, offline: true, location: loc };
    }
  }

  window.ALODAI_WEATHER = {
    WEATHER_URL,
    CACHE_KEY,
    CACHE_TTL_MS,
    DROPLET_ICON,
    buildWeatherUrl,
    getActiveLocation,
    clearCache,
    mapWmoCode,
    getWeatherAdvice,
    formatDayLabel,
    loadWeather,
  };
})();
