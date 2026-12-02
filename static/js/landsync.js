/* Global, framework-light interactions for the Django-rendered LANDSYNC shell. */
(function () {
  "use strict";

  window.landSyncShell = function () {
    return {
      darkMode: false,
      mobileSidebar: false,
      notificationOpen: false,
      profileOpen: false,
      commandOpen: false,
      commandQuery: "",

      init() {
        this.darkMode = window.localStorage.getItem("landsync-theme-v2") === "dark";
        this.$watch("darkMode", () => this.saveTheme());
      },

      saveTheme() {
        window.localStorage.setItem("landsync-theme-v2", this.darkMode ? "dark" : "light");
      },

      openCommand() {
        this.commandOpen = true;
        this.notificationOpen = false;
        this.profileOpen = false;
        this.commandQuery = "";
        window.setTimeout(() => this.$refs.commandInput && this.$refs.commandInput.focus(), 80);
      },

      commandRows() {
        if (!this.$refs.commandList) return [];
        return Array.from(this.$refs.commandList.querySelectorAll("a.command-row"))
          .filter((row) => row.getClientRects().length > 0);
      },

      moveCommand(direction) {
        const rows = this.commandRows();
        if (!rows.length) return;
        const focusedIndex = rows.indexOf(document.activeElement);
        const startIndex = focusedIndex < 0 ? (direction > 0 ? -1 : 0) : focusedIndex;
        rows[(startIndex + direction + rows.length) % rows.length].focus();
      },

      closeOverlays() {
        this.commandOpen = false;
        this.notificationOpen = false;
        this.profileOpen = false;
        this.mobileSidebar = false;
        this.commandQuery = "";
      },
    };
  };

  function jsonFromScript(id) {
    const source = document.getElementById(id);
    if (!source) return null;
    try {
      return JSON.parse(source.textContent);
    } catch (error) {
      console.warn("LANDSYNC could not parse dashboard data.", error);
      return null;
    }
  }

  function initialiseCharts() {
    if (!window.Chart) return;
    const trendData = jsonFromScript("project-trend-data");
    const statusData = jsonFromScript("project-status-data");
    const trendCanvas = document.getElementById("project-trend-chart");
    const statusCanvas = document.getElementById("project-status-chart");
    const labelColor = document.documentElement.classList.contains("dark") ? "#93a4b8" : "#8794a6";
    const gridColor = document.documentElement.classList.contains("dark") ? "#263548" : "#edf1f5";

    if (trendCanvas && trendData) {
      const context = trendCanvas.getContext("2d");
      const gradient = context.createLinearGradient(0, 0, 0, 200);
      gradient.addColorStop(0, "rgba(32, 211, 176, .28)");
      gradient.addColorStop(1, "rgba(32, 211, 176, 0)");
      new window.Chart(context, {
        type: "line",
        data: {
          labels: trendData.labels,
          datasets: [{
            data: trendData.values,
            borderColor: "#20b99e",
            backgroundColor: gradient,
            borderWidth: 2.2,
            fill: true,
            tension: 0.42,
            pointBackgroundColor: "#fff",
            pointBorderColor: "#20b99e",
            pointBorderWidth: 2,
            pointRadius: 3,
            pointHoverRadius: 5,
          }],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false }, tooltip: { displayColors: false, backgroundColor: "#172033", padding: 9, titleFont: { family: "Manrope" }, bodyFont: { family: "Manrope" } } },
          scales: {
            x: { grid: { display: false }, border: { display: false }, ticks: { color: labelColor, font: { family: "Manrope", size: 9, weight: "700" }, padding: 8 } },
            y: { beginAtZero: true, ticks: { precision: 0, color: labelColor, font: { family: "Manrope", size: 9, weight: "700" }, padding: 7 }, border: { display: false }, grid: { color: gridColor, drawTicks: false } },
          },
        },
      });
    }

    if (statusCanvas && statusData) {
      new window.Chart(statusCanvas.getContext("2d"), {
        type: "doughnut",
        data: {
          labels: statusData.labels,
          datasets: [{ data: statusData.values, backgroundColor: ["#8b7cf1", "#60a5fa", "#20d3b0", "#f5b942", "#22c55e"], borderColor: "transparent", hoverOffset: 4, borderRadius: 4 }],
        },
        options: { responsive: true, maintainAspectRatio: false, cutout: "72%", plugins: { legend: { display: false }, tooltip: { backgroundColor: "#172033", padding: 9, titleFont: { family: "Manrope" }, bodyFont: { family: "Manrope" } } } },
      });
    }
  }

  function escapeHtml(value) {
    return String(value).replace(/[&<>'"]/g, (character) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#039;", '"': "&quot;" }[character]));
  }

  function parcelStatusClass(status) {
    if (status === "completed") return "completed";
    if (status === "delayed") return "delayed";
    if (status === "pending" || status === "not_started") return "pending";
    return "in-progress";
  }

  function parcelMarkerIcon(point) {
    return window.L.divIcon({
      className: "parcel-marker",
      html: `<div class="parcel-pin ${parcelStatusClass(point.status)}"></div>`,
      iconSize: [18, 18],
      iconAnchor: [9, 14],
    });
  }

  function parcelPopupHtml(point) {
    const demoLabel = point.demo === true ? " · FICTIONAL DEMO" : "";
    const areaUnit = point.area_unit || "hectare";
    return `<div class="map-popup"><div class="popup-id">${escapeHtml(point.id)}${demoLabel}</div><h3>${escapeHtml(point.survey)}</h3><p><b>Project:</b> ${escapeHtml(point.project_id)} · ${escapeHtml(point.project)}</p><p><b>Location:</b> ${escapeHtml(point.village)}, ${escapeHtml(point.district)}</p><p><b>Area:</b> ${escapeHtml(point.area)} ${escapeHtml(areaUnit)} · <b>Verification:</b> ${escapeHtml(point.verification)}</p></div>`;
  }

  function initialiseParcelLocationPicker() {
    const target = document.getElementById("parcel-location-map");
    const latitudeInput = document.getElementById("id_latitude");
    const longitudeInput = document.getElementById("id_longitude");
    if (!target || !latitudeInput || !longitudeInput || !window.L) return;

    const latitude = Number(latitudeInput.value);
    const longitude = Number(longitudeInput.value);
    const hasLocation = latitudeInput.value !== "" && longitudeInput.value !== ""
      && Number.isFinite(latitude) && Number.isFinite(longitude)
      && latitude >= -90 && latitude <= 90 && longitude >= -180 && longitude <= 180;
    const map = window.L.map(target, { scrollWheelZoom: false })
      .setView(hasLocation ? [latitude, longitude] : [22.9734, 78.6569], hasLocation ? 13 : 5);
    window.L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: "&copy; OpenStreetMap contributors",
    }).addTo(map);
    window.L.control.scale({ imperial: false }).addTo(map);

    const readout = document.getElementById("parcel-location-readout");
    let marker = null;
    const markerIcon = window.L.divIcon({
      className: "parcel-marker",
      html: '<div class="parcel-pin picker-pin"></div>',
      iconSize: [22, 22],
      iconAnchor: [11, 19],
    });

    function setLocation(lat, lng, updateInputs) {
      if (!Number.isFinite(lat) || !Number.isFinite(lng) || lat < -90 || lat > 90 || lng < -180 || lng > 180) return;
      if (updateInputs) {
        latitudeInput.value = lat.toFixed(6);
        longitudeInput.value = lng.toFixed(6);
      }
      if (!marker) {
        marker = window.L.marker([lat, lng], { draggable: true, icon: markerIcon }).addTo(map);
        marker.on("dragend", () => {
          const position = marker.getLatLng();
          setLocation(position.lat, position.lng, true);
        });
      } else {
        marker.setLatLng([lat, lng]);
      }
      if (readout) readout.textContent = `Selected point: ${lat.toFixed(6)}, ${lng.toFixed(6)}`;
    }

    function syncFromInputs() {
      if (!latitudeInput.value.trim() || !longitudeInput.value.trim()) return;
      const lat = Number(latitudeInput.value);
      const lng = Number(longitudeInput.value);
      if (!Number.isFinite(lat) || !Number.isFinite(lng) || lat < -90 || lat > 90 || lng < -180 || lng > 180) return;
      setLocation(lat, lng, false);
      map.panTo([lat, lng]);
    }

    map.on("click", (event) => setLocation(event.latlng.lat, event.latlng.lng, true));
    latitudeInput.addEventListener("change", syncFromInputs);
    longitudeInput.addEventListener("change", syncFromInputs);
    document.getElementById("parcel-location-clear")?.addEventListener("click", () => {
      latitudeInput.value = "";
      longitudeInput.value = "";
      if (marker) {
        map.removeLayer(marker);
        marker = null;
      }
      if (readout) readout.textContent = "No point selected. Coordinates are optional.";
    });

    if (hasLocation) setLocation(latitude, longitude, false);
    window.requestAnimationFrame(() => map.invalidateSize());
  }

  function initialiseMap() {
    const target = document.getElementById("landsync-map");
    const points = jsonFromScript("map-points-data");
    if (!target || !window.L) return;

    const map = window.L.map(target, { zoomControl: false, scrollWheelZoom: false }).setView([22.9734, 78.6569], 4);
    window.L.control.zoom({ position: "bottomright" }).addTo(map);
    window.L.control.scale({ imperial: false }).addTo(map);
    const markersLayer = window.L.layerGroup().addTo(map);
    const markers = new Map();
    window.L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 18,
      attribution: "&copy; OpenStreetMap contributors",
    }).addTo(map);

    const syncStatus = document.getElementById("map-live-status");
    const lastUpdated = document.getElementById("map-last-updated");
    const emptyNote = document.getElementById("map-empty-note");

    function updateMarkers(nextPoints, fitMap = false) {
      const currentIds = new Set();
      const bounds = [];
      let shouldFitMap = fitMap;

      nextPoints.forEach((point) => {
        const id = String(point.id);
        currentIds.add(id);
        const position = [point.lat, point.lng];
        const existing = markers.get(id);

        if (existing) {
          if (existing.point.lat !== point.lat || existing.point.lng !== point.lng) {
            shouldFitMap = true;
          }
          existing.marker.setLatLng(position);
          existing.marker.setIcon(parcelMarkerIcon(point));
          existing.marker.setPopupContent(parcelPopupHtml(point));
          existing.point = point;
        } else {
          const marker = window.L.marker(position, { icon: parcelMarkerIcon(point) })
            .bindPopup(parcelPopupHtml(point))
            .addTo(markersLayer);
          markers.set(id, { marker, point });
          shouldFitMap = true;
        }
        bounds.push(position);
      });

      markers.forEach((entry, id) => {
        if (!currentIds.has(id)) {
          markersLayer.removeLayer(entry.marker);
          markers.delete(id);
        }
      });

      if (emptyNote) emptyNote.hidden = nextPoints.length > 0;
      if (shouldFitMap && bounds.length) {
        map.fitBounds(bounds, { padding: [30, 30], maxZoom: 13 });
      }
    }

    if (Array.isArray(points)) updateMarkers(points, true);

    const refreshUrl = target.dataset.refreshUrl;
    if (!refreshUrl) return;

    let refreshInProgress = false;
    async function refreshMap() {
      if (refreshInProgress || document.hidden) return;
      refreshInProgress = true;
      try {
        const url = new URL(refreshUrl, window.location.href);
        url.search = window.location.search;
        const response = await window.fetch(url, {
          headers: { Accept: "application/json" },
          credentials: "same-origin",
          cache: "no-store",
        });
        if (!response.ok) throw new Error(`Map refresh failed with status ${response.status}.`);
        const data = await response.json();
        if (!data || !Array.isArray(data.points)) {
          throw new Error("Map refresh returned an invalid parcel list.");
        }

        updateMarkers(data.points);
        const count = data.points.length;
        if (syncStatus) {
          syncStatus.dataset.state = "live";
          syncStatus.textContent = `Live · ${count} mapped parcel${count === 1 ? "" : "s"} · refreshes every 15 seconds`;
        }
        if (lastUpdated) {
          const now = new Date();
          lastUpdated.dateTime = now.toISOString();
          lastUpdated.textContent = `Checked ${now.toLocaleTimeString()}`;
        }
      } catch (error) {
        console.warn("LANDSYNC could not refresh parcel map data.", error);
        if (syncStatus) {
          syncStatus.dataset.state = "error";
          syncStatus.textContent = "Live refresh failed. Showing the last loaded data; retrying shortly.";
        }
      } finally {
        refreshInProgress = false;
      }
    }

    refreshMap();
    window.setInterval(refreshMap, 15000);
    document.addEventListener("visibilitychange", () => {
      if (!document.hidden) refreshMap();
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initialiseCharts();
    initialiseMap();
    initialiseParcelLocationPicker();
  });
})();
