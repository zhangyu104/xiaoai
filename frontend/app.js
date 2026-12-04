(function () {
  "use strict";

  var ICON_PAUSE =
    '<svg viewBox="0 0 24 24" width="32" height="32" fill="currentColor">' +
    '<rect x="5" y="4" width="5" height="16" rx="1.8"></rect>' +
    '<rect x="14" y="4" width="5" height="16" rx="1.8"></rect>' +
    "</svg>";

  var ICON_PLAY =
    '<svg viewBox="0 0 24 24" width="32" height="32" fill="currentColor">' +
    '<path d="M7 4.8c0-.9 1-1.45 1.78-.98l11.2 6.8c.74.45.74 1.51 0 1.96l-11.2 6.8C8 19.85 7 19.3 7 18.4V4.8z"></path>' +
    "</svg>";

  var WEATHER_ICONS = {
    sunny:
      '<svg viewBox="0 0 64 64">' +
      '<circle cx="32" cy="32" r="14" fill="#F59E0B" stroke="#D97706" stroke-width="2.5"></circle>' +
      '<g stroke="#F59E0B" stroke-width="4" stroke-linecap="round">' +
      '<line x1="32" y1="6" x2="32" y2="12"></line>' +
      '<line x1="32" y1="52" x2="32" y2="58"></line>' +
      '<line x1="6" y1="32" x2="12" y2="32"></line>' +
      '<line x1="52" y1="32" x2="58" y2="32"></line>' +
      '<line x1="13.6" y1="13.6" x2="17.9" y2="17.9"></line>' +
      '<line x1="46.1" y1="46.1" x2="50.4" y2="50.4"></line>' +
      '<line x1="50.4" y1="13.6" x2="46.1" y2="17.9"></line>' +
      '<line x1="17.9" y1="46.1" x2="13.6" y2="50.4"></line>' +
      "</g></svg>",

    partly_cloudy:
      '<svg viewBox="0 0 64 64">' +
      '<circle cx="25" cy="24" r="11" fill="#F59E0B"></circle>' +
      '<g stroke="#F59E0B" stroke-width="3.2" stroke-linecap="round">' +
      '<line x1="25" y1="6" x2="25" y2="10"></line>' +
      '<line x1="8" y1="24" x2="12" y2="24"></line>' +
      '<line x1="13" y1="12" x2="16" y2="15"></line>' +
      '<line x1="37" y1="12" x2="34" y2="15"></line>' +
      "</g>" +
      '<path d="M21 48h26a10 10 0 0 0 1.4-19.9A13.5 13.5 0 0 0 22.5 24 10.5 10.5 0 0 0 21 48z" fill="#94A3B8" stroke="#64748B" stroke-width="2.2"></path>' +
      "</svg>",

    cloudy:
      '<svg viewBox="0 0 64 64">' +
      '<path d="M18 48h30a11 11 0 0 0 1.6-21.9A15 15 0 0 0 20.5 22 11.5 11.5 0 0 0 18 48z" fill="#94A3B8" stroke="#475569" stroke-width="2.5"></path>' +
      "</svg>",

    rain:
      '<svg viewBox="0 0 64 64">' +
      '<path d="M18 39h29a10 10 0 0 0 1.4-19.9A13.5 13.5 0 0 0 21.5 15 10.5 10.5 0 0 0 18 39z" fill="#64748B" stroke="#334155" stroke-width="2.2"></path>' +
      '<g stroke="#2563EB" stroke-width="3.5" stroke-linecap="round">' +
      '<line x1="23" y1="45" x2="20" y2="54"></line>' +
      '<line x1="34" y1="45" x2="31" y2="54"></line>' +
      '<line x1="45" y1="45" x2="42" y2="54"></line>' +
      "</g></svg>",

    heavy_rain:
      '<svg viewBox="0 0 64 64">' +
      '<path d="M18 38h29a10 10 0 0 0 1.4-19.9A13.5 13.5 0 0 0 21.5 14 10.5 10.5 0 0 0 18 38z" fill="#475569" stroke="#1E293B" stroke-width="2.2"></path>' +
      '<g stroke="#1D4ED8" stroke-width="4" stroke-linecap="round">' +
      '<line x1="20" y1="44" x2="16" y2="56"></line>' +
      '<line x1="30" y1="44" x2="26" y2="56"></line>' +
      '<line x1="40" y1="44" x2="36" y2="56"></line>' +
      '<line x1="49" y1="44" x2="45" y2="56"></line>' +
      "</g></svg>",

    thunder:
      '<svg viewBox="0 0 64 64">' +
      '<path d="M18 37h29a10 10 0 0 0 1.4-19.9A13.5 13.5 0 0 0 21.5 13 10.5 10.5 0 0 0 18 37z" fill="#475569" stroke="#1E293B" stroke-width="2.2"></path>' +
      '<polygon points="34 38 25 50 32 50 28 60 41 46 34 46" fill="#F59E0B" stroke="#D97706" stroke-width="1.5" stroke-linejoin="round"></polygon>' +
      "</svg>",

    snow:
      '<svg viewBox="0 0 64 64">' +
      '<path d="M18 38h29a10 10 0 0 0 1.4-19.9A13.5 13.5 0 0 0 21.5 14 10.5 10.5 0 0 0 18 38z" fill="#94A3B8" stroke="#475569" stroke-width="2.2"></path>' +
      '<g fill="#38BDF8">' +
      '<circle cx="22" cy="48" r="3.4"></circle>' +
      '<circle cx="33" cy="52" r="3.4"></circle>' +
      '<circle cx="44" cy="48" r="3.4"></circle>' +
      "</g></svg>",

    fog:
      '<svg viewBox="0 0 64 64">' +
      '<g stroke="#64748B" stroke-width="4.5" stroke-linecap="round">' +
      '<line x1="12" y1="22" x2="52" y2="22"></line>' +
      '<line x1="8" y1="33" x2="56" y2="33"></line>' +
      '<line x1="14" y1="44" x2="50" y2="44"></line>' +
      "</g></svg>"
  };

  var state = {
    isPlaying: false,
    stationId: null,
    lastStationId: "zgzs",
    playbackMode: "browser",
    lastDateIso: ""
  };

  var gregorianEl = document.getElementById("date-gregorian");
  var lunarEl = document.getElementById("date-lunar");
  var weatherIconEl = document.getElementById("weather-icon");
  var weatherTextEl = document.getElementById("weather-text");
  var stationButtons = document.querySelectorAll(".station-btn");
  var toggleBtn = document.getElementById("btn-play-toggle");
  var toggleIconEl = document.getElementById("toggle-icon");
  var toggleLabelEl = document.getElementById("toggle-label");
  var audioEl = document.getElementById("radio-audio");

  var isDemoMode = window.location.search.indexOf("demo=1") !== -1;
  var reconnectTimer = null;

  function lockTouchAndZoom() {
    document.addEventListener("contextmenu", function (e) {
      e.preventDefault();
    });
    document.addEventListener("selectstart", function (e) {
      e.preventDefault();
    });
    document.addEventListener(
      "touchstart",
      function (e) {
        if (e.touches && e.touches.length > 1) {
          e.preventDefault();
        }
      },
      { passive: false }
    );
  }

  function requestJson(url, method, body) {
    var options = {
      method: method || "GET",
      headers: { "Content-Type": "application/json" },
      cache: "no-store"
    };
    if (body !== undefined && body !== null) {
      options.body = JSON.stringify(body);
    }
    return fetch(url, options).then(function (resp) {
      if (!resp.ok) {
        throw new Error("HTTP " + resp.status);
      }
      return resp.json();
    });
  }

  function renderInfo(data) {
    if (!data) {
      return;
    }
    var cal = data.calendar || {};
    var weather = data.weather || {};

    if (cal.gregorian_text) {
      gregorianEl.textContent = cal.gregorian_text;
    }
    if (cal.lunar_text) {
      lunarEl.textContent = cal.lunar_text;
    }
    if (cal.date) {
      state.lastDateIso = cal.date;
    }

    var iconKey = weather.icon && WEATHER_ICONS[weather.icon] ? weather.icon : "sunny";
    weatherIconEl.innerHTML = WEATHER_ICONS[iconKey];

    if (weather.display_text) {
      weatherTextEl.textContent = weather.display_text;
      if (weather.display_text.length >= 10) {
        weatherTextEl.classList.add("is-compact");
      } else {
        weatherTextEl.classList.remove("is-compact");
      }
    }
  }

  function fetchInfo() {
    requestJson("/api/info", "GET")
      .then(renderInfo)
      .catch(function () {
        // 保持上一次有效日历/天气展示，避免屏幕闪烁报错
      });
  }

  function clearReconnectTimer() {
    if (reconnectTimer !== null) {
      window.clearTimeout(reconnectTimer);
      reconnectTimer = null;
    }
  }

  function stopBrowserAudio() {
    clearReconnectTimer();
    if (!audioEl) {
      return;
    }
    try {
      audioEl.pause();
      audioEl.removeAttribute("src");
      audioEl.load();
    } catch (err) {
      // 忽略旧版 WebView 卸载音频时的偶发异常
    }
  }

  function startBrowserAudio(streamUrl) {
    clearReconnectTimer();
    if (!audioEl || !streamUrl) {
      return;
    }
    var url = streamUrl;
    if (isDemoMode && url.indexOf("demo=1") === -1) {
      url += (url.indexOf("?") === -1 ? "?" : "&") + "demo=1";
    }
    var sep = url.indexOf("?") === -1 ? "?" : "&";
    var cacheBusted = url + sep + "_t=" + String(Date.now());
    audioEl.src = cacheBusted;
    var playPromise = audioEl.play();
    if (playPromise && typeof playPromise.catch === "function") {
      playPromise.catch(function () {
        // 浏览器未授权自动播放时静默等待下次用户点击
      });
    }
  }

  function renderRadioState(radioState) {
    state.isPlaying = Boolean(radioState.is_playing);
    state.stationId = radioState.station_id || null;
    state.lastStationId = radioState.last_station_id || state.lastStationId || "zgzs";
    state.playbackMode = radioState.playback_mode || "browser";

    for (var i = 0; i < stationButtons.length; i += 1) {
      var btn = stationButtons[i];
      var sid = btn.getAttribute("data-station-id");
      var active = state.isPlaying && sid === state.stationId;
      if (active) {
        btn.classList.add("is-active");
        btn.setAttribute("aria-pressed", "true");
      } else {
        btn.classList.remove("is-active");
        btn.setAttribute("aria-pressed", "false");
      }
    }

    if (state.isPlaying) {
      toggleBtn.setAttribute("data-playing", "true");
      toggleBtn.setAttribute("aria-pressed", "true");
      toggleIconEl.innerHTML = ICON_PAUSE;
      toggleLabelEl.textContent = "暂停";
    } else {
      toggleBtn.setAttribute("data-playing", "false");
      toggleBtn.setAttribute("aria-pressed", "false");
      toggleIconEl.innerHTML = ICON_PLAY;
      toggleLabelEl.textContent = "播放";
    }
  }

  function applyRadioAction(radioState, triggerAudio) {
    renderRadioState(radioState);
    if (!triggerAudio) {
      return;
    }
    if (radioState.is_playing && radioState.playback_mode === "browser") {
      startBrowserAudio(radioState.stream_url);
    } else {
      stopBrowserAudio();
    }
  }

  function playStation(stationId) {
    requestJson("/api/radio/play", "POST", { station_id: stationId })
      .then(function (data) {
        applyRadioAction(data, true);
      })
      .catch(function () {});
  }

  function togglePlayPause() {
    var endpoint = state.isPlaying ? "/api/radio/pause" : "/api/radio/play";
    var body = state.isPlaying ? null : { station_id: state.lastStationId || "zgzs" };
    requestJson(endpoint, "POST", body)
      .then(function (data) {
        applyRadioAction(data, true);
      })
      .catch(function () {});
  }

  function fetchInitialState() {
    requestJson("/api/radio/state", "GET")
      .then(function (data) {
        applyRadioAction(data, false);
      })
      .catch(function () {
        renderRadioState({ is_playing: false, station_id: null, last_station_id: "zgzs" });
      });
  }

  function bindEvents() {
    for (var i = 0; i < stationButtons.length; i += 1) {
      (function (btn) {
        btn.addEventListener("click", function () {
          var sid = btn.getAttribute("data-station-id");
          playStation(sid);
        });
      })(stationButtons[i]);
    }

    toggleBtn.addEventListener("click", function () {
      togglePlayPause();
    });

    if (audioEl) {
      audioEl.addEventListener("error", function () {
        if (state.isPlaying && state.playbackMode === "browser" && state.stationId) {
          clearReconnectTimer();
          reconnectTimer = window.setTimeout(function () {
            if (state.isPlaying && state.stationId) {
              startBrowserAudio("/api/radio/stream/" + state.stationId);
            }
          }, 3000);
        }
      });
    }
  }

  function scheduleRefresh() {
    // 每 10 分钟刷新一次日历和天气（跨零点后自动切换公历/农历）
    window.setInterval(fetchInfo, 10 * 60 * 1000);
    // 每 30 秒同步一次后端播放状态（例如手机端或语音端切换电台后同步大屏高亮）
    window.setInterval(function () {
      requestJson("/api/radio/state", "GET")
        .then(function (data) {
          var prevPlaying = state.isPlaying;
          var prevStation = state.stationId;
          renderRadioState(data);
          if (data.playback_mode !== "browser" && prevPlaying) {
            stopBrowserAudio();
          } else if (!data.is_playing && prevPlaying) {
            stopBrowserAudio();
          } else if (data.is_playing && data.playback_mode === "browser" && (!prevPlaying || prevStation !== data.station_id)) {
            startBrowserAudio(data.stream_url);
          }
        })
        .catch(function () {});
    }, 30 * 1000);
  }

  function init() {
    lockTouchAndZoom();
    toggleIconEl.innerHTML = ICON_PLAY;
    toggleLabelEl.textContent = "播放";
    bindEvents();
    fetchInfo();
    fetchInitialState();
    scheduleRefresh();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
