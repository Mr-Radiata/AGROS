"use strict";
const $ = (id) => document.getElementById(id);
const esc = (v) =>
  String(v ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const fmt = (n, d = 2) =>
  Number(n).toLocaleString("uz", { maximumFractionDigits: d });
const glyphs = {
  grid: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  map: '<path d="m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3zM9 3v15M15 6v15"/>',
  leaf: '<path d="M20 4c-9-1-17 3-16 11 1 6 9 6 13 1 3-4 3-8 3-12ZM4 20l11-11"/>',
  water: '<path d="M12 3c2 4 7 9 7 13a7 7 0 0 1-14 0c0-4 5-9 7-13Z"/>',
  cloud: '<path d="M5 17a4 4 0 1 1 1-8 6 6 0 0 1 11-2 5 5 0 1 1 2 10H5ZM8 20l-1 2M13 20l-1 2"/>',
  bell: '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M8 3v4M16 3v4M3 10h18M8 15h2M14 15h2"/>',
  sat: '<path d="m10 8 6 6-4 4-6-6zM9 7 5 3 2 6l4 4M17 15l4 4-3 3-4-4M16 3a7 7 0 0 1 5 5M16 7a3 3 0 0 1 1 1M3 17a7 7 0 0 0 4 4"/>',
  chart: '<path d="M3 3v18h18M7 15l5-6 4 3 5-7"/>',
  spark: '<path d="m12 2 2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5L12 2Z"/>',
  wallet: '<rect x="3" y="5" width="18" height="15" rx="2"/><path d="M3 9h18M16 15h2"/>',
  settings: '<circle cx="12" cy="12" r="3"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3m8 8 3 3M19 5l-3 3M8 16l-3 3"/>'
};
const glyph = k => '<svg class="ui-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+(glyphs[k]||glyphs.grid)+'</svg>';
let csrf = "",
  logged = false,
  signup = false,
  demoMode = false,
  demoEnabled = true,
  demoDefault = true,
  fields = [],
  current = null,
  editing = null,
  map,
  view,
  group,
  districts = [],
  epoch = 0;
let sessionReady;
async function api(path, method = "GET", data, retry = true) {
  if (method !== "GET" && path !== "session" && !csrf) {
    await (sessionReady || api("session"));
  }
  const r = await fetch("/api/" + path, {
    method,
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
    body: data === undefined ? undefined : JSON.stringify(data),
  });
  const j = await r.json().catch(() => ({}));
  if (r.status === 403 && retry && ["login", "register", "demo"].includes(path)) {
    await api("session");
    return api(path, method, data, false);
  }
  if (!r.ok) throw Error(j.error || "So‘rov bajarilmadi.");
  if (j.csrf) csrf = j.csrf;
  return j;
}
function notice(msg) {
  $("notice").textContent = msg;
  setTimeout(() => {
    if ($("notice").textContent === msg) $("notice").textContent = "";
  }, 6000);
}
window.addEventListener("unhandledrejection", (e) => notice(e.reason.message));
document
  .querySelectorAll("[data-close]")
  .forEach((b) => (b.onclick = () => b.closest("dialog").close()));
function auth(create) {
  signup = create;
  $("signup").hidden = $("terms").hidden = !create;
  $("authTitle").textContent = create ? "Hisob ochish" : "Kirish";
  $("authSubmit").textContent = create ? "Hisob yaratish" : "Hisobga kirish";
  $("authSwitch").textContent = create ? "Hisobingiz bormi? Kirish" : "Hisobingiz yo‘qmi? Ro‘yxatdan o‘tish";
  $("authDemo").hidden = !demoEnabled;
  const form = $("authForm");
  for (const name of ["name", "kind", "confirm", "terms"]) {
    form.elements[name].disabled = !create;
    form.elements[name].required = create;
  }
  form.elements.password.minLength = create ? 10 : 1;
  form.elements.password.autocomplete = create ? "new-password" : "current-password";
  $("authForm").reset();
  $("demoCredentials").hidden = !demoEnabled || create;
  $("demoCredentials").textContent = demoDefault ? "Demo: demo@agros.example · AgrosDemo2026!" : "Demo: demo@agros.example · sozlangan parol";
  $("authForm").querySelector("output").textContent = "";
  if (!$("auth").open) $("auth").showModal();
}
$("authSwitch").onclick = () => auth(!signup);
$("start").onclick = () => auth(true);
$("login").onclick = async () => {
  if (logged) {
    await api("logout", "POST", {});
    location.reload();
  } else auth(false);
};
$("authForm").onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target,
    d = Object.fromEntries(new FormData(f));
  d.terms = f.elements.terms.checked;
  d.email = d.email.trim();
  const submit = $("authSubmit");
  if (submit.disabled) return;
  submit.disabled = true;
  f.querySelector("output").textContent = "Tekshirilmoqda…";
  try {
    await api(signup ? "register" : "login", "POST", d);
    await dashboard();
    $("auth").close();
    if (signup) { try { await editor(null); } catch(e) { notice("Hisob yaratildi. Xarita: " + e.message); } }
  } catch (x) {
    f.querySelector("output").textContent = x.message;
  } finally { submit.disabled = false; }
};
$("contactForm").onsubmit = async (e) => {
  e.preventDefault();
  await api("contact", "POST", Object.fromEntries(new FormData(e.target)));
  e.target.reset();
  notice("Xabaringiz qabul qilindi.");
};
$("calc").oninput = () => {
  const a = Number($("calc").value);
  $("cost").textContent =
    a < 0
      ? "Maydonni tekshiring."
      : "Oylik $" +
        (a === 0 ? 0 : a <= 1 ? 0.5 : a).toFixed(2) +
        " · Yillik $" +
        (a === 0 ? 0 : a <= 1 ? 5 : a * 10).toFixed(2);
};
$("calc").oninput();
function basemap(id) {
  const m = L.map(id).setView([38, 67.5], 8);
  const osm = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "© OpenStreetMap contributors",
    maxZoom: 19,
  }).addTo(m);
  const earth = L.tileLayer(
    "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_NextGeneration/default/GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg",
    {
      maxNativeZoom: 8,
      maxZoom: 19,
      attribution: "NASA Earth Observatory · Blue Marble",
    },
  );
  L.control
    .layers({ "Oddiy xarita": osm, "Sun’iy yo‘ldosh · mintaqaviy fon": earth })
    .addTo(m);
  return m;
}
function drawGeom() {
  const polys = group
    .getLayers()
    .map((l) => l.toGeoJSON().geometry)
    .flatMap((g) =>
      g.type === "MultiPolygon" ? g.coordinates : [g.coordinates],
    );
  if (!polys.length) throw Error("Avval dala chegarasini chizing.");
  return polys.length === 1
    ? { type: "Polygon", coordinates: polys[0] }
    : { type: "MultiPolygon", coordinates: polys };
}
function metrics() {
  try {
    const g = drawGeom();
    api("v1/fields/validate-geometry", "POST", { geometry: g })
      .then((m) => {
        $("metrics").textContent =
          fmt(m.area_m2) +
          " m² · " +
          fmt(m.area_ha, 4) +
          " ga · Perimetr " +
          fmt(m.perimeter_m) +
          " m · Markaz " +
          m.center.map((x) => fmt(x, 5)).join(", ");
      })
      .catch((e) => ($("metrics").textContent = e.message));
  } catch (e) {
    $("metrics").textContent = e.message;
  }
}
function addGeom(raw) {
  const geo = raw.type === "Feature" ? raw.geometry : raw;
  if (!["Polygon", "MultiPolygon"].includes(geo.type))
    throw Error("Polygon yoki MultiPolygon tanlang.");
  const l = L.geoJSON(geo);
  group.clearLayers();
  l.eachLayer((p) => group.addLayer(p));
  map.fitBounds(group.getBounds(), { maxZoom: 18 });
  metrics();
}
async function editor(row) {
  editing = row;
  const f = $("fieldForm");
  f.reset();
  f.querySelector("output").textContent = "";
  $("editor").showModal();
  if (!map) {
    map = basemap("drawMap");
    group = L.featureGroup().addTo(map);
    map.pm.setGlobalOptions({
      layerGroup: group,
      allowSelfIntersection: false,
    });
    map.pm.addControls({
      drawPolyline: false,
      drawRectangle: false,
      drawCircle: false,
      drawCircleMarker: false,
      drawMarker: false,
      drawText: false,
      cutPolygon: false,
      rotateMode: false,
    });
    map.on("pm:create pm:remove", metrics);
    group.on("layeradd", (e) => e.layer.on("pm:edit pm:dragend", metrics));
    map.on("pm:drawstart", (e) =>
      e.workingLayer.on("pm:vertexadded", (event) => {
        previewMetrics(event.workingLayer.getLatLngs().flat());
      }),
    );
    districts = await (await fetch("/assets/districts.json")).json();
    $("district").innerHTML =
      '<option value="">Tumanni tanlang</option>' +
      districts.map((d) => "<option>" + esc(d.name) + "</option>").join("");
  }
  map.invalidateSize();
  group.clearLayers();
  map.setView([38, 67.5], 8);
  metrics();
  if (row) {
    Object.entries(row.details).forEach(([k, v]) => {
      if (f.elements[k]) f.elements[k].value = v;
    });
    addGeom(row.geometry);
  }
  f.elements.state.onchange();
}
$("district").onchange = () => {
  const d = districts.find((x) => x.name === $("district").value);
  if (d) map.setView([...d.center].reverse(), 12, { animate: false });
};
$("gps").onclick = () =>
  navigator.geolocation.getCurrentPosition(
    (p) => map.setView([p.coords.latitude, p.coords.longitude], 16),
    () => notice("GPS joylashuvi olinmadi."),
  );
$("full").onclick = () => $("drawMap").requestFullscreen();
$("import").onchange = async (e) => {
  if (e.target.files[0]) addGeom(JSON.parse(await e.target.files[0].text()));
};
$("export").onclick = () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(drawGeom())], { type: "application/geo+json" }),
  );
  a.download = "dala.geojson";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
$("fieldForm").elements.state.onchange = () => {
  const planted = $("fieldForm").elements.state.value === "planted";
  $("cropInputs").hidden = !planted;
  $("cropInputs")
    .querySelectorAll("input")
    .forEach((i) => (i.disabled = !planted));
  $("fieldForm").elements.crop.required = planted;
};
$("fieldForm").onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target;
  try {
    const d = Object.fromEntries(new FormData(f));
    d.geometry = drawGeom();
    if (editing) d.version = editing.version;
    const row = await api(
      "v1/fields" + (editing ? "/" + editing.id : ""),
      editing ? "PATCH" : "POST",
      d,
    );
    $("editor").close();
    await dashboard(row.id);
  } catch (x) {
    f.querySelector("output").textContent = x.message;
  }
};
$("newField").onclick = () => editor(null);
$("editField").onclick = () => editor(current);
$("deleteField").onclick = async () => {
  if (confirm("Dala monitoringi arxivlansinmi?")) {
    await api("v1/fields/" + current.id, "DELETE");
    await dashboard();
  }
};
$("selector").onchange = () => select(Number($("selector").value));
async function dashboard(key) {
  const d = await api("v1/dashboard");
  const entering = !logged;
  logged = true;
  $("public").hidden = true;
  document.querySelector("nav").hidden = true;
  $("desk").hidden = false;
  if (entering) window.scrollTo({top:0,behavior:"instant"});
  $("login").textContent = "Chiqish";
  $("welcome").textContent = "Xush kelibsiz, " + d.name;
  $("profileInfo").textContent = (d.email || "") + " · " + (d.kind || "Fermer") + (d.demo ? " · Namoyish profili" : "");
  if (window.matchMedia("(max-width: 780px)").matches) $("cabinetNav").open = false;
  fields = d.fields;
  demoMode = !!d.demo;
  $("demoBanner").hidden = !demoMode;
  $("deskStatus").textContent = demoMode ? "DEMO · saqlangan ma’lumot" : "AGROS pilot";
  if (demoMode) $("demoBanner").innerHTML = '<strong>Hakamlar uchun namoyish rejimi</strong><p>Sentinel-2 tasvirlari va Open-Meteo prognozi loyiha arxiviga avval saqlangan. Ekin turi hamda mulk egasi tasdiqlanmagan. Bu jonli monitoring yoki kasallik tashxisi emas. Demo hisob faqat ko‘rish uchun.</p>';
  for(const id of ["newField","editField","deleteField"])$(id).hidden=!["owner","operator"].includes(d.role);
  setupNavigation();
  $("summary").innerHTML = [
    ["Dala soni", fields.length, "map", "Faol monitoring hududlari"],
    ["Ob-havo xavfi", d.risk_fields ?? "Baholanmoqda", "bell", "Xavf mavjud dalalar"],
    ["Jami maydon", fmt(d.quote.area_ha, 4) + " ga", "grid", "Konturlar asosida hisoblangan"],
    [
      "Obuna hisobi",
      "$" + d.quote.monthly_usd + " / oy · $" + d.quote.annual_usd + " / yil", "wallet", "Maydonga mos narx taklifi",
    ],
  ]
    .map(([k, v, ic, note]) => '<article><div class="kpi-label">' + esc(k) + '<span class="kpi-icon">' + glyph(ic) + '</span></div><h3>' + esc(v) + '</h3><span class="kpi-note">' + esc(note) + '</span></article>')
    .join("");
  if (d.quote.overlap)
    notice("Konturlar qoplanadi. Umumiy maydon bir marta hisoblandi.");
  accountTools(d);
  $("selector").innerHTML = fields
    .map(
      (f) =>
        '<option value="' + f.id + '">' + esc(f.details.name) + "</option>",
    )
    .join("");
  await select(key || fields[0]?.id);
  if (demoMode) { $("inbox")?.click(); }
}
async function select(key) {
  const seq = ++epoch;
  current = fields.find((f) => f.id === key);
  $("editField").disabled = $("deleteField").disabled = !current;
  if (view) {
    const chartCanvas=$("sat")?.querySelector("canvas");
    if(chartCanvas)Chart.getChart(chartCanvas)?.destroy();
    view.remove();
    view = null;
  }
  if (!current) {
    $("monitor").innerHTML =
      "<article><h2>Birinchi dalangizni belgilang</h2><p>«Dala qo‘shish» orqali xaritada chegarani chizing.</p></article>";
    return;
  }
  $("selector").value = key;
  const root = "v1/fields/" + key + "/";
  $("monitor").innerHTML =
    '<div class="panel map-panel"><div class="panel-top"><div><small>DALA ATLASI / TANLANGAN HUDUD</small><h2>' +
    esc(current.details.name) +
    "</h2><p>" +
    esc(current.details.crop || "Ekin kiritilmagan") +
    " · " +
    fmt(current.area_ha, 4) +
    " ga · Kontur v" +
    current.version +
    '</p></div><span class="map-tag">'+glyph('map')+' Kontur monitoringi</span></div><div id="viewMap"></div></div><article id="sat"><h3>Sentinel-2 monitoringi</h3><p>Kuzatuvlar yuklanmoqda…</p></article><div class="panel" id="wx"><h3>Ob-havo</h3><p>Prognoz yuklanmoqda…</p></div><article id="advice"><h3>Tavsiyalar</h3><p>Ma’lumotlar yuklanmoqda…</p></article>';
  view = basemap("viewMap");
  if (demoMode) view.getContainer().classList.add("demo-map");
  const outline = L.geoJSON(current.geometry, {
    style: { color: "#237a46", fillOpacity: 0.06 },
  }).addTo(view);
  view.fitBounds(outline.getBounds(), { maxZoom: 18 });
  fieldTools(key);
  api(root + "satellite/observations")
    .then((s) => {
      if (seq !== epoch) return;
      const r = s.latest;
      $("sat").innerHTML =
        "<h3>Sentinel-2 monitoringi</h3><p>" +
        esc(
          r
            ? r.acquired +
                " · " +
                fmt(100 * r.indices.NDVI.coverage) +
                "% yaroqli piksel"
            : s.job?.message || "Ishonchli kuzatuv kutilmoqda.",
        ) +
        "</p><p>Vazifa: " +
        esc(s.job?.status || "—") +
        '</p><button id="refresh">Holatni yangilash</button>';
      if (r) {
        const layers = {};
        for (const k of r.layers) {
          layers[k] = L.imageOverlay(
            "/api/" + root + "raster/" + r.directory + "/" + k,
            r.bounds,
          );
          if (k === "NDVI") layers[k].addTo(view);
        }
        L.control.layers({},layers).addTo(view);
        if (demoMode) {
          // Local rasters are always available, even when online map tiles fail.
          const layerbar = document.createElement("div");
          layerbar.className = "demo-layerbar";
          for (const [k,layer] of Object.entries(layers)) {
            const b = document.createElement("button"); b.type="button"; b.textContent=k;
            b.onclick=()=>{Object.values(layers).forEach(l=>view.removeLayer(l));layer.addTo(view);layerbar.querySelectorAll("button").forEach(x=>x.classList.toggle("selected",x===b));};
            b.classList.toggle("selected",k==="NDVI"); layerbar.append(b);
          }
          $("viewMap").after(layerbar);
          const desc = document.createElement("p"); desc.className="demo-map-caption"; desc.textContent="Saqlangan Sentinel-2 rastr qatlamlari · 2026-11-24 · kontur ichidagi piksel qiymatlari, kasallik tashxisi emas."; layerbar.after(desc);
        }
        $("sat").insertAdjacentHTML(
          "beforeend",
          '<div class="index-list">' + ["NDVI","NDMI","NDRE"].map(k=>'<div class="index-tile"><span>'+k+'</span><strong>'+(r.indices[k]?.median == null ? "—" : fmt(r.indices[k].median,3))+'</strong></div>').join("") + '</div><p>Indeks −1 dan +1 gacha · NDVI 10 m, NDMI va NDRE 20 m kanallarni ham ishlatadi.</p><details class="obs-history"><summary>Kuzatuvlar tarixi</summary>' +
            s.observations
              .filter((o) => o.quality === "usable")
              .slice(0, 12)
              .map(
                (o) =>
                  "<div>" +
                  esc(o.acquired.slice(0, 10)) +
                  " · NDVI " +
                  fmt(o.indices.NDVI.median, 3) +
                  "</div>",
              )
              .join("") + "</details>",
        );
        if (demoMode) {
          const previews=document.createElement("div"); previews.className="demo-raster-grid";
          for (const k of r.layers) {
            const card=document.createElement("figure");
            const image=document.createElement("img"); image.src="/api/"+root+"raster/"+r.directory+"/"+k; image.alt=k+" saqlangan rastri";
            const caption=document.createElement("figcaption"); caption.textContent=k+" · "+fmt(r.indices[k]?.median,3);
            card.append(image,caption); previews.append(card);
          }
          $("sat").append(previews);
        }
        chartHistory(s.observations, current.details.planted);
        if (s.anomaly?.flag)
          $("sat").insertAdjacentHTML(
            "beforeend",
            "<p>Oldingi kuzatuvlarga nisbatan NDVI pasaygan. Dalani joyida tekshiring.</p>",
          );
      }
      $("refresh").hidden = demoMode;
      $("refresh").onclick = async () => {
        await api(root + "satellite/refresh", "POST", {});
        select(key);
      };
    })
    .catch((e) => {
      if (seq === epoch) $("sat").textContent = e.message;
    });
  try {
    const w = await api(root + "weather/forecast");
    if (seq !== epoch) return;
    const d = w.data.daily;
    const cell = (v) => (v == null ? "—" : fmt(v));
    $("wx").innerHTML =
      "<h3>7 kunlik prognoz</h3><p>Open-Meteo · " +
      esc(new Date(w.fetched * 1000).toLocaleString()) +
      (w.demo ? " · saqlangan demo prognozi (jonli emas)" : w.stale ? " · eskirgan kesh" : "") +
      '</p><div class="tablewrap"><table><tr><th>Sana</th><th>Min / max °C</th><th>Yog‘in mm</th><th>ET₀ mm</th><th>Shamol m/s</th></tr>' +
      d.time
        .map(
          (t, i) =>
            "<tr><td>" +
            esc(t) +
            "</td><td>" +
            cell(d.temperature_2m_min[i]) +
            " / " +
            cell(d.temperature_2m_max[i]) +
            "</td><td>" +
            cell(d.precipitation_sum[i]) +
            "</td><td>" +
            cell(d.et0_fao_evapotranspiration[i]) +
            "</td><td>" + cell(d.wind_gusts_10m_max?.[i]) + "</td></tr>",
        )
        .join("") +
      "</table></div>";
    const [a, i] = await Promise.all([
      api(root + "recommendations"),
      api(root + "irrigation"),
    ]);
    if (seq !== epoch) return;
    $("advice").innerHTML =
      "<h3>Tavsiyalar</h3>" +
      (a.data.length ? a.data
        .map(
          (x) =>
            "<p>" +
            esc(x.day) +
            " · " +
            esc(x.message) +
            " (" +
            esc(x.value) +
            ")</p>",
        )
        .join("") : "<p>Belgilangan ob-havo xavf chegaralari oshmagan.</p>") +
      "<p>" +
      esc(i.data.message) +
      "</p>" +
      (i.data.m3 != null
        ? "<strong>" +
          fmt(i.data.min_m3) +
          "–" +
          fmt(i.data.m3) +
          " m³</strong>"
        : "");
    if (demoMode) renderDemoScenario(d, current.area_ha);
  } catch (e) {
    if (seq === epoch) $("wx").textContent = e.message;
  }
}
function openDemo() {
  auth(false);
  const f = $("authForm");
  f.elements.email.value = "demo@agros.example";
  f.elements.password.value = demoDefault ? "AgrosDemo2026!" : "";
  if (demoDefault) f.requestSubmit();
  else f.elements.password.focus();
}
$("demo").onclick = openDemo;
$("authDemo").onclick = openDemo;
sessionReady = api("session").then((s) => {
  demoEnabled = s.demo_enabled !== false;
  demoDefault = s.demo_default !== false;
  $("demo").hidden = $("authDemo").hidden = !demoEnabled;
  if (s.build !== "profile-v3") notice("Eski server ishlayapti. START_AGROS_PROFILE.cmd orqali yangi versiyani oching.");
  if (s.logged) return dashboard();
}).catch(e => {notice(e.message);});

function renderDemoScenario(d, area) {
  const et=d.et0_fao_evapotranspiration[0], rain=d.precipitation_sum[0];
  if(et==null || rain==null)return;
  const max=et*1.15/0.8*area*10, min=Math.max(0,et*1.15-rain)/0.8*area*10;
  const box=document.createElement("section");box.className="demo-scenario";
  box.innerHTML='<small>HISOBLASH NAMUNASI · FARAZIY EKIN</small><h3>Kartoshka uchun sug‘orish ssenariysi</h3><p>Namuna parametrlar: mavsum o‘rtasi, Kc = 1.15, samaradorlik = 80%. Ushbu dalada kartoshka ekilgani tasdiqlanmagan.</p><strong>'+fmt(min,1)+'–'+fmt(max,1)+' m³</strong><p>FAO usulidagi bir kunlik hisob · '+esc(d.time[0])+' · ET₀ '+fmt(et)+' mm · yog‘in '+fmt(rain)+' mm. Haqiqiy sug‘orishdan oldin tuproq va ekin holati tekshiriladi.</p><p>Yig‘im-terim misoli: kartoshka ekilgan kundan taxminan 105–145 kun; nav va daladagi pishish belgilari bilan tasdiqlanadi.</p>';
  $("advice").append(box);
}

function fieldTools(key) {
  const root = "v1/fields/" + key + "/";
  $("monitor").insertAdjacentHTML(
    "beforeend",
    '<section class="panel"><h3>Dala kundaligi va agronom</h3><div class="toolbar"><button id="harvest">Hosil muddati</button><button id="fert">O‘g‘itlash</button><button id="history">Tarixiy ob-havo</button></div><output id="toolResult"></output><details><summary>Ekin tanlash</summary><form id="suit"><label>Mavjud vegetatsiya davri, kun<input name="days" type="number" min="1" max="366" required></label><label>Mavsum uchun mavjud suv, mm<input name="water_mm" type="number" min="1" max="4000" required></label><button>Ekinlarni solishtirish</button><output></output></form></details><details><summary>AI agronom · qoidaviy yordamchi</summary><form id="ask"><label>Dala bo‘yicha savol<input name="question" maxlength="500" required></label><button>So‘rash</button><output></output></form></details><details><summary>Kuzatuv, vazifa va hisobotlar</summary><form id="note"><select name="kind"><option value="field">Dala kuzatuvi</option><option value="irrigation">Sug‘orish</option><option value="fertilizer">O‘g‘itlash</option><option value="harvest">Yig‘im-terim</option><option value="task">Vazifa</option><option value="feedback">Tavsiya haqida fikr</option></select><input name="day" type="date" required><textarea name="message" placeholder="Izoh" required></textarea><label><input type="checkbox" name="consent"> Ushbu kuzatuvni model tayyorlash uchun ishlatishga roziman</label><button>Saqlash</button></form><div id="journal"></div></details></section>',
  );
  const result = $("toolResult");
  $("harvest").onclick = async () => {
    const h = await api(root + "harvest");
    result.textContent = [...(h.window || []), h.message].join(" · ");
  };
  $("fert").onclick = async () => {
    const h = await api(root + "fertilization");
    result.textContent =
      h.message + " · Saqlangan yozuvlar: " + h.history.length;
  };
  $("history").onclick = async () => {
    if (demoMode) { result.textContent="Demo arxivida tarixiy meteorologiya saqlanmagan. 7 kunlik saqlangan prognoz panelini ko‘ring."; return; }
    const h = await api(root + "weather/history");
    const d = h.data.daily;
    result.innerHTML = d.time
      .map(
        (t, i) =>
          esc(t) +
          " · " +
          esc(d.temperature_2m_min[i] ?? "—") +
          " / " +
          esc(d.temperature_2m_max[i] ?? "—") +
          " °C",
      )
      .join("<br>");
  };
  $("suit").onsubmit = async (e) => {
    e.preventDefault();
    const f = e.target;
    const d = await api(
      root + "crop-suitability",
      "POST",
      Object.fromEntries(new FormData(f)),
    );
    f.querySelector("output").textContent =
      (d.candidates
        .map(
          (c) =>
            c.crop +
            " (" +
            c.days.join("–") +
            " kun, " +
            c.season_mm.join("–") +
            " mm)",
        )
        .join(" · ") || "Bu shartlarga mos ekin topilmadi.") +
      " " +
      d.message;
  };
  $("ask").onsubmit = async (e) => {
    e.preventDefault();
    const f = e.target;
    const d = await api("v1/assistant/chat", "POST", {
      field: key,
      question: f.elements.question.value,
    });
    f.querySelector("output").textContent = d.message + " · " + d.source;
  };
  const journal = $("journal");
  async function load() {
    const rows = await api("v1/reports?field=" + key);
    journal.replaceChildren();
    rows.forEach((r) => {
      const item = document.createElement("p");
      item.textContent = r.payload.day + " · " + r.payload.message;
      journal.append(item);
      if (r.kind === "task" && !demoMode) {
        item.append(" · " + r.status + " ");
        for (const [state, label] of [
          ["done", "Bajarildi"],
          ["deferred", "Kechiktirish"],
        ]) {
          const b = document.createElement("button");
          b.textContent = label;
          b.onclick = async () => {
            await api("v1/tasks/" + r.id, "PATCH", { status: state });
            await load();
          };
          item.append(b);
        }
      }
    });
  }
  $("note").hidden = demoMode;
  if (demoMode) {
    $("suit").elements.days.value=150; $("suit").elements.water_mm.value=650;
    $("ask").elements.question.value="NDVI nimani anglatadi?";
    $("suit").insertAdjacentHTML("afterbegin", "<p>Namuna ssenariysi: 150 kun va 650 mm. Bu dalaning tasdiqlangan parametrlari emas.</p>");
    $("suit").closest("details").open=true;
    $("ask").closest("details").open=true;
    $("journal").closest("details").open=true;
    $("suit").requestSubmit(); $("ask").requestSubmit();
  }
  $("note").onsubmit = async (e) => {
    e.preventDefault();
    const f = e.target;
    await api(root + "observations", "POST", {
      ...Object.fromEntries(new FormData(f)),
      training_consent: f.elements.consent.checked,
    });
    f.reset();
    await load();
  };
  load();
}
function previewMetrics(points) {
  const n = points.length;
  if (!n) return;
  let perimeter = 0,
    area = 0,
    lat = 0,
    lng = 0;
  for (let i = 0; i < n; i++) {
    const a = points[i],
      b = points[(i + 1) % n];
    perimeter += a.distanceTo(b);
    area +=
      (((b.lng - a.lng) * Math.PI) / 180) *
      (Math.sin((a.lat * Math.PI) / 180) + Math.sin((b.lat * Math.PI) / 180));
    lat += a.lat;
    lng += a.lng;
  }
  area = (Math.abs(area) * 6371008.8 ** 2) / 2;
  $("metrics").textContent =
    "Taxminiy · " +
    n +
    " nuqta · " +
    fmt(area) +
    " m² · " +
    fmt(area / 10000, 4) +
    " ga · " +
    fmt(perimeter) +
    " m · " +
    fmt(lng / n, 5) +
    ", " +
    fmt(lat / n, 5);
}
function chartHistory(rows, planted) {
  const host = $("sat");
  const period = document.createElement("select");
  [
    [7, "7 kun"],
    [30, "30 kun"],
    [90, "90 kun"],
    ["season", "Mavsum"],
  ].forEach(([v, k]) => period.add(new Option(k, v)));
  period.value = "90";
  if (demoMode) { const p=document.createElement("p");p.textContent="Saqlangan kuzatuvlar tarixi; bo‘sh kunlar uchun yangi o‘lchov yaratilmagan.";host.append(p); }
  host.append(period);
  const box = document.createElement("div");
  box.style.height = "230px";
  const canvas = document.createElement("canvas");
  box.append(canvas);
  host.append(box);
  const chart = new Chart(canvas, {
    type: "line",
    data: { labels: [], datasets: [] },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      spanGaps: demoMode,
      interaction: {mode:"index",intersect:false},
      plugins: {legend:{labels:{usePointStyle:true,boxWidth:7,font:{size:11}}}},
      scales:{x:{grid:{display:false},ticks:{maxTicksLimit:5,font:{size:10}}},y:{grid:{color:"#e8eee5"},ticks:{font:{size:10}}}},
    },
  });
  function draw() {
    const days =
      period.value === "season"
        ? planted
          ? Math.min(
              730,
              Math.max(
                1,
                Math.ceil((Date.now() - Date.parse(planted)) / 86400000) + 1,
              ),
            )
          : 120
        : Number(period.value);
    const byDay = new Map(
      rows.map((r) => [r.acquired.slice(0, 10), r.indices]),
    );
    const end = demoMode ? Math.max(...rows.map(r=>Date.parse(r.acquired))) : Date.now();
    const dates = Array.from({ length: days }, (_, i) =>
      new Date(end - (days - 1 - i) * 86400000)
        .toISOString()
        .slice(0, 10),
    );
    chart.data.labels = dates;
    chart.data.datasets = ["NDVI", "NDMI", "NDRE"].map((k, i) => ({
      label: k,
      borderColor: ["#237a46", "#527aaf", "#b47238"][i],
      data: dates.map((d) => byDay.get(d)?.[k]?.median ?? null),
      pointRadius: 3,
      borderWidth: 2,
      tension: 0.25,
    }));
    chart.update();
  }
  period.onchange = draw;
  draw();
}
function accountTools(d) {
  let tools = $("accountTools");
  if (!tools) {
    tools = document.createElement("section");
    tools.id = "accountTools";
    $("desk").append(tools);
  }
  tools.innerHTML =
    '<details><summary>Bildirishnomalar va sozlamalar</summary><button id="inbox">Ogohlantirishlarni ko‘rish</button><div id="inboxList"></div><div id="teamBox"></div></details>';
  $("inbox").onclick = async () => {
    const rows = await api("v1/alerts");
    const host = $("inboxList");
    host.replaceChildren();
    if (!rows.length)
      host.textContent = "Saqlangan ob-havo ogohlantirishi yo‘q.";
    for (const a of rows) {
      const item = document.createElement("p");
      item.textContent =
        a.day +
        " · " +
        (fields.find((f) => f.id === a.field)?.details.name || "") +
        " · " +
        a.evidence.message +
        " · " +
        a.status;
      host.append(item);
      if (a.status === "open" && !demoMode) {
        const b = document.createElement("button");
        b.textContent = "Bajarildi";
        b.onclick = async () => {
          await api("v1/alerts/" + a.id, "PATCH", { status: "done" });
          $("inbox").click();
        };
        item.append(b);
      }
    }
  };
  if (d.role === "owner" && d.kind === "Agroklaster") {
    $("teamBox").innerHTML =
      '<form id="invite"><h3>Jamoaga taklif qilish</h3><input type="email" name="email" required placeholder="Email"><select name="role"><option value="viewer">Kuzatuvchi</option><option value="operator">Operator</option></select><button>Taklif kodi yaratish</button><output></output></form>';
    $("invite").onsubmit = async (e) => {
      e.preventDefault();
      const f = e.target;
      const r = await api(
        "invitations",
        "POST",
        Object.fromEntries(new FormData(f)),
      );
      f.querySelector("output").textContent =
        "Uch kunlik shaxsiy taklif kodi: " + r.token;
    };
  }
  if (d.role === "admin") {
    api("v1/admin").then((a) => {
      $("teamBox").textContent =
        "Admin · Hisoblar: " +
        a.users +
        " · Tashkilotlar: " +
        a.organizations +
        " · Faol dalalar: " +
        a.active_fields +
        " · " +
        a.message;
    });
  }
}

$("codeForm").onsubmit = async (e) => {
  e.preventDefault();
  const f = e.target,
    d = Object.fromEntries(new FormData(f));
  try {
    await api(d.action, "POST", { token: d.token, password: d.password });
    $("auth").close();
    if (d.action === "recover") {
      auth(false);
      notice("Parol yangilandi. Hisobga kiring.");
    } else await dashboard();
  } catch (err) {
    f.querySelector("output").textContent = err.message;
  }
};
function setupNavigation(){
 const links=$('sectionLinks');links.replaceChildren();
 const entries=[['Umumiy holat','summary','grid'],['Mening dalalarim','selector','map'],['Interaktiv xarita','viewMap','map'],['Sun’iy yo‘ldosh va ekin salomatligi','sat','sat'],['Sug‘orish','advice','water'],['Ob-havo','wx','cloud'],['Ekin tanlash','suit','leaf'],['O‘g‘itlash','fert','leaf'],['Yig‘im-terim','harvest','calendar'],['AI agronom','ask','spark'],['Vazifalar va hisobotlar','journal','chart'],['Ogohlantirishlar','inbox','bell'],['Obuna hisobi','summary','wallet'],['Sozlamalar','accountTools','settings']];
 for(const [label,id,ic] of entries){const b=document.createElement('button');b.type='button';b.innerHTML=glyph(ic)+'<span>'+esc(label)+'</span>';if(!links.children.length)b.classList.add('active');b.onclick=()=>{const target=$(id);if(!target){notice('Avval dalani tanlang yoki qo‘shing.');return}for(const other of links.children)other.classList.remove('active');b.classList.add('active');const detail=target.closest('details');if(detail)detail.open=true;if(window.matchMedia('(max-width: 780px)').matches)$('cabinetNav').open=false;target.scrollIntoView({block:'center'});if(['fert','harvest','inbox'].includes(id))target.click()};links.append(b)}
 const exit=document.createElement("button");exit.type="button";exit.textContent="Hisobdan chiqish";exit.onclick=()=>$("login").click();links.append(exit);
}
