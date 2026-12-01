/* Alo Đài — Taiwan Weather Locations (offline presets + Open-Meteo Geocoding API + optional GPS) */
(function () {
  "use strict";

  const STORAGE_KEY = "alodai_weather_location";
  const GEOCODING_BASE = "https://geocoding-api.open-meteo.com/v1/search";

  const PRESET_LOCATIONS = [
    // Major universities in Taiwan
    {
      id: "tw-ntnu",
      name: "Đài Bắc · NTNU",
      sub: "ĐH Sư phạm Quốc gia Đài Loan (師大)",
      lat: 25.0261,
      lon: 121.5275,
      keywords: ["ntnu", "su pham", "sư phạm", "dai su", "đài sư", "dai bac", "đài bắc", "taipei", "師大", "台師大", "臺師大", "台灣師大", "臺灣師大"],
    },
    {
      id: "tw-ntu",
      name: "Đài Bắc · NTU",
      sub: "ĐH Quốc gia Đài Loan (台大)",
      lat: 25.0173,
      lon: 121.5398,
      keywords: ["ntu", "dai dai", "đài đại", "dai bac", "đài bắc", "taipei", "台大", "臺大", "台灣大學", "臺灣大學"],
    },
    {
      id: "tw-ntust",
      name: "Đài Bắc · NTUST",
      sub: "ĐH KHKT Quốc gia Đài Loan (台科大)",
      lat: 25.0137,
      lon: 121.5406,
      keywords: ["ntust", "dai khoa", "đài khoa", "taiwan tech", "dai bac", "đài bắc", "taipei", "台科大", "臺科大", "台灣科大"],
    },
    {
      id: "tw-nccu",
      name: "Đài Bắc · NCCU",
      sub: "ĐH Chính trị Quốc gia (政大)",
      lat: 24.9875,
      lon: 121.5761,
      keywords: ["nccu", "chinh dai", "chính đại", "chinh tri", "chính trị", "dai bac", "đài bắc", "taipei", "政大", "政治大學"],
    },
    {
      id: "tw-nthu",
      name: "Tân Trúc · NTHU",
      sub: "ĐH Thanh Hoa Quốc gia (清大)",
      lat: 24.7961,
      lon: 120.9967,
      keywords: ["nthu", "thanh hoa", "tan truc", "tân trúc", "hsinchu", "清大", "清華大學"],
    },
    {
      id: "tw-nycu",
      name: "Tân Trúc · NYCU",
      sub: "ĐH Dương Minh Giao Thông (陽明交大)",
      lat: 24.7868,
      lon: 120.9975,
      keywords: ["nycu", "nctu", "duong minh", "dương minh", "giao thong", "giao thông", "tan truc", "tân trúc", "hsinchu", "陽明交大", "交大", "陽明交通大學"],
    },
    {
      id: "tw-nchu",
      name: "Đài Trung · NCHU",
      sub: "ĐH Trung Hưng Quốc gia (中興)",
      lat: 24.1235,
      lon: 120.6753,
      keywords: ["nchu", "trung hung", "trung hưng", "dai trung", "đài trung", "taichung", "中興", "中興大學"],
    },
    {
      id: "tw-ncku",
      name: "Đài Nam · NCKU",
      sub: "ĐH Thành Công Quốc gia (成大)",
      lat: 22.9969,
      lon: 120.2194,
      keywords: ["ncku", "thanh cong", "thành công", "dai nam", "đài nam", "tainan", "成大", "成功大學"],
    },
    {
      id: "tw-nsysu",
      name: "Cao Hùng · NSYSU",
      sub: "ĐH Trung Sơn Quốc gia (中山)",
      lat: 22.6259,
      lon: 120.2659,
      keywords: ["nsysu", "trung son", "trung sơn", "cao hung", "cao hùng", "kaohsiung", "中山", "中山大學"],
    },

    // Major cities & counties in Taiwan
    {
      id: "tw-taipei",
      name: "Đài Bắc",
      sub: "Taipei · 台北",
      lat: 25.033,
      lon: 121.5654,
      keywords: ["đài bắc", "dai bac", "taipei", "台北", "臺北", "台北市", "臺北市"],
    },
    {
      id: "tw-new-taipei",
      name: "Tân Bắc",
      sub: "New Taipei · 新北",
      lat: 25.012,
      lon: 121.4657,
      keywords: ["tân bắc", "tan bac", "new taipei", "banqiao", "bản kiều", "ban kieu", "新北", "新北市", "板橋"],
    },
    {
      id: "tw-keelung",
      name: "Cơ Long",
      sub: "Keelung · 基隆",
      lat: 25.1276,
      lon: 121.7392,
      keywords: ["cơ long", "co long", "keelung", "基隆", "基隆市"],
    },
    {
      id: "tw-taoyuan",
      name: "Đào Viên",
      sub: "Taoyuan · 桃園",
      lat: 24.9936,
      lon: 121.301,
      keywords: ["đào viên", "dao vien", "taoyuan", "zhongli", "trung lịch", "trung lich", "桃園", "桃園市", "中壢"],
    },
    {
      id: "tw-hsinchu",
      name: "Tân Trúc",
      sub: "Hsinchu · 新竹",
      lat: 24.8138,
      lon: 120.9675,
      keywords: ["tân trúc", "tan truc", "hsinchu", "新竹", "新竹市", "新竹縣"],
    },
    {
      id: "tw-miaoli",
      name: "Miêu Lật",
      sub: "Miaoli · 苗栗",
      lat: 24.5602,
      lon: 120.8214,
      keywords: ["miêu lật", "mieu lat", "miaoli", "苗栗", "苗栗縣"],
    },
    {
      id: "tw-taichung",
      name: "Đài Trung",
      sub: "Taichung · 台中",
      lat: 24.1477,
      lon: 120.6736,
      keywords: ["đài trung", "dai trung", "taichung", "台中", "臺中", "台中市", "臺中市"],
    },
    {
      id: "tw-changhua",
      name: "Chương Hóa",
      sub: "Changhua · 彰化",
      lat: 24.0518,
      lon: 120.5161,
      keywords: ["chương hóa", "chuong hoa", "changhua", "彰化", "彰化縣"],
    },
    {
      id: "tw-nantou",
      name: "Nam Đầu",
      sub: "Nantou · 南投",
      lat: 23.961,
      lon: 120.9719,
      keywords: ["nam đầu", "nam dau", "nantou", "南投", "南投縣"],
    },
    {
      id: "tw-chiayi",
      name: "Gia Nghĩa",
      sub: "Chiayi · 嘉義",
      lat: 23.4801,
      lon: 120.4491,
      keywords: ["gia nghĩa", "gia nghia", "chiayi", "嘉義", "嘉義市", "嘉義縣"],
    },
    {
      id: "tw-tainan",
      name: "Đài Nam",
      sub: "Tainan · 台南",
      lat: 22.9999,
      lon: 120.2269,
      keywords: ["đài nam", "dai nam", "tainan", "台南", "臺南", "台南市", "臺南市"],
    },
    {
      id: "tw-kaohsiung",
      name: "Cao Hùng",
      sub: "Kaohsiung · 高雄",
      lat: 22.6273,
      lon: 120.3014,
      keywords: ["cao hùng", "cao hung", "kaohsiung", "高雄", "高雄市"],
    },
    {
      id: "tw-pingtung",
      name: "Bình Đông",
      sub: "Pingtung · 屏東",
      lat: 22.5519,
      lon: 120.5488,
      keywords: ["bình đông", "binh dong", "pingtung", "屏東", "屏東縣"],
    },
    {
      id: "tw-yilan",
      name: "Nghi Lan",
      sub: "Yilan · 宜蘭",
      lat: 24.7021,
      lon: 121.7378,
      keywords: ["nghi lan", "yilan", "宜蘭", "宜蘭縣"],
    },
    {
      id: "tw-hualien",
      name: "Hoa Liên",
      sub: "Hualien · 花蓮",
      lat: 23.9872,
      lon: 121.6015,
      keywords: ["hoa liên", "hoa lien", "hualien", "花蓮", "花蓮縣"],
    },
    {
      id: "tw-taitung",
      name: "Đài Đông",
      sub: "Taitung · 台東",
      lat: 22.7583,
      lon: 121.1444,
      keywords: ["đài đông", "dai dong", "taitung", "台東", "臺東", "台東縣", "臺東縣"],
    },
    {
      id: "tw-penghu",
      name: "Bành Hồ",
      sub: "Penghu · 澎湖",
      lat: 23.5712,
      lon: 119.5793,
      keywords: ["bành hồ", "banh ho", "penghu", "澎湖", "澎湖縣"],
    },
  ];

  const DEFAULT_LOCATION = {
    name: PRESET_LOCATIONS[0].name,
    lat: PRESET_LOCATIONS[0].lat,
    lon: PRESET_LOCATIONS[0].lon,
  };

  const QUICK_IDS = [
    "tw-ntnu",
    "tw-taipei",
    "tw-new-taipei",
    "tw-taoyuan",
    "tw-hsinchu",
    "tw-taichung",
    "tw-tainan",
    "tw-kaohsiung",
  ];

  function normalizeText(str) {
    return String(str || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .replace(/đ/g, "d")
      .replace(/Đ/g, "D")
      .toLowerCase()
      .trim();
  }

  function isValidLocation(loc) {
    return (
      loc &&
      typeof loc.name === "string" &&
      loc.name.trim().length > 0 &&
      Number.isFinite(Number(loc.lat)) &&
      Number.isFinite(Number(loc.lon))
    );
  }

  function getSavedLocation() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return Object.assign({}, DEFAULT_LOCATION);
      const parsed = JSON.parse(raw);
      if (isValidLocation(parsed)) {
        return {
          name: parsed.name.trim(),
          lat: Number(parsed.lat),
          lon: Number(parsed.lon),
        };
      }
    } catch {}
    return Object.assign({}, DEFAULT_LOCATION);
  }

  function saveLocation(loc) {
    if (!isValidLocation(loc)) return Object.assign({}, DEFAULT_LOCATION);
    const clean = {
      name: loc.name.trim(),
      lat: Number(loc.lat),
      lon: Number(loc.lon),
    };
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(clean));
    } catch {}
    return clean;
  }

  function getQuickLocations() {
    const byId = {};
    PRESET_LOCATIONS.forEach((loc) => {
      byId[loc.id] = loc;
    });
    return QUICK_IDS.map((id) => byId[id]).filter(Boolean);
  }

  function searchPresetLocations(query) {
    const raw = String(query || "").trim();
    if (!raw) return PRESET_LOCATIONS.slice();
    const nq = normalizeText(raw);
    const matches = PRESET_LOCATIONS.filter((loc) => {
      if (loc.name.includes(raw) || (loc.sub && loc.sub.includes(raw))) return true;
      if (normalizeText(loc.name).includes(nq) || normalizeText(loc.sub || "").includes(nq)) return true;
      return (loc.keywords || []).some((kw) => kw.includes(raw) || normalizeText(kw).includes(nq));
    });
    // Sort exact/prefix name matches first so typing "Đài Trung" puts Đài Trung above Đài Trung · NCHU
    matches.sort((a, b) => {
      const na = normalizeText(a.name);
      const nb = normalizeText(b.name);
      const aExact = na === nq ? 0 : na.startsWith(nq) ? 1 : 2;
      const bExact = nb === nq ? 0 : nb.startsWith(nq) ? 1 : 2;
      return aExact - bExact;
    });
    return matches;
  }

  function isSameCoord(a, b) {
    return Math.abs(Number(a.lat) - Number(b.lat)) < 0.03 && Math.abs(Number(a.lon) - Number(b.lon)) < 0.03;
  }

  function dedupeLocations(presets, remotes) {
    const out = presets.slice();
    (remotes || []).forEach((r) => {
      if (!isValidLocation(r)) return;
      if (!out.some((existing) => isSameCoord(existing, r))) {
        out.push(r);
      }
    });
    return out;
  }

  async function searchRemoteLocations(query, signal) {
    const raw = String(query || "").trim();
    if (raw.length < 2) return [];
    const url = `${GEOCODING_BASE}?name=${encodeURIComponent(raw)}&count=6&language=en&format=json`;
    try {
      const resp = await fetch(url, { signal, cache: "no-store" });
      if (!resp.ok) return [];
      const json = await resp.json();
      const rows = Array.isArray(json && json.results) ? json.results : [];
      return rows
        .filter((r) => r && r.name && Number.isFinite(Number(r.latitude)) && Number.isFinite(Number(r.longitude)))
        .map((r) => {
          const regionParts = [r.admin1, r.country].filter(Boolean);
          return {
            id: `geo-${r.id || `${r.latitude},${r.longitude}`}`,
            name: String(r.name).trim(),
            sub: regionParts.join(", ") || "Open-Meteo",
            lat: Number(r.latitude),
            lon: Number(r.longitude),
            remote: true,
          };
        });
    } catch {
      return [];
    }
  }

  window.ALODAI_WEATHER_LOCATIONS = {
    STORAGE_KEY,
    GEOCODING_BASE,
    DEFAULT_LOCATION,
    PRESET_LOCATIONS,
    getSavedLocation,
    saveLocation,
    getQuickLocations,
    searchPresetLocations,
    searchRemoteLocations,
    dedupeLocations,
    isSameCoord,
  };
})();
