(function () {
  "use strict";

  var STATIONS = [
    { id: "zgzs", name: "中国之声" },
    { id: "czxq", name: "潮州戏曲" }
  ];

  var ICON_PLAY =
    '<svg viewBox="0 0 24 24" width="30" height="30" fill="currentColor">' +
    '<path d="M8 5.2c0-.85.94-1.36 1.67-.9l10.2 6.3c.68.42.68 1.38 0 1.8l-10.2 6.3c-.73.45-1.67-.06-1.67-.9V5.2z"></path>' +
    "</svg>";

  var ICON_PAUSE =
    '<svg viewBox="0 0 24 24" width="28" height="28" fill="currentColor">' +
    '<rect x="6" y="4.5" width="4.4" height="15" rx="1.6"></rect>' +
    '<rect x="13.6" y="4.5" width="4.4" height="15" rx="1.6"></rect>' +
    "</svg>";

  var WEATHER_ICONS = {
    sunny:
      '<svg viewBox="0 0 64 64">' +
      '<circle cx="32" cy="32" r="13.5" fill="#D97706"></circle>' +
      '<g stroke="#D97706" stroke-width="4" stroke-linecap="round">' +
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
      '<circle cx="24" cy="24" r="10.5" fill="#D97706"></circle>' +
      '<g stroke="#D97706" stroke-width="3.2" stroke-linecap="round">' +
      '<line x1="24" y1="6" x2="24" y2="10"></line>' +
      '<line x1="8" y1="24" x2="12" y2="24"></line>' +
      '<line x1="12.5" y1="12.5" x2="15.5" y2="15.5"></line>' +
      '<line x1="35.5" y1="12.5" x2="32.5" y2="15.5"></line>' +
      "</g>" +
      '<path d="M21 48h26a10 10 0 0 0 1.4-19.9A13.5 13.5 0 0 0 22.5 24 10.5 10.5 0 0 0 21 48z" fill="#3D3833"></path>' +
      "</svg>",

    cloudy:
      '<svg viewBox="0 0 64 64">' +
      '<path d="M18 47h30a11 11 0 0 0 1.6-21.9A15 15 0 0 0 20.5 21 11.5 11.5 0 0 0 18 47z" fill="#3D3833"></path>' +
      "</svg>",

    rain:
      '<svg viewBox="0 0 64 64">' +
      '<path d="M18 39h29a10 10 0 0 0 1.4-19.9A13.5 13.5 0 0 0 21.5 15 10.5 10.5 0 0 0 18 39z" fill="#2E2A26"></path>' +
      '<g stroke="#6D665E" stroke-width="4" stroke-linecap="round">' +
      '<line x1="22" y1="46" x2="19" y2="55"></line>' +
      '<line x1="33" y1="46" x2="30" y2="55"></line>' +
      '<line x1="44" y1="46" x2="41" y2="55"></line>' +
      "</g></svg>",

    heavy_rain:
      '<svg viewBox="0 0 64 64">' +
      '<path d="M18 38h29a10 10 0 0 0 1.4-19.9A13.5 13.5 0 0 0 21.5 14 10.5 10.5 0 0 0 18 38z" fill="#23201D"></path>' +
      '<g stroke="#4B4640" stroke-width="4.2" stroke-linecap="round">' +
      '<line x1="19" y1="44" x2="15" y2="56"></line>' +
      '<line x1="29" y1="44" x2="25" y2="56"></line>' +
      '<line x1="39" y1="44" x2="35" y2="56"></line>' +
      '<line x1="48" y1="44" x2="44" y2="56"></line>' +
      "</g></svg>",

    thunder:
      '<svg viewBox="0 0 64 64">' +
      '<path d="M18 37h29a10 10 0 0 0 1.4-19.9A13.5 13.5 0 0 0 21.5 13 10.5 10.5 0 0 0 18 37z" fill="#23201D"></path>' +
      '<polygon points="34 38 25 50 32 50 28 60 41 46 34 46" fill="#D97706" stroke="#B45309" stroke-width="1.5" stroke-linejoin="round"></polygon>' +
      "</svg>",

    snow:
      '<svg viewBox="0 0 64 64">' +
      '<path d="M18 38h29a10 10 0 0 0 1.4-19.9A13.5 13.5 0 0 0 21.5 14 10.5 10.5 0 0 0 18 38z" fill="#4A453F"></path>' +
      '<g fill="#7A736A">' +
      '<circle cx="22" cy="48" r="3.6"></circle>' +
      '<circle cx="33" cy="52" r="3.6"></circle>' +
      '<circle cx="44" cy="48" r="3.6"></circle>' +
      "</g></svg>",

    fog:
      '<svg viewBox="0 0 64 64">' +
      '<g stroke="#3D3833" stroke-width="4.8" stroke-linecap="round">' +
      '<line x1="12" y1="22" x2="52" y2="22"></line>' +
      '<line x1="8" y1="33" x2="56" y2="33"></line>' +
      '<line x1="14" y1="44" x2="50" y2="44"></line>' +
      "</g></svg>"
  };

  var state = {
    isPlaying: false,
    stationId: "zgzs",
    lastStationId: "zgzs",
    playbackMode: "browser",
    isSwitching: false
  };

  var gregorianEl = document.getElementById("date-gregorian");
  var lunarEl = document.getElementById("date-lunar");
  var weatherIconEl = document.getElementById("weather-icon");
  var weatherTextEl = document.getElementById("weather-text");

  var vinylDockEl = document.getElementById("vinyl-dock");
  var vinylDiscEl = document.getElementById("vinyl-disc");
  var discStationNameEl = document.getElementById("disc-station-name");
  var altStationBtn = document.getElementById("btn-alt-station");
  var altStationLabelEl = document.getElementById("alt-station-label");
  var playToggleBtn = document.getElementById("btn-play-toggle");
  var toggleIconEl = document.getElementById("toggle-icon");
  var playStatusTextEl = document.getElementById("play-status-text");
  var dotButtons = document.querySelectorAll(".disc-dot");
  var audioEl = document.getElementById("radio-audio");

  var isDemoMode = window.location.search.indexOf("demo=1") !== -1;
  var reconnectTimer = null;
  var switchTimer = null;

  var dragState = {
    active: false,
    pointerId: null,
    startX: 0,
    startY: 0,
    deltaX: 0,
    lockedHorizontal: false
  };

  function getStationIndex(stationId) {
    for (var i = 0; i < STATIONS.length; i += 1) {
      if (STATIONS[i].id === stationId) {
        return i;
      }
    }
    return 0;
  }

  function getStationMeta(stationId) {
    return STATIONS[getStationIndex(stationId)];
  }

  function getAltStationMeta(stationId) {
    var idx = getStationIndex(stationId);
    return STATIONS[(idx + 1) % STATIONS.length];
  }

  function prefersReducedMotion() {
    return Boolean(
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    );
  }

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

    var iconKey = weather.icon && WEATHER_ICONS[weather.icon] ? weather.icon : "sunny";
    weatherIconEl.innerHTML = WEATHER_ICONS[iconKey];

    if (typeof weather.temp_low === "number" && typeof weather.temp_high === "number") {
      weatherTextEl.textContent = weather.temp_low + "°~" + weather.temp_high + "°";
    } else if (weather.display_text) {
      weatherTextEl.textContent = weather.display_text;
    }
  }

  function fetchInfo() {
    requestJson("/api/info", "GET")
      .then(renderInfo)
      .catch(function () {});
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
    audioEl.src = url + sep + "_t=" + String(Date.now());
    var playPromise = audioEl.play();
    if (playPromise && typeof playPromise.catch === "function") {
      playPromise.catch(function () {});
    }
  }

  function renderDiscVisuals(stationId, isPlaying) {
    var current = getStationMeta(stationId);
    var alt = getAltStationMeta(current.id);

    vinylDiscEl.setAttribute("data-station-id", current.id);
    vinylDiscEl.setAttribute("data-playing", isPlaying ? "true" : "false");
    discStationNameEl.textContent = current.name;

    altStationBtn.setAttribute("data-station-id", alt.id);
    altStationBtn.setAttribute("aria-label", "切换至" + alt.name);
    altStationLabelEl.textContent = alt.name;

    playToggleBtn.setAttribute("data-playing", isPlaying ? "true" : "false");
    playToggleBtn.setAttribute("aria-label", (isPlaying ? "暂停" : "播放") + current.name);
    toggleIconEl.innerHTML = isPlaying ? ICON_PAUSE : ICON_PLAY;
    playStatusTextEl.textContent = isPlaying ? "正在播放..." : "点击播放";

    for (var i = 0; i < dotButtons.length; i += 1) {
      var dot = dotButtons[i];
      var isCur = dot.getAttribute("data-station-id") === current.id;
      if (isCur) {
        dot.classList.add("is-current");
        dot.setAttribute("aria-selected", "true");
      } else {
        dot.classList.remove("is-current");
        dot.setAttribute("aria-selected", "false");
      }
    }
  }

  function renderRadioState(radioState) {
    state.isPlaying = Boolean(radioState.is_playing);
    state.lastStationId = radioState.last_station_id || state.lastStationId || "zgzs";
    state.stationId = radioState.station_id || state.lastStationId || "zgzs";
    state.playbackMode = radioState.playback_mode || "browser";

    renderDiscVisuals(state.stationId, state.isPlaying);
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

  function clearDiscAnimClasses() {
    vinylDiscEl.classList.remove(
      "is-dragging",
      "is-snapping",
      "is-leaving-left",
      "is-leaving-right",
      "is-entering-from-left",
      "is-entering-from-right",
      "is-settling"
    );
    vinylDiscEl.style.transform = "";
    vinylDiscEl.style.opacity = "";
  }

  function animateDiscSwap(direction, targetStationId, onComplete) {
    if (switchTimer !== null) {
      window.clearTimeout(switchTimer);
      switchTimer = null;
    }

    if (prefersReducedMotion()) {
      clearDiscAnimClasses();
      renderDiscVisuals(targetStationId, true);
      if (typeof onComplete === "function") {
        onComplete();
      }
      return;
    }

    state.isSwitching = true;
    clearDiscAnimClasses();
    vinylDiscEl.style.transform = "";

    var leaveClass = direction === "left" ? "is-leaving-left" : "is-leaving-right";
    var enterClass = direction === "left" ? "is-entering-from-right" : "is-entering-from-left";

    // 第一阶段：当前光碟向滑动方向旋转飞出
    void vinylDiscEl.offsetWidth;
    vinylDiscEl.classList.add(leaveClass);

    switchTimer = window.setTimeout(function () {
      // 第二阶段：切换新光碟内容，并置于反方向准备滑入
      clearDiscAnimClasses();
      renderDiscVisuals(targetStationId, true);
      vinylDiscEl.classList.add(enterClass);
      void vinylDiscEl.offsetWidth;

      // 第三阶段：平滑旋入中央卡位
      window.requestAnimationFrame(function () {
        vinylDiscEl.classList.remove(enterClass);
        vinylDiscEl.classList.add("is-settling");
        switchTimer = window.setTimeout(function () {
          clearDiscAnimClasses();
          state.isSwitching = false;
          if (typeof onComplete === "function") {
            onComplete();
          }
        }, 320);
      });
    }, 200);
  }

  function switchStation(targetStationId, direction) {
    if (state.isSwitching) {
      return;
    }
    var targetId = targetStationId || getAltStationMeta(state.stationId).id;
    if (targetId === state.stationId && state.isPlaying) {
      return;
    }
    var dir = direction || (getStationIndex(targetId) > getStationIndex(state.stationId) ? "left" : "right");

    state.stationId = targetId;
    state.lastStationId = targetId;
    state.isPlaying = true;

    animateDiscSwap(dir, targetId);

    requestJson("/api/radio/play", "POST", { station_id: targetId })
      .then(function (data) {
        applyRadioAction(data, true);
      })
      .catch(function () {});
  }

  function togglePlayPause() {
    var endpoint = state.isPlaying ? "/api/radio/pause" : "/api/radio/play";
    var body = state.isPlaying ? null : { station_id: state.stationId || state.lastStationId || "zgzs" };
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

  function onDragStart(clientX, clientY, pointerId, target) {
    if (state.isSwitching) {
      return;
    }
    // 点击中心按钮或副台按钮时不抢占点击交互
    if (target && target.closest && target.closest("button")) {
      return;
    }
    dragState.active = true;
    dragState.pointerId = pointerId;
    dragState.startX = clientX;
    dragState.startY = clientY;
    dragState.deltaX = 0;
    dragState.lockedHorizontal = false;
  }

  function onDragMove(clientX, clientY) {
    if (!dragState.active) {
      return;
    }
    var dx = clientX - dragState.startX;
    var dy = clientY - dragState.startY;
    if (!dragState.lockedHorizontal) {
      if (Math.abs(dx) < 8 && Math.abs(dy) < 8) {
        return;
      }
      if (Math.abs(dy) > Math.abs(dx)) {
        dragState.active = false;
        return;
      }
      dragState.lockedHorizontal = true;
      vinylDiscEl.classList.remove("is-snapping");
      vinylDiscEl.classList.add("is-dragging");
    }

    dragState.deltaX = dx;
    if (!prefersReducedMotion()) {
      var clamped = Math.max(-90, Math.min(90, dx * 0.65));
      var rot = clamped * 0.16;
      vinylDiscEl.style.transform = "translate3d(" + clamped + "px, 0, 0) rotate(" + rot + "deg)";
    }
  }

  function onDragEnd() {
    if (!dragState.active) {
      return;
    }
    var wasHorizontal = dragState.lockedHorizontal;
    var dx = dragState.deltaX;
    dragState.active = false;
    dragState.pointerId = null;
    dragState.lockedHorizontal = false;
    dragState.deltaX = 0;

    if (!wasHorizontal) {
      return;
    }

    vinylDiscEl.classList.remove("is-dragging");

    if (Math.abs(dx) >= 42) {
      var dir = dx < 0 ? "left" : "right";
      var nextStation = getAltStationMeta(state.stationId);
      switchStation(nextStation.id, dir);
    } else {
      vinylDiscEl.classList.add("is-snapping");
      vinylDiscEl.style.transform = "";
      window.setTimeout(function () {
        vinylDiscEl.classList.remove("is-snapping");
      }, 250);
    }
  }

  function bindEvents() {
    playToggleBtn.addEventListener("click", function () {
      togglePlayPause();
    });

    altStationBtn.addEventListener("click", function () {
      var targetId = altStationBtn.getAttribute("data-station-id");
      switchStation(targetId, "left");
    });

    for (var i = 0; i < dotButtons.length; i += 1) {
      (function (dot) {
        dot.addEventListener("click", function () {
          var targetId = dot.getAttribute("data-station-id");
          if (targetId && targetId !== state.stationId) {
            var dir = getStationIndex(targetId) > getStationIndex(state.stationId) ? "left" : "right";
            switchStation(targetId, dir);
          } else if (!state.isPlaying) {
            togglePlayPause();
          }
        });
      })(dotButtons[i]);
    }

    // 统一支持触摸与鼠标拖拽（优先 Pointer Events，兼容旧版 WebView Touch Events）
    if (window.PointerEvent) {
      vinylDockEl.addEventListener("pointerdown", function (e) {
        if (e.button !== undefined && e.button !== 0) {
          return;
        }
        onDragStart(e.clientX, e.clientY, e.pointerId, e.target);
      });
      window.addEventListener("pointermove", function (e) {
        if (dragState.active && (dragState.pointerId === null || e.pointerId === dragState.pointerId)) {
          onDragMove(e.clientX, e.clientY);
        }
      });
      window.addEventListener("pointerup", function (e) {
        if (dragState.active && (dragState.pointerId === null || e.pointerId === dragState.pointerId)) {
          onDragEnd();
        }
      });
      window.addEventListener("pointercancel", onDragEnd);
    } else {
      vinylDockEl.addEventListener(
        "touchstart",
        function (e) {
          if (e.touches && e.touches.length === 1) {
            onDragStart(e.touches[0].clientX, e.touches[0].clientY, null, e.target);
          }
        },
        { passive: true }
      );
      vinylDockEl.addEventListener(
        "touchmove",
        function (e) {
          if (e.touches && e.touches.length === 1) {
            onDragMove(e.touches[0].clientX, e.touches[0].clientY);
          }
        },
        { passive: true }
      );
      vinylDockEl.addEventListener("touchend", onDragEnd);
      vinylDockEl.addEventListener("touchcancel", onDragEnd);
    }

    // 键盘辅助：左右方向键切换光碟电台
    document.addEventListener("keydown", function (e) {
      if (e.key === "ArrowLeft") {
        e.preventDefault();
        switchStation(getAltStationMeta(state.stationId).id, "right");
      } else if (e.key === "ArrowRight") {
        e.preventDefault();
        switchStation(getAltStationMeta(state.stationId).id, "left");
      }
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
    window.setInterval(fetchInfo, 10 * 60 * 1000);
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
