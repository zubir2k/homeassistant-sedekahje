/* Sedekah Je Lovelace Card */
const CARD_VERSION = "0.1.12";
const BASE_URL = new URL(".", import.meta.url).href.replace(/\/$/, "");

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function safeUrl(u) {
  if (!u) return "";
  try {
    const p = new URL(u, window.location.href);
    return (p.protocol === "http:" || p.protocol === "https:") ? p.href : "";
  } catch {
    return "";
  }
}

function formatDist(km) {
  if (km == null || Number.isNaN(Number(km))) return "";
  const val = Number(km);
  if (val < 1) return `${Math.round(val * 1000)} m`;
  return `${val.toFixed(1)} km`;
}

let leafletPromise = null;
function loadLeaflet() {
  if (window.L) return Promise.resolve(window.L);
  if (leafletPromise) return leafletPromise;
  leafletPromise = new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = `${BASE_URL}/leaflet.js?v=${CARD_VERSION}`;
    script.onload = () => resolve(window.L);
    script.onerror = reject;
    document.head.appendChild(script);
  });
  return leafletPromise;
}

class SedekahJeCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._hass = null;
    this._activeEntity = null;
    this._items = [];
    this._loading = false;
    this._modalInst = null;
    this._modalMode = "nearest";
    this._qrBlobUrl = null;
    this._lastCoordsKey = null;
    this._map = null;
    this._markersLayer = null;
    this._markerByIdx = new Map();
    this._resizeObserver = null;
  }

  static getConfigElement() {
    return document.createElement("sedekahje-card-editor");
  }

  static getStubConfig() {
    return {
      entity: "sensor.sedekah_je_nearest_institution",
      limit: 5,
      show_map: true,
    };
  }

  setConfig(config) {
    this._config = {
      entity: "sensor.sedekah_je_nearest_institution",
      limit: 5,
      show_map: true,
      state: "",
      category: "",
      ...config,
    };
    this._render();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) {
      this._initActiveEntity();
      this._render();
    }
    this._maybeRefreshNearby();
  }

  disconnectedCallback() {
    if (this._resizeObserver) {
      this._resizeObserver.disconnect();
      this._resizeObserver = null;
    }
    if (this._map) {
      this._map.remove();
      this._map = null;
    }
    this._revokeQrBlob();
  }

  _revokeQrBlob() {
    if (this._qrBlobUrl && this._qrBlobUrl.startsWith("blob:")) {
      URL.revokeObjectURL(this._qrBlobUrl);
    }
    this._qrBlobUrl = null;
  }

  _getSwitcherPills() {
    if (!this._hass) return [];
    const pills = [];
    const seen = new Set();
    const userId = this._hass.user?.id;

    // 1. Currently logged-in user's person.* entity
    if (userId) {
      for (const [eid, st] of Object.entries(this._hass.states)) {
        if (eid.startsWith("person.") && st.attributes?.user_id === userId) {
          seen.add(eid);
          pills.push({
            id: eid,
            label: st.attributes?.friendly_name || eid.replace("person.", ""),
          });
          break;
        }
      }
    }

    // 2. zone.home
    if (this._hass.states["zone.home"] && !seen.has("zone.home")) {
      seen.add("zone.home");
      pills.push({
        id: "zone.home",
        label: this._hass.states["zone.home"].attributes?.friendly_name || "Home",
      });
    }

    // 3. Configured location entity (if different)
    const cfgLoc = this._config.location_entity;
    if (cfgLoc && this._hass.states[cfgLoc] && !seen.has(cfgLoc)) {
      seen.add(cfgLoc);
      pills.push({
        id: cfgLoc,
        label: this._hass.states[cfgLoc].attributes?.friendly_name || cfgLoc,
      });
    }

    return pills;
  }

  _initActiveEntity() {
    const pills = this._getSwitcherPills();
    if (this._config.location_entity) {
      this._activeEntity = this._config.location_entity;
    } else if (pills.length) {
      this._activeEntity = pills[0].id;
    } else {
      this._activeEntity = "zone.home";
    }
  }

  _getActiveCoords() {
    if (!this._hass) return null;
    const st = this._hass.states[this._activeEntity];
    if (
      st &&
      st.attributes?.latitude != null &&
      st.attributes?.longitude != null
    ) {
      return {
        lat: Number(st.attributes.latitude),
        lon: Number(st.attributes.longitude),
      };
    }
    if (
      this._hass.config?.latitude != null &&
      this._hass.config?.longitude != null
    ) {
      return {
        lat: Number(this._hass.config.latitude),
        lon: Number(this._hass.config.longitude),
      };
    }
    return null;
  }

  async _maybeRefreshNearby(force = false) {
    if (!this._hass) return;
    const coords = this._getActiveCoords();
    if (!coords) return;
    const key = `${coords.lat.toFixed(4)},${coords.lon.toFixed(4)},${this._config.limit},${this._config.state},${this._config.category}`;
    if (!force && key === this._lastCoordsKey) return;
    this._lastCoordsKey = key;

    // Seed immediately from sensor top_5 if first load
    const sensor = this._hass.states[this._config.entity];
    if (!this._items.length && sensor?.attributes?.top_5?.length) {
      this._items = sensor.attributes.top_5;
      this._render();
    }

    this._loading = true;
    try {
      const qs = new URLSearchParams({
        lat: String(coords.lat),
        lon: String(coords.lon),
        limit: String(this._config.limit || 5),
        state: this._config.state || "",
        category: this._config.category || "",
      });
      const resp = await this._hass.fetchWithAuth(`/api/sedekahje/nearby?${qs}`);
      if (resp.ok) {
        const data = await resp.json();
        this._items = data.institutions || [];
      }
    } catch (_err) {
      // Keep existing items on transient network error
    } finally {
      this._loading = false;
      this._render();
    }
  }

  async _openQrModal(inst, mode = "nearest") {
    this._modalInst = inst;
    this._modalMode = mode;
    this._revokeQrBlob();
    this._render();

    if (inst.qr_content && this._hass) {
      try {
        const qs = new URLSearchParams({ content: inst.qr_content });
        const resp = await this._hass.fetchWithAuth(`/api/sedekahje/qr?${qs}`);
        if (resp.ok) {
          const blob = await resp.blob();
          this._qrBlobUrl = URL.createObjectURL(blob);
          this._render();
          return;
        }
      } catch (_err) {
        // Fallback to qr_image below
      }
    }
    if (inst.qr_image) {
      this._qrBlobUrl = inst.qr_image;
      this._render();
    }
  }

  async _openRandomQr() {
    if (!this._hass) return;
    this._loading = true;
    this._render();
    try {
      const qs = new URLSearchParams({
        state: this._config.state || "",
        category: this._config.category || "",
      });
      const resp = await this._hass.fetchWithAuth(`/api/sedekahje/random?${qs}`);
      if (resp.ok) {
        const data = await resp.json();
        if (data.institution) {
          await this._openQrModal(data.institution, "random");
        }
      }
    } finally {
      this._loading = false;
      this._render();
    }
  }

  async _saveQr() {
    if (!this._modalInst) return;
    const slug =
      this._modalInst.slug ||
      this._modalInst.name
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "-")
        .replace(/(^-|-$)/g, "");

    let downloadUrl = this._qrBlobUrl;
    let tempUrl = null;
    if (this._modalInst.qr_content && this._hass) {
      try {
        const qs = new URLSearchParams({
          content: this._modalInst.qr_content,
          framed: "1",
          payment: (this._modalInst.supported_payment || []).join(","),
          name: this._modalInst.name || "",
        });
        const resp = await this._hass.fetchWithAuth(`/api/sedekahje/qr?${qs}`);
        if (resp.ok) {
          tempUrl = URL.createObjectURL(await resp.blob());
          downloadUrl = tempUrl;
        }
      } catch (_err) {
        // Fallback to existing blob URL
      }
    }
    if (!downloadUrl) return;
    const a = document.createElement("a");
    a.href = downloadUrl;
    a.download = `sedekahje-${slug}.png`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    if (tempUrl) {
      setTimeout(() => URL.revokeObjectURL(tempUrl), 1000);
    }
  }

  async _syncMap() {
    if (!this._config.show_map || this._modalInst) return;
    const mapEl = this.shadowRoot.getElementById("sj-map");
    if (!mapEl) return;
    const coords = this._getActiveCoords();
    if (!coords) return;

    const L = await loadLeaflet();
    if (this._map && this._map.getContainer() !== mapEl) {
      if (this._resizeObserver) {
        this._resizeObserver.disconnect();
        this._resizeObserver = null;
      }
      this._map.remove();
      this._map = null;
    }
    if (!this._map) {
      this._map = L.map(mapEl, {
        center: [coords.lat, coords.lon],
        zoom: 14,
        scrollWheelZoom: false,
      });
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap",
        maxZoom: 19,
        referrerPolicy: "strict-origin-when-cross-origin",
      }).addTo(this._map);
      this._markersLayer = L.layerGroup().addTo(this._map);

      const LocateControl = L.Control.extend({
        options: { position: "topleft" },
        onAdd: () => {
          const container = L.DomUtil.create("div", "leaflet-bar leaflet-control");
          const link = L.DomUtil.create("a", "leaflet-control-locate", container);
          link.href = "#";
          link.title = "Center on current location";
          link.setAttribute("role", "button");
          link.setAttribute("aria-label", "Center on current location");
          link.style.display = "flex";
          link.style.alignItems = "center";
          link.style.justifyContent = "center";
          link.innerHTML = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><line x1="12" y1="2" x2="12" y2="6"/><line x1="12" y1="18" x2="12" y2="22"/><line x1="2" y1="12" x2="6" y2="12"/><line x1="18" y1="12" x2="22" y2="12"/></svg>`;
          L.DomEvent.disableClickPropagation(container);
          L.DomEvent.on(link, "click", (ev) => {
            L.DomEvent.preventDefault(ev);
            this._recenterMap();
          });
          return container;
        },
      });
      new LocateControl().addTo(this._map);

      this._resizeObserver = new ResizeObserver(() => {
        if (this._map) this._map.invalidateSize({ pan: false });
      });
      this._resizeObserver.observe(mapEl);
      setTimeout(() => this._map?.invalidateSize({ pan: false }), 250);
    }

    this._markersLayer.clearLayers();
    this._markerByIdx.clear();
    this._map.setView([coords.lat, coords.lon], 14);

    // User/Home marker + 2km dashed ring
    L.circle([coords.lat, coords.lon], {
      radius: 2000,
      color: "#0d9488",
      weight: 1.5,
      dashArray: "5, 5",
      fillColor: "#0d9488",
      fillOpacity: 0.07,
    }).addTo(this._markersLayer);

    L.circleMarker([coords.lat, coords.lon], {
      radius: 7,
      color: "#ffffff",
      weight: 2,
      fillColor: "#2563eb",
      fillOpacity: 1,
    }).addTo(this._markersLayer);

    const mosqueIcon = L.icon({
      iconUrl: `${BASE_URL}/masjid.svg?v=${CARD_VERSION}`,
      iconSize: [28, 28],
      iconAnchor: [14, 24],
      popupAnchor: [0, -22],
    });

    this._items.forEach((inst, idx) => {
      if (inst.latitude == null || inst.longitude == null) return;
      const marker = L.marker([inst.latitude, inst.longitude], {
        icon: mosqueIcon,
      }).addTo(this._markersLayer);

      const popupDiv = document.createElement("div");
      popupDiv.style.fontFamily = "system-ui, sans-serif";
      popupDiv.innerHTML = `
        <div style="font-weight:700;font-size:13px;margin-bottom:2px;">${esc(inst.name)}</div>
        <div style="font-size:11px;opacity:0.75;margin-bottom:6px;">${esc(inst.category)} · ${esc(formatDist(inst.distance_km))}</div>
        <button id="pop-qr-${idx}" style="background:#007d70;color:#fff;border:none;border-radius:6px;padding:4px 10px;font-size:11px;font-weight:700;cursor:pointer;">QR</button>
      `;
      marker.bindPopup(popupDiv);
      marker.on("popupopen", () => {
        const btn = popupDiv.querySelector(`#pop-qr-${idx}`);
        if (btn) btn.onclick = () => this._openQrModal(inst, idx === 0 ? "nearest" : "list");
      });
      this._markerByIdx.set(idx, marker);
    });
  }

  _recenterMap() {
    if (!this._map) return;
    const coords = this._getActiveCoords();
    if (!coords) return;
    this._map.closePopup();
    this._map.setView([coords.lat, coords.lon], 14, { animate: true });
  }

  _focusInstitution(idx) {
    const inst = this._items[idx];
    if (!inst || !this._map || inst.latitude == null || inst.longitude == null) return;
    this._map.setView([inst.latitude, inst.longitude], 16, { animate: true });
    const marker = this._markerByIdx.get(idx);
    if (marker) {
      setTimeout(() => marker.openPopup(), 200);
    }
  }

  _render() {
    if (!this.shadowRoot) return;
    const totalSensor = this._hass?.states["sensor.sedekah_je_total_institutions"];
    const totalCount = totalSensor ? Number(totalSensor.state).toLocaleString() : "";
    const pills = this._getSwitcherPills();
    const topSubtitle =
      this._items[0]?.city && this._items[0]?.state
        ? `${this._items[0].city}, ${this._items[0].state}`
        : "Malaysia QR Charity Directory";

    const listHtml = this._items
      .map((inst, idx) => {
        const isFirst = idx === 0;
        const dist = formatDist(inst.distance_km);
        const pays = (inst.supported_payment || []).map((p) => p.toUpperCase()).join(", ");
        return `
          <div class="row ${isFirst ? "nearest" : ""}" data-row-idx="${idx}">
            <div class="row-left">
              ${isFirst && dist ? `<div class="row-top"><span class="dist-badge">✦ Terdekat · ${esc(dist)}</span></div>` : ""}
              <div class="row-title">${esc(inst.name)}</div>
              <div class="row-sub">
                <span class="dot ${esc(inst.category)}"></span>
                ${esc(inst.category)}${!isFirst && dist ? ` · ${esc(dist)}` : ""}${pays ? ` · ${esc(pays)}` : ""}
              </div>
            </div>
            <div class="row-btns">
              <button class="rbtn ${isFirst ? "primary" : ""}" data-qr-idx="${idx}">QR</button>
              <a class="rbtn icon" href="${esc(safeUrl(inst.url) || "https://sedekah.je")}" target="_blank" rel="noopener noreferrer" title="Info">i</a>
            </div>
          </div>
        `;
      })
      .join("");

    const modalPayments = (this._modalInst?.supported_payment || []).map((p) => p.toLowerCase());
    const modalBrand =
      modalPayments.includes("duitnow") || !modalPayments.length
        ? { cls: "duitnow", label: "DuitNow QR" }
        : modalPayments.includes("tng")
          ? { cls: "tng", label: "Touch 'n Go eWallet" }
          : modalPayments.includes("boost")
            ? { cls: "boost", label: "Boost" }
            : modalPayments.includes("toyyibpay")
              ? { cls: "toyyibpay", label: "ToyyibPay" }
              : { cls: "other", label: modalPayments[0].toUpperCase() };

    const modalHtml = this._modalInst
      ? `
        <div class="qr-overlay">
          <div class="qr-sheet">
            <div class="sheet-top">
              <span class="dist-badge">
                ${this._modalMode === "random" ? "🔀 Rawak" : `✦ Terdekat${this._modalInst.distance_km != null ? ` · ${esc(formatDist(this._modalInst.distance_km))}` : ""}`}
              </span>
              <button class="close-btn" id="sj-close-modal" aria-label="Close">✕</button>
            </div>
            <div class="sheet-title">${esc(this._modalInst.name)}</div>
            <div class="sheet-sub">${esc(this._modalInst.category)} · ${esc(this._modalInst.city)}, ${esc(this._modalInst.state)}</div>
            <div class="qr-frame ${modalBrand.cls}">
              <div class="duitnow-badge">${esc(modalBrand.label)}</div>
              ${
                this._qrBlobUrl
                  ? `<img class="qr-img" src="${esc(this._qrBlobUrl)}" alt="Sedekah QR" />`
                  : `<div class="qr-loading">Loading QR...</div>`
              }
            </div>
            <div class="pay-row">
              ${(this._modalInst.supported_payment || ["duitnow"])
                .map((p) => `<span class="pay-tag">${esc(p.toUpperCase())}</span>`)
                .join("")}
            </div>
            <div class="sheet-actions">
              <button class="sbtn primary" id="sj-save-qr" ${this._qrBlobUrl ? "" : "disabled"}>⬇ Save QR</button>
              <a class="sbtn" href="${esc(safeUrl(this._modalInst.url) || "https://sedekah.je")}" target="_blank" rel="noopener noreferrer">Info</a>
            </div>
          </div>
        </div>
      `
      : "";

    this.shadowRoot.innerHTML = `
      <link rel="stylesheet" href="${BASE_URL}/leaflet.css?v=${CARD_VERSION}" />
      <style>
        :host { display: block; }
        ha-card {
          overflow: hidden;
          border-radius: var(--ha-card-border-radius, 14px);
          color: var(--primary-text-color);
        }
        .header {
          background: linear-gradient(135deg, #007d70 0%, #059669 65%, #0d9488 100%);
          padding: 13px 16px;
          display: flex; align-items: center; justify-content: space-between;
          color: #fff;
        }
        .brand-row { display: flex; align-items: center; gap: 10px; }
        .emblem { width: 34px; height: 34px; }
        .title { font-size: 17px; font-weight: 800; letter-spacing: -0.02em; line-height: 1.1; }
        .title .je { color: #67e8f9; }
        .subtitle { font-size: 11.5px; opacity: 0.9; margin-top: 2px; }
        .count-pill {
          background: rgba(255,255,255,0.18); padding: 4px 10px; border-radius: 999px;
          font-size: 11.5px; font-weight: 600; white-space: nowrap;
        }
        .toolbar {
          display: flex; justify-content: space-between; align-items: center;
          padding: 10px 14px; gap: 8px; flex-wrap: wrap;
        }
        .pills, .mode-pills { display: flex; gap: 6px; flex-wrap: wrap; }
        .pill, .mpill {
          font-size: 11.5px; font-weight: 600; padding: 5px 11px; border-radius: 999px;
          border: 1px solid var(--divider-color, rgba(148,163,184,0.35));
          background: transparent; color: var(--primary-text-color); cursor: pointer;
        }
        .pill.active, .mpill.active {
          background: #007d70; color: #fff; border-color: #007d70;
        }
        .map-wrap {
          margin: 0 14px 10px; border-radius: 12px; overflow: hidden;
          border: 1px solid var(--divider-color, rgba(148,163,184,0.25));
          height: 190px;
        }
        #sj-map { width: 100%; height: 100%; }
        .list { padding: 2px 14px 14px; display: flex; flex-direction: column; gap: 8px; }
        .row {
          display: flex; justify-content: space-between; align-items: center; gap: 10px;
          padding: 9px 11px; border-radius: 10px;
          background: var(--secondary-background-color, rgba(148,163,184,0.12));
          border: 1px solid transparent;
          cursor: pointer;
        }
        .row.nearest {
          border-color: rgba(13,148,136,0.45);
          background: rgba(13,148,136,0.09);
        }
        .row-left { min-width: 0; flex: 1; }
        .row-top { margin-bottom: 3px; }
        .dist-badge {
          display: inline-block; font-size: 10.5px; font-weight: 700;
          padding: 2px 7px; border-radius: 999px;
          background: rgba(13,148,136,0.16); color: #0d9488;
        }
        .row-title {
          font-size: 13px; font-weight: 600;
          white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
        }
        .row-sub {
          font-size: 11px; color: var(--secondary-text-color);
          display: flex; align-items: center; gap: 5px; margin-top: 2px;
        }
        .dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; background: #94a3b8; }
        .dot.surau { background: #10b981; }
        .dot.masjid { background: #38bdf8; }
        .dot.tahfiz { background: #f59e0b; }
        .dot.kebajikan { background: #f43f5e; }
        .row-btns { display: flex; gap: 5px; flex-shrink: 0; }
        .rbtn {
          font-size: 11px; font-weight: 700; padding: 5px 10px; border-radius: 7px;
          border: 1px solid var(--divider-color, rgba(148,163,184,0.35));
          background: transparent; color: var(--primary-text-color);
          cursor: pointer; text-decoration: none; display: inline-flex; align-items: center; justify-content: center;
        }
        .rbtn.primary { background: #007d70; color: #fff; border-color: #007d70; }
        .rbtn.icon { width: 28px; padding: 5px 0; font-family: Georgia, serif; }

        .qr-overlay { padding: 16px 20px 20px; display: flex; justify-content: center; }
        .qr-sheet { width: 100%; display: flex; flex-direction: column; align-items: center; text-align: center; }
        .sheet-top { width: 100%; display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
        .close-btn {
          width: 28px; height: 28px; border-radius: 50%; border: none; cursor: pointer;
          background: var(--secondary-background-color, rgba(148,163,184,0.2));
          color: var(--primary-text-color); font-weight: 700;
        }
        .sheet-title { font-size: 15px; font-weight: 700; margin-bottom: 2px; }
        .sheet-sub { font-size: 12px; color: var(--secondary-text-color); margin-bottom: 12px; }
        .qr-frame {
          background: #ed2c67; padding: 7px 7px 9px; border-radius: 14px;
          display: flex; flex-direction: column; align-items: center;
          box-shadow: 0 6px 16px rgba(237,44,103,0.28); margin-bottom: 10px;
        }
        .qr-frame.tng { background: #015abf; box-shadow: 0 6px 16px rgba(1,90,191,0.28); }
        .qr-frame.boost { background: #ee2e24; box-shadow: 0 6px 16px rgba(238,46,36,0.28); }
        .qr-frame.toyyibpay { background: #00847f; box-shadow: 0 6px 16px rgba(0,132,127,0.28); }
        .qr-frame.other { background: #334155; box-shadow: 0 6px 16px rgba(51,65,85,0.28); }
        .duitnow-badge {
          color: #fff; font-size: 10px; font-weight: 800; letter-spacing: 0.05em;
          margin-bottom: 5px; text-transform: uppercase;
        }
        .qr-img { width: 170px; height: 170px; background: #fff; border-radius: 8px; padding: 5px; }
        .qr-loading {
          width: 170px; height: 170px; background: #fff; color: #0f172a; border-radius: 8px;
          display: flex; align-items: center; justify-content: center; font-size: 12px;
        }
        .pay-row { display: flex; gap: 6px; margin-bottom: 12px; }
        .pay-tag {
          font-size: 10.5px; font-weight: 700; padding: 2px 8px; border-radius: 6px;
          background: rgba(13,148,136,0.14); color: #0d9488;
        }
        .sheet-actions { display: flex; gap: 8px; width: 100%; max-width: 320px; }
        .sbtn {
          flex: 1; font-size: 12px; font-weight: 700; padding: 9px 12px; border-radius: 9px;
          border: 1px solid var(--divider-color, rgba(148,163,184,0.35));
          background: transparent; color: var(--primary-text-color);
          cursor: pointer; text-decoration: none;
          display: inline-flex; align-items: center; justify-content: center;
        }
        .sbtn.primary { background: #007d70; color: #fff; border-color: #007d70; }
        .empty { padding: 14px; font-size: 12px; color: var(--secondary-text-color); text-align: center; }
      </style>
      <ha-card>
        <div class="header">
          <div class="brand-row">
            <img class="emblem" src="${BASE_URL}/masjid.svg?v=${CARD_VERSION}" alt="Sedekah Je" />
            <div>
              <div class="title">sedekah<span class="je">.je</span></div>
              <div class="subtitle">${esc(topSubtitle)}</div>
            </div>
          </div>
          ${totalCount ? `<div class="count-pill">${esc(totalCount)} QR</div>` : ""}
        </div>
        ${
          this._modalInst
            ? modalHtml
            : `
              <div class="toolbar">
                <div class="pills">
                  ${pills
                    .map(
                      (p) =>
                        `<button class="pill ${this._activeEntity === p.id ? "active" : ""}" data-loc="${esc(p.id)}">${esc(p.label)}</button>`
                    )
                    .join("")}
                </div>
                <div class="mode-pills">
                  <button class="mpill active" id="sj-refresh">Terdekat</button>
                  <button class="mpill" id="sj-random">🔀 Rawak</button>
                </div>
              </div>
              ${this._config.show_map ? `<div class="map-wrap"><div id="sj-map"></div></div>` : ""}
              <div class="list">
                ${listHtml || `<div class="empty">${this._loading ? "Loading nearby institutions..." : "No institutions found."}</div>`}
              </div>
            `
        }
      </ha-card>
    `;

    // Wire events
    this.shadowRoot.querySelectorAll("[data-loc]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this._activeEntity = btn.getAttribute("data-loc");
        this._maybeRefreshNearby(true);
      });
    });
    this.shadowRoot.querySelectorAll("[data-row-idx]").forEach((row) => {
      row.addEventListener("click", (ev) => {
        if (ev.target.closest(".row-btns")) return;
        const idx = Number(row.getAttribute("data-row-idx"));
        this._focusInstitution(idx);
      });
    });
    this.shadowRoot.querySelectorAll("[data-qr-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-qr-idx"));
        const inst = this._items[idx];
        if (inst) this._openQrModal(inst, idx === 0 ? "nearest" : "list");
      });
    });
    const refreshBtn = this.shadowRoot.getElementById("sj-refresh");
    if (refreshBtn) refreshBtn.addEventListener("click", () => this._maybeRefreshNearby(true));

    const randomBtn = this.shadowRoot.getElementById("sj-random");
    if (randomBtn) randomBtn.addEventListener("click", () => this._openRandomQr());

    const closeBtn = this.shadowRoot.getElementById("sj-close-modal");
    if (closeBtn) {
      closeBtn.addEventListener("click", () => {
        this._modalInst = null;
        this._revokeQrBlob();
        this._render();
      });
    }

    const saveBtn = this.shadowRoot.getElementById("sj-save-qr");
    if (saveBtn) saveBtn.addEventListener("click", () => this._saveQr());

    this._syncMap();
  }
}

class SedekahJeCardEditor extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._hass = null;
  }

  setConfig(config) {
    this._config = { ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    const form = this.shadowRoot?.querySelector("ha-form");
    if (form) form.hass = hass;
  }

  _render() {
    if (!this.shadowRoot) return;
    this.shadowRoot.innerHTML = `<ha-form></ha-form>`;
    const form = this.shadowRoot.querySelector("ha-form");
    form.hass = this._hass;
    form.data = this._config;
    form.schema = [
      {
        name: "entity",
        selector: { entity: { domain: "sensor" } },
      },
      {
        name: "location_entity",
        selector: { entity: { domain: ["person", "zone"] } },
      },
      { name: "show_map", selector: { boolean: {} } },
      { name: "limit", selector: { number: { min: 1, max: 15, mode: "box" } } },
      { name: "state", selector: { text: {} } },
      {
        name: "category",
        selector: {
          select: {
            options: ["", "masjid", "surau", "tahfiz", "kebajikan", "lain-lain"],
          },
        },
      },
    ];
    form.computeLabel = (s) =>
      ({
        entity: "Nearest sensor entity",
        location_entity: "Default location (person or zone)",
        show_map: "Show interactive map",
        limit: "Number of nearby institutions",
        state: "State filter (optional)",
        category: "Category filter (optional)",
      })[s.name] || s.name;
    form.addEventListener("value-changed", (ev) => {
      this._config = ev.detail.value;
      this.dispatchEvent(
        new CustomEvent("config-changed", {
          detail: { config: this._config },
          bubbles: true,
          composed: true,
        })
      );
    });
  }
}

if (!customElements.get("sedekahje-card")) {
  customElements.define("sedekahje-card", SedekahJeCard);
}
if (!customElements.get("sedekahje-card-editor")) {
  customElements.define("sedekahje-card-editor", SedekahJeCardEditor);
}

window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === "sedekahje-card")) {
  window.customCards.push({
    type: "sedekahje-card",
    name: "Sedekah Je",
    description: "Find nearby mosques, suraus & charity DuitNow QR codes from Sedekah.je",
    preview: true,
  });
}
