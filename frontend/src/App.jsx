import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  MapContainer,
  TileLayer,
  Marker,
  Pane,
  Polygon,
  useMap,
} from "react-leaflet";
import { BookHeart, CalendarDays, ChevronDown, Clock3, ExternalLink, Heart, LogOut, MapPin, Search, ShieldCheck, SlidersHorizontal, UserRound, X } from "lucide-react";
import L from "leaflet";
import "leaflet.markercluster";
import "leaflet.markercluster/dist/MarkerCluster.css";
import "leaflet.markercluster/dist/MarkerCluster.Default.css";
import hanoiBoundary from "./assets/hanoi-boundary.json";
import DinosaurCompanion from "./components/DinosaurCompanion.jsx";
import MintBlob from "./components/MintBlob.jsx";
import PersonalMapLayer from "./components/PersonalMapLayer.jsx";
import MemoryJournalPanel from "./components/MemoryJournalPanel.jsx";
import PlaceImage from "./components/PlaceImage.jsx";
import { mapDecorationGroups, stickerDimensions } from "./map/decorations.js";
import {
  createAssistantFocusRequest,
  createAssistantFocusRequestForPlaces,
  isNewAssistantFocusRequest,
} from "./utils/assistantLogic.js";
import {
  addFavorite,
  getCategories,
  getCurrentUser,
  getEvents,
  getEventSchedules,
  getFavorites,
  getExplorationHistory,
  getPersonalPlaces,
  getDiaryEntries,
  createPersonalPlace,
  updatePersonalPlace,
  deletePersonalPlace,
  createDiaryEntry,
  updateDiaryEntry,
  deleteDiaryEntry,
  IS_STATIC_DEMO_MODE,
  getPlaceTags,
  getPlaces,
  getTags,
  logout,
  recordPlaceVisit,
  removeFavorite,
  STATIC_DEMO_NOTICE,
} from "./services/api.js";
import "leaflet/dist/leaflet.css";
import "./App.css";

const HANOI_BOUNDS = L.latLngBounds([20.564756, 105.28695], [21.384203, 106.018302]);
const OUTSIDE_MASK = [
  [25, 100],
  [25, 111],
  [17, 111],
  [17, 100],
];
const APP_BASE_URL = import.meta.env.BASE_URL;
const APP_BASE_PATH = APP_BASE_URL.endsWith("/") ? APP_BASE_URL : `${APP_BASE_URL}/`;
let eventCatalogRequest = null;

function isAdminRoute() {
  return window.location.hash === "#admin" ||
    window.location.pathname === `${APP_BASE_PATH}admin` ||
    window.location.pathname === `${APP_BASE_PATH}admin/`;
}

const AuthDialog = lazy(() => import("./components/AuthDialog.jsx"));
const PlaceReviews = lazy(() => import("./components/PlaceReviews.jsx"));
const ProfilePage = lazy(() => import("./pages/ProfilePage.jsx"));
const AdminPage = lazy(() => import("./pages/AdminPage.jsx"));
const AdminAccessDenied = lazy(() =>
  import("./pages/AdminPage.jsx").then((module) => ({
    default: module.AdminAccessDenied,
  }))
);

function getSharedEventCatalog() {
  if (!eventCatalogRequest) {
    eventCatalogRequest = getEvents().catch((requestError) => {
      eventCatalogRequest = null;
      throw requestError;
    });
  }
  return eventCatalogRequest;
}

const hanoiPinIcon = L.divIcon({
  className: "place-marker-wrapper",
  html: `
    <div class="place-marker">
      <svg viewBox="0 0 48 58" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
        <path d="M24 2C11.85 2 2 11.85 2 24c0 13.6 22 32 22 32s22-18.4 22-32C46 11.85 36.15 2 24 2Z" fill="#FF789D" stroke="#FFF9EA" stroke-width="2"/>
        <circle cx="24" cy="22" r="16.5" fill="#F8E5A9" stroke="#B9584E" stroke-width="1.2"/>
        <g transform="translate(8 6) scale(.32)" fill="#FF789D">
          <circle cx="50" cy="50" r="44" fill="none" stroke="#FF789D" stroke-width="4.3"/>
          <path d="m39 27 4-9h14l4 9h-6l-1-4h-8l-1 4h-6Zm-10 5 5 5h32l5-5-4-4-4 5H37l-4-5-4 4Zm-5 10 8 8h10v16h-7v5h30v-5h-7V50h10l8-8-5-5-7 7H36l-7-7-5 5Zm15 24h22v26h-6V73H45v19h-6V66Z"/>
        </g>
      </svg>
    </div>
  `,
  iconSize: [40, 48],
  iconAnchor: [20, 46],
});

const mapStickers = mapDecorationGroups.flatMap(({ items }) =>
  items.map((sticker) => {
    const [width, height] = stickerDimensions[sticker.size];
    const icon = L.divIcon({
      className: `map-sticker-wrapper map-sticker-wrapper--${sticker.size}`,
      html: `
        <span class="map-sticker-art" style="--sticker-tilt: ${sticker.tilt ?? 0}deg">
          <img
            class="map-sticker-image"
            src="${import.meta.env.BASE_URL}stickers/${sticker.art}.svg"
            alt=""
            aria-hidden="true"
            draggable="false"
          />
        </span>
      `,
      iconSize: [width, height],
      iconAnchor: [width / 2, height - 4],
    });

    return { ...sticker, icon };
  })
);

function DecorativeMapStickers() {
  return (
    <Pane name="stickerPane" style={{ zIndex: 550, pointerEvents: "none" }}>
      {mapStickers.map((sticker) => (
        <Marker
          key={sticker.id}
          position={sticker.position}
          icon={sticker.icon}
          interactive={false}
          keyboard={false}
        />
      ))}
    </Pane>
  );
}

function MapController({ selectedPlace, resultPlaces, hasSearchCriteria, assistantFocusRequest }) {
  const map = useMap();
  const initialBoundsApplied = useRef(false);
  const handledAssistantFocusRequestId = useRef(null);
  const assistantFocusSnapshot = useRef(null);
  const lastSelectedPlaceId = useRef(null);

  useEffect(() => {
    if (!initialBoundsApplied.current) {
      map.fitBounds(HANOI_BOUNDS, { padding: [36, 36], maxZoom: 11 });
      initialBoundsApplied.current = true;
    }
  }, [map]);

  useEffect(() => {
    if (!hasSearchCriteria) return;
    const focusSnapshot = assistantFocusSnapshot.current;
    if (
      assistantFocusRequest &&
      assistantFocusRequest.requestId === handledAssistantFocusRequestId.current &&
      focusSnapshot?.requestId === assistantFocusRequest.requestId &&
      focusSnapshot.resultPlaces === resultPlaces
    ) return;

    const paddedCoordinates = resultPlaces
      .map((place) => [place.latitude, place.longitude])
      .filter(([latitude, longitude]) =>
        Number.isFinite(latitude) && Number.isFinite(longitude)
      );
    if (paddedCoordinates.length === 0) return;

    const topPadding = window.innerWidth <= 600 ? 76 : 92;
    const sidePadding = window.innerWidth <= 600 ? 24 : 56;
    const fitOptions = {
      paddingTopLeft: [sidePadding, topPadding],
      paddingBottomRight: [sidePadding, 72],
      animate: true,
      duration: 0.55,
    };

    if (paddedCoordinates.length === 1) {
      const [latitude, longitude] = paddedCoordinates[0];
      map.fitBounds(
        [
          [latitude - 0.004, longitude - 0.004],
          [latitude + 0.004, longitude + 0.004],
        ],
        { ...fitOptions, maxZoom: 16 }
      );
    } else {
      map.fitBounds(L.latLngBounds(paddedCoordinates), {
        ...fitOptions,
        maxZoom: 15,
      });
    }
  }, [map, resultPlaces, hasSearchCriteria, assistantFocusRequest]);

  useEffect(() => {
    if (!selectedPlace) {
      lastSelectedPlaceId.current = null;
      return;
    }
    const selectedId = String(selectedPlace.id);
    const selectionWasAlreadyHandled = lastSelectedPlaceId.current === selectedId;
    lastSelectedPlaceId.current = selectedId;
    if (resultPlaces.length !== 1) return;
    const assistantRequestMatches = assistantFocusRequest &&
      String(assistantFocusRequest.placeId) === selectedId;
    const assistantRequestIsPending = assistantRequestMatches &&
      isNewAssistantFocusRequest(assistantFocusRequest, handledAssistantFocusRequestId.current);
    if (assistantRequestIsPending || (assistantRequestMatches && selectionWasAlreadyHandled)) return;
    map.flyTo(
      [selectedPlace.latitude, selectedPlace.longitude],
      16,
      { duration: 0.45 }
    );
  }, [selectedPlace, resultPlaces.length, map, assistantFocusRequest]);

  useEffect(() => {
    if (!isNewAssistantFocusRequest(assistantFocusRequest, handledAssistantFocusRequestId.current)) return;
    if (!selectedPlace || String(selectedPlace.id) !== String(assistantFocusRequest.placeId)) return;

    const latitude = Number(selectedPlace.latitude);
    const longitude = Number(selectedPlace.longitude);
    if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) return;

    handledAssistantFocusRequestId.current = assistantFocusRequest.requestId;
    assistantFocusSnapshot.current = {
      requestId: assistantFocusRequest.requestId,
      resultPlaces,
    };
    map.flyTo([latitude, longitude], 16, { duration: 0.45 });
  }, [assistantFocusRequest, resultPlaces, selectedPlace, map]);

  return null;
}

function PlaceMarkerCluster({ places, onSelect }) {
  const map = useMap();
  const onSelectRef = useRef(onSelect);

  useEffect(() => {
    onSelectRef.current = onSelect;
  }, [onSelect]);

  useEffect(() => {
    const clusterGroup = L.markerClusterGroup({
      chunkedLoading: true,
      showCoverageOnHover: false,
      spiderfyOnMaxZoom: true,
      spiderfyDistanceMultiplier: 1.25,
      zoomToBoundsOnClick: true,
      removeOutsideVisibleBounds: true,
      maxClusterRadius: window.innerWidth <= 600 ? 48 : 42,
      disableClusteringAtZoom: 17,
      iconCreateFunction(cluster) {
        const count = cluster.getChildCount();
        return L.divIcon({
          className: "place-cluster-wrapper",
          html: `<div class="place-cluster"><span>${count}</span></div>`,
          iconSize: [44, 44],
          iconAnchor: [22, 22],
        });
      },
    });

    places.forEach((place) => {
      const marker = L.marker([place.latitude, place.longitude], {
        icon: hanoiPinIcon,
      });
      marker.on("add", () => {
        marker.getElement()?.setAttribute("aria-label", place.name);
      });
      marker.on("click", () => onSelectRef.current(place));
      clusterGroup.addLayer(marker);
    });

    clusterGroup.addTo(map);
    return () => {
      map.removeLayer(clusterGroup);
    };
  }, [map, places]);

  return null;
}

function getValue(place, ...keys) {
  for (const key of keys) {
    const value = place[key];
    if (value !== undefined && value !== null && value !== "") return value;
  }
  return "";
}

function normalizeSearchText(value) {
  return String(value ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/gi, "d")
    .toLocaleLowerCase("vi");
}

function normalizeTime(value) {
  if (value === null || value === undefined || String(value).trim() === "") {
    return "Chưa cập nhật";
  }

  let hours;
  let minutes;
  if (typeof value === "number" && Number.isFinite(value)) {
    if (value < 0 || value >= 24 * 60 * 60) return "Chưa cập nhật";
    hours = Math.floor(value / 3600);
    minutes = Math.floor((value % 3600) / 60);
  } else {
    const text = String(value).trim();
    const clockMatch = text.match(/^(\d{1,2}):(\d{2})(?::(\d{2}))?$/);
    const durationMatch = text.match(/^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?$/i);

    if (clockMatch) {
      hours = Number(clockMatch[1]);
      minutes = Number(clockMatch[2]);
      if (Number(clockMatch[3] ?? 0) >= 60) return "Chưa cập nhật";
    } else if (durationMatch && durationMatch.slice(1).some(Boolean)) {
      hours = Number(durationMatch[1] ?? 0);
      minutes = Number(durationMatch[2] ?? 0);
      const seconds = Number(durationMatch[3] ?? 0);
      if (seconds >= 60) return "Chưa cập nhật";
    } else {
      return "Chưa cập nhật";
    }
  }

  if (hours < 0 || hours > 23 || minutes < 0 || minutes > 59) {
    return "Chưa cập nhật";
  }
  return `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}`;
}

function parseScheduleDate(value) {
  if (typeof value !== "string") return null;
  const match = value.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!match) return null;
  const date = new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]));
  return date.getFullYear() === Number(match[1]) &&
    date.getMonth() === Number(match[2]) - 1 &&
    date.getDate() === Number(match[3])
    ? date
    : null;
}

function formatScheduleDate(date) {
  const day = String(date.getDate()).padStart(2, "0");
  const month = String(date.getMonth() + 1).padStart(2, "0");
  return `${day}/${month}/${date.getFullYear()}`;
}

function groupEventSchedules(schedules) {
  const groups = new Map();

  schedules.forEach((schedule, index) => {
    const startDateValue = schedule.Start_date ?? schedule.start_date ?? "";
    const endDateValue = schedule.End_date ?? schedule.end_date ?? "";
    const startTime = normalizeTime(schedule.Start_time ?? schedule.start_time);
    const endTime = normalizeTime(schedule.End_time ?? schedule.end_time);
    const day = String(schedule.Day_of_week ?? schedule.day_of_week ?? "").trim();
    const key = [
      startDateValue,
      endDateValue,
      startTime,
      endTime,
      day ? "weekday-schedule" : "date-schedule",
    ].join("|");
    let group = groups.get(key);

    if (!group) {
      group = { schedule, days: [], ids: [] };
      groups.set(key, group);
    }

    if (day && !group.days.includes(day)) group.days.push(day);
    group.ids.push(schedule.Schedule_id ?? schedule.schedule_id ?? index);
  });

  return [...groups.values()].map((group) => ({
    ...group,
    key: group.ids.join("-"),
  }));
}

function formatScheduleDetails(schedule, days = []) {
  const startDate = parseScheduleDate(schedule.Start_date ?? schedule.start_date);
  const endDate = parseScheduleDate(schedule.End_date ?? schedule.end_date);
  const dateLabel = startDate && endDate
    ? startDate.getTime() === endDate.getTime()
      ? formatScheduleDate(startDate)
      : `${formatScheduleDate(startDate)} – ${formatScheduleDate(endDate)}`
    : startDate || endDate
      ? formatScheduleDate(startDate ?? endDate)
      : "";
  const dayLabel = (days.length > 0
    ? days
    : [schedule.Day_of_week ?? schedule.day_of_week].filter(Boolean)
  ).join(", ");
  const startTime = normalizeTime(schedule.Start_time ?? schedule.start_time);
  const endTime = normalizeTime(schedule.End_time ?? schedule.end_time);
  const validStartTime = startTime === "Chưa cập nhật" ? "" : startTime;
  const validEndTime = endTime === "Chưa cập nhật" ? "" : endTime;
  const timeLabel = validStartTime && validEndTime
    ? `${validStartTime}–${validEndTime}`
    : validStartTime
      ? `Từ ${validStartTime}`
      : validEndTime
        ? `Đến ${validEndTime}`
        : "";
  const details = [dayLabel, dateLabel, timeLabel].filter(Boolean);

  if (details.length > 0) {
    if (!timeLabel) details.push("Chưa cập nhật giờ");
    return details.join(" · ");
  }
  return "Chưa cập nhật thời gian";
}

function normalizeTags(value) {
  if (Array.isArray(value)) return value;
  if (typeof value !== "string" || !value.trim()) return [];
  return value.split(",").map((name) => ({ Name: name.trim() })).filter((tag) => tag.Name);
}

function formatPrice(place) {
  const minPrice = getValue(place, "Min_price", "min_price");
  const maxPrice = getValue(place, "Max_price", "max_price");
  const formatAmount = (value) => (Number(value) * 1000).toLocaleString("vi-VN");

  if (minPrice === "" && maxPrice === "") {
    const price = getValue(place, "Price", "price");
    if (price === "") return "";
    const amount = Number(price);
    if (!Number.isFinite(amount)) return String(price);
    return amount === 0 ? "Miễn phí" : `${formatAmount(amount)} đ`;
  }
  if (
    minPrice !== "" &&
    maxPrice !== "" &&
    Number(minPrice) === 0 &&
    Number(maxPrice) === 0
  ) {
    return "Miễn phí";
  }
  if (minPrice === "") return `Tối đa ${formatAmount(maxPrice)} đ`;
  if (maxPrice === "") return `Từ ${formatAmount(minPrice)} đ`;
  return `${formatAmount(minPrice)} – ${formatAmount(maxPrice)} đ`;
}

function App() {
  const [usingMapTileFallback, setUsingMapTileFallback] = useState(false);
  const mapTileErrorCountRef = useRef(0);
  const [places, setPlaces] = useState([]);
  const [categories, setCategories] = useState([]);
  const [tags, setTags] = useState([]);
  const [keyword, setKeyword] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [tagId, setTagId] = useState("");
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [filterDataError, setFilterDataError] = useState("");
  const [placeTagData, setPlaceTagData] = useState({ placeId: null, tags: [] });
  const [detailTab, setDetailTab] = useState("intro");
  const [eventCatalog, setEventCatalog] = useState({ status: "loading", data: [], error: "" });
  const [placeEvents, setPlaceEvents] = useState({ placeId: null, status: "idle", data: [], error: "" });
  const eventScheduleCache = useRef(new Map());
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [accountOpen, setAccountOpen] = useState(false);
  const accountAreaRef = useRef(null);
  const accountButtonRef = useRef(null);
  const [authMode, setAuthMode] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);
  const [selectedPlaceId, setSelectedPlaceId] = useState(null);
  const [assistantFocusRequest, setAssistantFocusRequest] = useState(null);
  const assistantFocusSequenceRef = useRef(0);
  const pendingAssistantRecommendationsRef = useRef(null);
  const personalMemoryLoadPromiseRef = useRef(Promise.resolve());
  const personalMemoryLoadControllerRef = useRef(null);
  const [currentUser, setCurrentUser] = useState(null);
  const [companionNotice, setCompanionNotice] = useState(null);
  const [personalPlaces, setPersonalPlaces] = useState([]);
  const [diaryEntries, setDiaryEntries] = useState([]);
  const [memoryPanelOpen, setMemoryPanelOpen] = useState(false);
  const [memoryLoadError, setMemoryLoadError] = useState("");
  const [memoryActivityError, setMemoryActivityError] = useState("");
  const [placingMemory, setPlacingMemory] = useState(false);
  const [pendingMemoryCoordinates, setPendingMemoryCoordinates] = useState(null);
  const [selectedPersonalPlaceId, setSelectedPersonalPlaceId] = useState(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [favoriteIds, setFavoriteIds] = useState(() => new Set());
  const [favoritePlaces, setFavoritePlaces] = useState([]);
  const [visitedPlaces, setVisitedPlaces] = useState([]);
  const [adminOpen, setAdminOpen] = useState(() => !IS_STATIC_DEMO_MODE && isAdminRoute());
  const [accountError, setAccountError] = useState(() => (
    IS_STATIC_DEMO_MODE && isAdminRoute()
      ? "Trang quản trị cần backend và không hoạt động trong bản demo tĩnh."
      : ""
  ));

  function loadPersonalMemories() {
    personalMemoryLoadControllerRef.current?.abort();
    const controller = new AbortController();
    personalMemoryLoadControllerRef.current = controller;
    setMemoryLoadError("");
    const loadPromise = Promise.all([
      getPersonalPlaces({ signal: controller.signal }),
      getDiaryEntries({ signal: controller.signal }),
    ])
      .then(([placeResponse, diaryResponse]) => {
        if (controller.signal.aborted) return;
        setPersonalPlaces(Array.isArray(placeResponse.data) ? placeResponse.data : []);
        setDiaryEntries(Array.isArray(diaryResponse.data) ? diaryResponse.data : []);
        setMemoryLoadError("");
      })
      .catch((requestError) => {
        if (!controller.signal.aborted && requestError.name !== "AbortError") {
          setMemoryLoadError(requestError.message || "Chưa tải được sổ kỷ niệm.");
          console.error("Unable to load personal memories", requestError);
        }
      });
    personalMemoryLoadPromiseRef.current = loadPromise;
    return loadPromise;
  }

  useEffect(() => {
    function syncAdminRoute() {
      const adminRouteRequested = isAdminRoute();
      if (IS_STATIC_DEMO_MODE && adminRouteRequested) {
        setAccountError("Trang quản trị cần backend và không hoạt động trong bản demo tĩnh.");
        setAdminOpen(false);
        return;
      }
      setAdminOpen(adminRouteRequested);
    }
    window.addEventListener("popstate", syncAdminRoute);
    window.addEventListener("hashchange", syncAdminRoute);
    return () => {
      window.removeEventListener("popstate", syncAdminRoute);
      window.removeEventListener("hashchange", syncAdminRoute);
    };
  }, []);

  useEffect(() => {
    if (!accountOpen) return undefined;

    function closeOnOutsidePointer(event) {
      if (!accountAreaRef.current?.contains(event.target)) setAccountOpen(false);
    }
    function closeOnEscape(event) {
      if (event.key !== "Escape") return;
      setAccountOpen(false);
      accountButtonRef.current?.focus();
    }

    document.addEventListener("pointerdown", closeOnOutsidePointer);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("pointerdown", closeOnOutsidePointer);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, [accountOpen]);

  useEffect(() => {
    getCurrentUser()
      .then((user) => {
        setCurrentUser(user);
        if (user?.user_id != null) void loadPersonalMemories();
      })
      .catch(() => setCurrentUser(null))
      .finally(() => setAuthChecked(true));
  }, []);

  useEffect(() => {
    if (!currentUser) return undefined;

    function handleExpiredSession() {
      personalMemoryLoadControllerRef.current?.abort();
      personalMemoryLoadControllerRef.current = null;
      personalMemoryLoadPromiseRef.current = Promise.resolve();
      setCurrentUser(null);
      setFavoriteIds(new Set());
      setFavoritePlaces([]);
      setVisitedPlaces([]);
      setPersonalPlaces([]);
      setDiaryEntries([]);
      setSelectedPersonalPlaceId(null);
      setPendingMemoryCoordinates(null);
      setPlacingMemory(false);
      setMemoryPanelOpen(false);
      setProfileOpen(false);
      setAccountError("Phiên đăng nhập đã hết hạn. Đăng nhập lại để tiếp tục dùng các chức năng tài khoản.");
      setAuthMode("login");
    }

    window.addEventListener("hcd:auth-expired", handleExpiredSession);
    return () => window.removeEventListener("hcd:auth-expired", handleExpiredSession);
  }, [currentUser]);

  useEffect(() => {
    if (!currentUser) {
      return undefined;
    }
    const controller = new AbortController();
    getFavorites({ signal: controller.signal })
      .then((result) => {
        const savedPlaces = Array.isArray(result.data) ? result.data : [];
        setFavoritePlaces(savedPlaces);
        setFavoriteIds(new Set(savedPlaces.map((place) => String(place.place_id))));
      })
      .catch((requestError) => {
        if (requestError.name !== "AbortError") {
          setMemoryActivityError(requestError.message || "Chưa tải được địa điểm đã lưu.");
          console.error("Unable to load saved places", requestError);
        }
      });
    getExplorationHistory({ signal: controller.signal })
      .then((result) => setVisitedPlaces(Array.isArray(result.data) ? result.data : []))
      .catch((requestError) => {
        if (requestError.name !== "AbortError") {
          setMemoryActivityError(requestError.message || "Chưa tải được hành trình đã ghé thăm.");
          console.error("Unable to load exploration history", requestError);
        }
      });
    return () => controller.abort();
  }, [currentUser]);

  useEffect(() => {
    if (!currentUser || selectedPlaceId == null) return;
    const controller = new AbortController();
    let active = true;
    recordPlaceVisit(selectedPlaceId, { signal: controller.signal })
      .then(() => getExplorationHistory({ signal: controller.signal }))
      .then((result) => {
        if (active) setVisitedPlaces(Array.isArray(result.data) ? result.data : []);
      })
      .catch((requestError) => {
        if (requestError.name === "AbortError") return;
      console.error("Unable to record the explored place", requestError);
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [currentUser, selectedPlaceId]);

  // Tải dữ liệu địa điểm và các lựa chọn lọc từ Backend.
  useEffect(() => {
    const controller = new AbortController();
    getPlaces({}, { signal: controller.signal })
      .then((list) => {
        setPlaces(list);
        setError("");
      })
      .catch((requestError) => {
        if (requestError.name !== "AbortError") {
          setError("Chưa kết nối được với máy chủ dữ liệu.");
          console.error(requestError);
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    Promise.allSettled([
      getCategories({ signal: controller.signal }),
      getTags({ signal: controller.signal }),
    ]).then(([categoryResult, tagResult]) => {
      if (controller.signal.aborted) return;

      const failedLists = [];
      if (categoryResult.status === "fulfilled") setCategories(categoryResult.value);
      else failedLists.push("danh mục");
      if (tagResult.status === "fulfilled") setTags(tagResult.value);
      else failedLists.push("đặc điểm");
      setFilterDataError(
        failedLists.length > 0
          ? `Không tải được ${failedLists.join(" và ")} từ máy chủ.`
          : ""
      );
    });

    return () => controller.abort();
  }, []);

  useEffect(() => {
    let active = true;
    getSharedEventCatalog()
      .then((data) => {
        if (active) {
          setEventCatalog({ status: "loaded", data: Array.isArray(data) ? data : [], error: "" });
        }
      })
      .catch((requestError) => {
        if (active && requestError.name !== "AbortError") {
          setEventCatalog({
            status: "error",
            data: [],
            error: requestError.message || "Không thể tải danh sách sự kiện.",
          });
        }
      });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (selectedPlaceId == null) return undefined;
    const controller = new AbortController();
    getPlaceTags(selectedPlaceId, { signal: controller.signal })
      .then((placeTags) => setPlaceTagData({ placeId: selectedPlaceId, tags: placeTags }))
      .catch((requestError) => {
        if (requestError.name !== "AbortError") {
          console.error("Unable to load place characteristics", requestError);
        }
      });
    return () => controller.abort();
  }, [selectedPlaceId]);

  useEffect(() => {
    if (selectedPlaceId == null || detailTab !== "events" || eventCatalog.status !== "loaded") {
      return undefined;
    }

    const placeId = String(selectedPlaceId);
    const controller = new AbortController();
    const matchingEvents = eventCatalog.data.filter(
      (event) => String(event.Place_id ?? event.place_id ?? "") === placeId
    );
    if (matchingEvents.length === 0) return () => controller.abort();

    Promise.all(matchingEvents.map(async (event) => {
      const eventId = String(event.Event_id ?? event.event_id ?? "");
      let schedules = eventScheduleCache.current.get(eventId);
      if (!schedules) {
        schedules = await getEventSchedules(eventId, { signal: controller.signal });
        schedules = Array.isArray(schedules) ? schedules : [];
        if (!controller.signal.aborted) eventScheduleCache.current.set(eventId, schedules);
      }
      return { ...event, schedules };
    }))
      .then((data) => {
        if (!controller.signal.aborted) {
          setPlaceEvents({ placeId, status: "loaded", data, error: "" });
        }
      })
      .catch((requestError) => {
        if (!controller.signal.aborted && requestError.name !== "AbortError") {
          setPlaceEvents({
            placeId,
            status: "error",
            data: [],
            error: requestError.message || "Không thể tải sự kiện tại địa điểm này.",
          });
        }
      });

    return () => controller.abort();
  }, [selectedPlaceId, detailTab, eventCatalog]);

  // Chuẩn hóa dữ liệu API và lọc theo tên, địa chỉ, danh mục, phường, tag.
  const validPlaces = useMemo(() => {
    const seenPlaceIds = new Set();
    return places.map((place) => {
      const rawOpenTime = getValue(place, "Open_time", "open_time");
      const rawCloseTime = getValue(place, "Close_time", "close_time");
      const legacyOpenHours = getValue(place, "Opening_hours", "opening_hours", "Open_hours");
      const hasTimeValue = rawOpenTime !== "" || rawCloseTime !== "";
      const openHours = hasTimeValue
        ? `${normalizeTime(rawOpenTime)} – ${normalizeTime(rawCloseTime)}`
        : legacyOpenHours || "Chưa cập nhật";
      return {
        ...place,
        latitude: Number(place.Latitude ?? place.latitude),
        longitude: Number(place.Longitude ?? place.longitude),
        name: place.Name ?? place.name ?? "Địa điểm chưa có tên",
        address: place.Address ?? place.address ?? "",
        description: place.Description ?? place.description ?? "",
        category: getValue(place, "Category_name", "category_name", "Category"),
        categoryId: getValue(place, "Category_id", "category_id"),
        ward: getValue(place, "Ward", "ward"),
        image: getValue(place, "Image_url", "image_url", "Image", "image"),
        openHours,
        openDays: getValue(place, "Opening_days", "opening_days", "Operating_days", "operating_days", "Open_days"),
        phone: getValue(place, "Phone", "phone", "Phone_number"),
        informationPage: getValue(
          place,
          "Information_page",
          "information_page",
          "InformationPage"
        ),
        tags: normalizeTags(getValue(place, "Tags", "tags", "Characteristics", "characteristics")),
        id: place.Place_id ?? place.place_id ?? place.id,
      };
    }).filter((place) => {
      const id = String(place.id ?? "");
      const validCoordinates = Number.isFinite(place.latitude) &&
        Number.isFinite(place.longitude) &&
        place.latitude >= -90 && place.latitude <= 90 &&
        place.longitude >= -180 && place.longitude <= 180 &&
        place.latitude !== 0 && place.longitude !== 0;
      if (!validCoordinates || !id || seenPlaceIds.has(id)) return false;
      seenPlaceIds.add(id);
      return true;
    });
  }, [places]);

  const filteredPlaces = useMemo(() => {
    const normalizedKeyword = normalizeSearchText(keyword.trim());
    return validPlaces.filter((place) => {
      const searchableText = [
        place.name,
        place.address,
        place.description,
        place.ward,
        place.category,
        ...place.tags.flatMap((tag) => [
          tag.Name ?? tag.name ?? tag,
          tag.Tag_group ?? tag.tag_group,
          tag.Description ?? tag.description,
        ]),
      ]
        .filter(Boolean)
        .map(normalizeSearchText)
        .join(" ");
      const matchesKeyword = !normalizedKeyword || searchableText.includes(normalizedKeyword);
      const matchesCategory = !categoryId || String(place.categoryId) === String(categoryId);
      const matchesTag = !tagId || place.tags.some((tag) =>
        String(tag.Tag_id ?? tag.tag_id) === String(tagId)
      );
      return matchesKeyword && matchesCategory && matchesTag;
    });
  }, [validPlaces, keyword, categoryId, tagId]);
  const selectedPlace =
    validPlaces.find((place) => place.id === selectedPlaceId) ?? null;
  const mapMarkerPlaces = useMemo(() => {
    const isAssistantFocusedPlace = selectedPlace &&
      String(assistantFocusRequest?.placeId ?? "") === String(selectedPlace.id);
    if (
      !isAssistantFocusedPlace ||
      filteredPlaces.some((place) => String(place.id) === String(selectedPlace.id))
    ) return filteredPlaces;
    return [...filteredPlaces, selectedPlace];
  }, [assistantFocusRequest, filteredPlaces, selectedPlace]);
  const mappablePlaceIds = useMemo(
    () => new Set(validPlaces.map((place) => String(place.id))),
    [validPlaces]
  );
  const activeFilterCount = Number(Boolean(categoryId)) + Number(Boolean(tagId));
  const hasSearchCriteria = Boolean(keyword.trim() || activeFilterCount > 0);
  const searchResults = hasSearchCriteria ? filteredPlaces.slice(0, 6) : [];
  const selectedPlaceTags = selectedPlace && placeTagData.placeId === selectedPlace.id
    ? placeTagData.tags
    : selectedPlace?.tags ?? [];
  const selectedPlaceEventId = selectedPlace ? String(selectedPlace.id) : null;
  const matchingPlaceEvents = selectedPlace && eventCatalog.status === "loaded"
    ? eventCatalog.data.filter(
      (event) => String(event.Place_id ?? event.place_id ?? "") === selectedPlaceEventId
    )
    : [];
  const hasCurrentPlaceEventData = selectedPlaceEventId !== null &&
    placeEvents.placeId === selectedPlaceEventId;
  const placeEventStatus = eventCatalog.status === "loading"
    ? "loading"
    : eventCatalog.status === "error"
      ? "error"
      : matchingPlaceEvents.length === 0
        ? "empty"
        : hasCurrentPlaceEventData
          ? placeEvents.status
          : "loading";
  const visiblePlaceEvents = hasCurrentPlaceEventData ? placeEvents.data : [];
  const placeEventError = eventCatalog.status === "error" ? eventCatalog.error : placeEvents.error;

  function handleAuthenticated(user) {
    void loadPersonalMemories();
    setMemoryActivityError("");
    setCurrentUser(user);
    setAuthMode("");
    setAccountOpen(false);
    setAccountError("");
  }

  function showBackendUnavailable(feature) {
    setAccountOpen(false);
    setAccountError(`${feature} cần backend; bản demo GitHub Pages hiện chưa kết nối backend.`);
  }

  function requestAuthentication(mode = "login") {
    if (IS_STATIC_DEMO_MODE) {
      showBackendUnavailable("Đăng nhập và đăng ký");
      return;
    }
    setAuthMode(mode);
  }

  async function handleLogout() {
    try {
      await logout();
      personalMemoryLoadControllerRef.current?.abort();
      personalMemoryLoadControllerRef.current = null;
      personalMemoryLoadPromiseRef.current = Promise.resolve();
      setCurrentUser(null);
      setFavoriteIds(new Set());
      setFavoritePlaces([]);
      setVisitedPlaces([]);
      setMemoryActivityError("");
      setPersonalPlaces([]);
      setDiaryEntries([]);
      setSelectedPersonalPlaceId(null);
      setPendingMemoryCoordinates(null);
      setPlacingMemory(false);
      setMemoryPanelOpen(false);
      setMemoryLoadError("");
      setProfileOpen(false);
      setAccountOpen(false);
      setAccountError("");
      if (isAdminRoute()) {
        window.history.pushState({}, "", APP_BASE_URL);
        setAdminOpen(false);
      }
    } catch (requestError) {
      setAccountError(requestError.message || "Không thể đăng xuất lúc này.");
    }
  }

  async function toggleFavorite(place) {
    setAccountError("");
    if (IS_STATIC_DEMO_MODE) {
      showBackendUnavailable("Lưu địa điểm yêu thích");
      return;
    }
    if (!currentUser) {
      setAccountOpen(false);
      requestAuthentication("login");
      return;
    }
    const placeId = place.id;
    try {
      if (favoriteIds.has(placeId)) {
        await removeFavorite(placeId);
        setFavoriteIds((current) => {
          const updated = new Set(current);
          updated.delete(placeId);
          return updated;
        });
        setFavoritePlaces((current) => current.filter(
          (savedPlace) => String(savedPlace.place_id) !== String(placeId)
        ));
      } else {
        await addFavorite(placeId);
        setFavoriteIds((current) => new Set(current).add(placeId));
        setFavoritePlaces((current) => [
          {
            place_id: placeId,
            name: place.name,
            image_url: place.image,
            address: place.address,
            category_name: place.category,
          },
          ...current.filter((savedPlace) => String(savedPlace.place_id) !== String(placeId)),
        ]);
      }
    } catch (requestError) {
      setAccountError(requestError.message || "Không thể cập nhật địa điểm yêu thích.");
    }
  }

  const selectPlace = useCallback((place) => {
    setSelectedPlaceId(place.id);
    setKeyword(place.name);
    setSearchOpen(false);
    setDetailTab("intro");
  }, []);

  function startMemoryPlacement() {
    if (!currentUser) {
      requestAuthentication("login");
      return;
    }
    setSelectedPlaceId(null);
    setSelectedPersonalPlaceId(null);
    setPendingMemoryCoordinates(null);
    setMemoryPanelOpen(true);
    setPlacingMemory(true);
  }

  async function savePersonalPlace(formData, placeId) {
    await personalMemoryLoadPromiseRef.current;
    const response = placeId
      ? await updatePersonalPlace(placeId, formData)
      : await createPersonalPlace(formData);
    const saved = response.place;
    setPersonalPlaces((current) => placeId
      ? current.map((place) => String(place.personal_place_id) === String(placeId) ? saved : place)
      : [saved, ...current]);
    setSelectedPersonalPlaceId(saved.personal_place_id);
    setPendingMemoryCoordinates(null);
    setPlacingMemory(false);
    announceCompanion(placeId
      ? "Mình đã cập nhật địa điểm trong sổ kỷ niệm rồi nhé."
      : "Mình đã lưu địa điểm mới vào sổ kỷ niệm rồi nhé.");
  }

  async function removePersonalPlace(placeId) {
    await personalMemoryLoadPromiseRef.current;
    await deletePersonalPlace(placeId);
    setPersonalPlaces((current) => current.filter((place) => String(place.personal_place_id) !== String(placeId)));
    setDiaryEntries((current) => current.filter((entry) => String(entry.personal_place_id) !== String(placeId)));
    setSelectedPersonalPlaceId(null);
  }

  async function savePersonalDiary(formData, entryId) {
    await personalMemoryLoadPromiseRef.current;
    const response = entryId
      ? await updateDiaryEntry(entryId, formData)
      : await createDiaryEntry(formData);
    const saved = response.entry;
    setDiaryEntries((current) => entryId
      ? current.map((entry) => String(entry.diary_entry_id) === String(entryId) ? saved : entry)
      : [saved, ...current]);
    announceCompanion(entryId
      ? "Mình đã cập nhật kỷ niệm của bạn rồi nhé."
      : "Mình đã thêm kỷ niệm vào sổ cùng bạn rồi nhé.");
  }

  function announceCompanion(text) {
    const id = Date.now();
    setCompanionNotice({ id, text });
    window.setTimeout(() => {
      setCompanionNotice((current) => current?.id === id ? null : current);
    }, 3600);
  }

  function acceptCompanionName(updatedUser) {
    setCurrentUser((current) => current?.user_id === updatedUser.user_id
      ? { ...current, ...updatedUser }
      : current);
  }

  async function removePersonalDiary(entryId) {
    await personalMemoryLoadPromiseRef.current;
    await deleteDiaryEntry(entryId);
    setDiaryEntries((current) => current.filter((entry) => String(entry.diary_entry_id) !== String(entryId)));
  }

  const focusAssistantPlace = useCallback((placeId, requestedFocus = null) => {
    const place = validPlaces.find((item) => String(item.id) === String(placeId));
    if (!place) return;
    const focusRequest = requestedFocus ?? createAssistantFocusRequest(
      place.id,
      assistantFocusSequenceRef.current + 1,
    );
    if (!focusRequest || String(focusRequest.placeId) !== String(place.id)) return;

    selectPlace(place);
    assistantFocusSequenceRef.current = focusRequest.requestId;
    setAssistantFocusRequest(focusRequest);
  }, [selectPlace, validPlaces]);

  const focusFirstAssistantRecommendation = useCallback((recommendedPlaces) => {
    if (!Array.isArray(recommendedPlaces)) return;
    if (loading || validPlaces.length === 0) {
      pendingAssistantRecommendationsRef.current = recommendedPlaces;
      return;
    }
    const focusRequest = createAssistantFocusRequestForPlaces(
      recommendedPlaces,
      mappablePlaceIds,
      assistantFocusSequenceRef.current + 1,
    );
    if (focusRequest) focusAssistantPlace(focusRequest.placeId, focusRequest);
  }, [focusAssistantPlace, loading, mappablePlaceIds, validPlaces]);

  useEffect(() => {
    if (loading || validPlaces.length === 0 || !pendingAssistantRecommendationsRef.current) return;
    const recommendations = pendingAssistantRecommendationsRef.current;
    pendingAssistantRecommendationsRef.current = null;
    focusFirstAssistantRecommendation(recommendations);
  }, [focusFirstAssistantRecommendation, loading, mappablePlaceIds, validPlaces.length]);

  function openFavoritePlace(place) {
    const placeId = place.place_id ?? place.Place_id;
    const mapPlace = validPlaces.find((item) => String(item.id) === String(placeId));
    const placeName = mapPlace?.name ?? place.name ?? place.Name ?? "";
    setProfileOpen(false);
    setKeyword(placeName);
    setSelectedPlaceId(mapPlace?.id ?? placeId);
    setSearchOpen(false);
    setDetailTab("intro");
  }

  function handleSearchSubmit(event) {
    event.preventDefault();
    if (searchResults.length > 0) selectPlace(searchResults[0]);
    else setSearchOpen(true);
  }

  function goToMap() {
    window.history.pushState({}, "", APP_BASE_URL);
    setAdminOpen(false);
    setProfileOpen(false);
  }

  function goToAdmin() {
    if (IS_STATIC_DEMO_MODE) {
      showBackendUnavailable("Quản trị");
      return;
    }
    window.history.pushState({}, "", `${APP_BASE_URL}#admin`);
    setAdminOpen(true);
    setAccountOpen(false);
    setAccountError("");
  }

  function leaveAdminForLogin() {
    goToMap();
    requestAuthentication("login");
  }

  if (adminOpen) {
    if (!authChecked) {
      return <main className="admin-route-loading">Verifying administrator access…</main>;
    }
    if (currentUser?.role === "admin") {
      return (
        <Suspense fallback={<main className="admin-route-loading">Đang tải trang quản trị…</main>}>
          <AdminPage user={currentUser} onBack={goToMap} onLogout={handleLogout} logoutError={accountError} />
        </Suspense>
      );
    }
    return (
      <Suspense fallback={<main className="admin-route-loading">Đang kiểm tra quyền truy cập…</main>}>
        <AdminAccessDenied onBack={goToMap} onLogin={leaveAdminForLogin} />
      </Suspense>
    );
  }

  if (profileOpen && currentUser) {
    return (
      <Suspense fallback={<main className="admin-route-loading">Đang tải hồ sơ…</main>}>
        <ProfilePage
          user={currentUser}
          onBack={() => setProfileOpen(false)}
          onUserUpdated={setCurrentUser}
          onLogout={handleLogout}
          onSelectPlace={openFavoritePlace}
          logoutError={accountError}
        />
      </Suspense>
    );
  }

  return (
    <main className="map-page">
      {/* BẢN ĐỒ TOÀN MÀN HÌNH */}
      <MapContainer
        center={[21.0285, 105.8542]}
        zoom={13}
        minZoom={10}
        maxZoom={19}
        maxBounds={HANOI_BOUNDS.pad(0.18)}
        maxBoundsViscosity={1}
        zoomControl={false}
        scrollWheelZoom={true}
        className="main-map"
      >
        <TileLayer
          attribution={usingMapTileFallback
            ? '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> | <a href="https://www.openstreetmap.de/">OpenStreetMap Deutschland</a>'
            : '&copy; <a href="https://www.openstreetmap.fr/">OpenStreetMap France</a> | &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'}
          url={usingMapTileFallback
            ? "https://tile.openstreetmap.de/{z}/{x}/{y}.png"
            : "https://{s}.tile.openstreetmap.fr/osmfr/{z}/{x}/{y}.png"}
          eventHandlers={{
            tileerror: () => {
              if (usingMapTileFallback) return;
              mapTileErrorCountRef.current += 1;
              if (mapTileErrorCountRef.current >= 2) setUsingMapTileFallback(true);
            },
          }}
        />

        <Polygon
          positions={[OUTSIDE_MASK, hanoiBoundary]}
          pathOptions={{
            color: "transparent",
            weight: 0,
            fillColor: "#62C5AD",
            fillOpacity: 0.48,
            fillRule: "evenodd",
            interactive: false,
          }}
        />
        <Polygon
          positions={hanoiBoundary}
          pathOptions={{
            color: "#8A9FE8",
            weight: 3,
            opacity: 0.9,
            fill: false,
            interactive: false,
          }}
        />

        <MapController
          selectedPlace={selectedPlace}
          resultPlaces={hasSearchCriteria ? filteredPlaces : []}
          hasSearchCriteria={hasSearchCriteria}
          assistantFocusRequest={assistantFocusRequest}
        />

        {currentUser && (
          <PersonalMapLayer
            places={personalPlaces}
            placing={placingMemory}
            selectedPlaceId={selectedPersonalPlaceId}
            onLocationPick={(coordinates) => {
              setPendingMemoryCoordinates(coordinates);
              setPlacingMemory(false);
            }}
            onSelect={(place) => {
              setSelectedPlaceId(null);
              setSelectedPersonalPlaceId(place.personal_place_id);
              setMemoryPanelOpen(true);
            }}
          />
        )}

        <DecorativeMapStickers />

        {(hasSearchCriteria || IS_STATIC_DEMO_MODE) && (
          <PlaceMarkerCluster
            places={hasSearchCriteria ? mapMarkerPlaces : validPlaces}
            onSelect={selectPlace}
          />
        )}
      </MapContainer>

      {IS_STATIC_DEMO_MODE && (
        <aside className="demo-mode-banner" role="status">
          <strong>CHẾ ĐỘ DEMO TĨNH</strong>
          <span>{STATIC_DEMO_NOTICE} Địa điểm và lịch sự kiện là dữ liệu mẫu trong seed_demo.sql, không phải dữ liệu cập nhật trực tuyến.</span>
        </aside>
      )}

      <DinosaurCompanion
        key={currentUser?.user_id ?? "guest"}
        currentUser={currentUser}
        selectedPlaceId={selectedPlace?.id ?? null}
        selectedPlaceName={selectedPlace?.name ?? null}
        mappablePlaceIds={mappablePlaceIds}
        onPlacesReceived={focusFirstAssistantRecommendation}
        onViewPlace={focusAssistantPlace}
        onRequestLogin={() => requestAuthentication("login")}
        onCompanionNameChange={acceptCompanionName}
        notice={companionNotice}
        hasDiaryEntries={diaryEntries.length > 0}
      />

      <div className="memory-toolbar">
        <button type="button" className="memory-toolbar-open" onClick={() => {
          if (!currentUser) {
            if (IS_STATIC_DEMO_MODE) showBackendUnavailable("Địa điểm cá nhân và nhật ký");
            else requestAuthentication("login");
            return;
          }
          setMemoryPanelOpen((current) => !current);
          setPlacingMemory(false);
        }} aria-expanded={memoryPanelOpen} aria-controls="personal-places-panel">
          <BookHeart size={17} aria-hidden="true" /> <span>Địa điểm cá nhân</span>
        </button>
      </div>

      {currentUser && (
        <MemoryJournalPanel
          open={memoryPanelOpen}
          onClose={() => { setMemoryPanelOpen(false); setPlacingMemory(false); }}
          places={personalPlaces}
          culturalPlaces={validPlaces}
          entries={diaryEntries}
          favoritePlaces={favoritePlaces}
          visitedPlaces={visitedPlaces}
          placing={placingMemory}
          pendingCoordinates={pendingMemoryCoordinates}
          onStartPlacing={startMemoryPlacement}
          onSavePlace={savePersonalPlace}
          onDeletePlace={removePersonalPlace}
          onSaveEntry={savePersonalDiary}
          onDeleteEntry={removePersonalDiary}
          selectedPlaceId={selectedPersonalPlaceId}
          onViewSystemPlace={(placeId) => {
            setMemoryPanelOpen(false);
            setPlacingMemory(false);
            focusAssistantPlace(placeId);
          }}
          onSelectPlace={(placeId) => {
            if (placeId != null) setSelectedPlaceId(null);
            setSelectedPersonalPlaceId(placeId);
          }}
          systemPlace={selectedPlace ? { id: selectedPlace.id, name: selectedPlace.name } : null}
          loadError={memoryLoadError}
          activityError={memoryActivityError}
          onCancelDraft={() => { setPendingMemoryCoordinates(null); setPlacingMemory(false); }}
        />
      )}

      <form className="search-panel" onSubmit={handleSearchSubmit}>
        <div className="brand-name">
          <span className="brand-title">HÀ NỘI</span>
          <span className="brand-subtitle">CULTURAL MAP</span>
        </div>

        <div className="search-divider" />

        <Search className="search-icon" size={18} aria-hidden="true" />
        <input
          type="text"
          value={keyword}
          onFocus={() => setSearchOpen(true)}
          onChange={(event) => {
            setKeyword(event.target.value);
            setSelectedPlaceId(null);
            setSearchOpen(true);
          }}
          placeholder="Khám phá một Hà Nội khác..."
          aria-label="Tìm kiếm địa điểm"
        />

        {keyword && (
          <button
            type="button"
            className="clear-search"
            onClick={() => {
              setKeyword("");
              setCategoryId("");
              setTagId("");
              setSearchOpen(false);
              setSelectedPlaceId(null);
            }}
            aria-label="Xóa tìm kiếm"
          >
            <X size={17} />
          </button>
        )}

        <button
          type="button"
          className={`search-filter-toggle ${activeFilterCount > 0 ? "has-filters" : ""}`}
          onClick={() => {
            setFiltersOpen((current) => !current);
            setSearchOpen(true);
          }}
          aria-label={activeFilterCount > 0 ? `Bộ lọc, ${activeFilterCount} lựa chọn đang bật` : "Mở bộ lọc địa điểm"}
          aria-expanded={filtersOpen}
          title="Lọc theo danh mục và đặc điểm"
        >
          <SlidersHorizontal size={17} aria-hidden="true" />
          {activeFilterCount > 0 && <span className="search-filter-count">{activeFilterCount}</span>}
        </button>

        <div className="search-count">
          {loading ? "..." : filteredPlaces.length}
        </div>
        {searchOpen && (keyword.trim() || filtersOpen || activeFilterCount > 0) && (
          <div className="search-results" role="group" aria-label="Kết quả tìm kiếm">
            {filtersOpen && (
              <div className="search-filter-fields">
                <label>
                  Danh mục
                  <select
                    value={categoryId}
                    onChange={(event) => {
                      setCategoryId(event.target.value);
                      setSelectedPlaceId(null);
                      setSearchOpen(true);
                    }}
                  >
                    <option value="">Tất cả danh mục</option>
                    {categories.map((category) => (
                      <option key={category.Category_id} value={category.Category_id}>
                        {category.Name}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Đặc điểm
                  <select
                    value={tagId}
                    onChange={(event) => {
                      setTagId(event.target.value);
                      setSelectedPlaceId(null);
                      setSearchOpen(true);
                    }}
                  >
                    <option value="">Tất cả đặc điểm</option>
                    {tags.map((tag) => (
                      <option key={tag.Tag_id} value={tag.Tag_id}>
                        {tag.Tag_group ? `${tag.Tag_group} · ` : ""}{tag.Name}
                      </option>
                    ))}
                  </select>
                </label>
                {filterDataError && <p className="search-filter-error" role="status">{filterDataError}</p>}
                {activeFilterCount > 0 && (
                  <button
                    type="button"
                    className="search-filter-reset"
                    onClick={() => {
                      setCategoryId("");
                      setTagId("");
                      setSelectedPlaceId(null);
                    }}
                  >
                    Xóa bộ lọc
                  </button>
                )}
              </div>
            )}
            {hasSearchCriteria && searchResults.length > 0 ? (
              searchResults.map((place) => (
                <div className="search-result-row" key={place.id}>
                  <button
                    type="button"
                    className="search-result"
                    aria-pressed={place.id === selectedPlaceId}
                    onClick={() => selectPlace(place)}
                  >
                    <PlaceImage
                      className="search-result-image"
                      imageUrl={place.image}
                      alt=""
                    />
                    <span className="search-result-copy">
                      <strong>{place.name}</strong>
                      <small>{place.category || place.address || "Không gian văn hóa Hà Nội"}</small>
                    </span>
                  </button>
                  <button
                    type="button"
                    className={`search-result-favorite ${favoriteIds.has(place.id) ? "is-favorite" : ""}`}
                    onClick={() => toggleFavorite(place)}
                    aria-label={favoriteIds.has(place.id) ? `Bỏ yêu thích ${place.name}` : `Lưu ${place.name} vào yêu thích`}
                    title={currentUser ? undefined : IS_STATIC_DEMO_MODE ? "Yêu thích cần backend" : "Đăng nhập để lưu địa điểm này"}
                  >
                    <Heart size={17} fill={favoriteIds.has(place.id) ? "currentColor" : "none"} />
                  </button>
                </div>
              ))
            ) : hasSearchCriteria ? (
              <p className="search-no-results">Không tìm thấy địa điểm phù hợp.</p>
            ) : (
              <p className="search-no-results">Chọn danh mục hoặc đặc điểm để lọc địa điểm.</p>
            )}
          </div>
        )}
      </form>

      <div className="account-area" ref={accountAreaRef}>
        <button
          ref={accountButtonRef}
          type="button"
          className="account-button"
          onClick={() => {
            setMemoryPanelOpen(false);
            setSelectedPersonalPlaceId(null);
            setPlacingMemory(false);
            setAccountOpen((current) => !current);
          }}
          aria-label="Mở tài khoản"
          aria-expanded={accountOpen}
          disabled={!authChecked}
        >
          <span className="avatar">
            {currentUser?.avatar_url
              ? <img src={currentUser.avatar_url} alt="" />
              : <><span className="avatar-head" /><span className="avatar-body" /></>}
          </span>
          <span className="account-text">{authChecked ? currentUser?.display_name || "Tài khoản" : "Đang tải…"}</span>
          <ChevronDown className="account-chevron" size={15} aria-hidden="true" />
        </button>

        {accountOpen && (
          <div className="account-menu">
            {IS_STATIC_DEMO_MODE ? (
              <>
                <div className="account-menu-title">Chế độ demo tĩnh</div>
                <p>Đăng nhập và đăng ký chưa hoạt động vì website chưa kết nối backend.</p>
              </>
            ) : currentUser ? (
              <>
                <div className="account-menu-title">Xin chào, {currentUser.display_name}!</div>
                <p>@{currentUser.username}</p>
                <div className="account-companion" role="group" aria-label={`${currentUser.dino_name?.trim() || "Dino"}, bạn đồng hành`}>
                  <MintBlob className="account-companion-avatar" label={`${currentUser.dino_name?.trim() || "Dino"}, bạn đồng hành`} />
                  <span><small>Bạn đồng hành</small><strong>{currentUser.dino_name?.trim() || "Dino"}</strong></span>
                </div>
                <button type="button" className="account-menu-action" onClick={() => { setAccountOpen(false); setProfileOpen(true); setAccountError(""); }}>
                  <UserRound size={16} /> Hồ sơ cá nhân
                </button>
                {currentUser.role === "admin" && <button type="button" className="account-menu-action" onClick={goToAdmin}><ShieldCheck size={16} /> Trang quản trị</button>}
                <button type="button" className="account-menu-action account-menu-action--logout" onClick={handleLogout}>
                  <LogOut size={16} /> Đăng xuất
                </button>
              </>
            ) : (
              <>
                <div className="account-menu-title">Chào mừng bạn!</div>
                <p>Đăng nhập để lưu lại những địa điểm yêu thích.</p>
                <button
                  type="button"
                  className="login-button"
                  onClick={() => {
                    requestAuthentication("login");
                  }}
                >
                  Đăng nhập
                </button>
                <button
                  type="button"
                  className="register-button"
                  onClick={() => {
                    requestAuthentication("register");
                  }}
                >
                  Tạo tài khoản
                </button>
              </>
            )}
          </div>
        )}
      </div>

      {accountError && <div className="account-notice" role="alert">{accountError}</div>}

      {authMode && !IS_STATIC_DEMO_MODE && (
        <Suspense fallback={null}>
          <AuthDialog
            mode={authMode}
            onClose={() => setAuthMode("")}
            onModeChange={setAuthMode}
            onAuthenticated={handleAuthenticated}
          />
        </Suspense>
      )}

      {selectedPlace && (
        <aside className="place-detail" aria-label={`Thông tin ${selectedPlace.name}`}>
          <button
            type="button"
            className="detail-close"
            onClick={() => setSelectedPlaceId(null)}
            aria-label="Đóng thông tin địa điểm"
          >
            <X size={18} />
          </button>
          <PlaceImage
            className="detail-image"
            imageUrl={selectedPlace.image}
            alt={selectedPlace.name}
            placeholderLabel="Góc nhỏ Hà Nội"
          />
          <div className="detail-tabs" role="tablist" aria-label="Nội dung địa điểm">
            <button
              type="button"
              id={`place-tab-intro-${selectedPlace.id}`}
              className="detail-tab"
              role="tab"
              aria-selected={detailTab === "intro"}
              aria-controls={`place-panel-intro-${selectedPlace.id}`}
              onClick={() => setDetailTab("intro")}
            >
              Giới thiệu
            </button>
            <button
              type="button"
              id={`place-tab-events-${selectedPlace.id}`}
              className="detail-tab"
              role="tab"
              aria-selected={detailTab === "events"}
              aria-controls={`place-panel-events-${selectedPlace.id}`}
              onClick={() => {
                if (detailTab !== "events") {
                  setPlaceEvents({
                    placeId: String(selectedPlace.id),
                    status: "loading",
                    data: [],
                    error: "",
                  });
                }
                setDetailTab("events");
              }}
            >
              <CalendarDays size={14} aria-hidden="true" />
              Sự kiện
            </button>
            <button
              type="button"
              id={`place-tab-reviews-${selectedPlace.id}`}
              className="detail-tab"
              role="tab"
              aria-selected={detailTab === "reviews"}
              aria-controls={`place-panel-reviews-${selectedPlace.id}`}
              onClick={() => setDetailTab("reviews")}
            >
              Đánh giá
            </button>
          </div>

          <div
            id={`place-panel-intro-${selectedPlace.id}`}
            className="detail-content detail-tab-panel"
            role="tabpanel"
            aria-labelledby={`place-tab-intro-${selectedPlace.id}`}
            hidden={detailTab !== "intro"}
          >
            <span className="detail-kicker">{selectedPlace.category || "ĐIỂM ĐẾN VĂN HÓA"}</span>
            <div className="detail-title-row">
              <h2>{selectedPlace.name}</h2>
              <button
                type="button"
                className={`detail-favorite ${favoriteIds.has(selectedPlace.id) ? "is-favorite" : ""}`}
                onClick={() => toggleFavorite(selectedPlace)}
                aria-label={favoriteIds.has(selectedPlace.id) ? "Bỏ yêu thích địa điểm" : "Lưu địa điểm yêu thích"}
                title={currentUser ? undefined : "Đăng nhập để lưu địa điểm này"}
              >
                <Heart size={19} fill={favoriteIds.has(selectedPlace.id) ? "currentColor" : "none"} />
              </button>
            </div>
            <p className="detail-address">
              <MapPin size={15} />
              <span>
                {selectedPlace.address || "Địa chỉ đang được cập nhật"}
                {selectedPlace.ward ? ` · ${selectedPlace.ward}` : ""}
              </span>
            </p>
            {selectedPlace.description && (
              <p className="detail-description">Giới thiệu: {selectedPlace.description}</p>
            )}
            <p className="detail-meta">
              <Clock3 size={15} />
              <span>
                Giờ hoạt động: {selectedPlace.openHours || "Chưa cập nhật"}
                {` · ${selectedPlace.openDays || "Chưa cập nhật"}`}
              </span>
            </p>
            {formatPrice(selectedPlace) && (
              <div className="detail-price-row">
                <span>Giá:</span>
                <span className="detail-price">{formatPrice(selectedPlace)}</span>
              </div>
            )}
            {selectedPlaceTags.length > 0 && (
              <div className="detail-tags">
                {selectedPlaceTags.map((tag, index) => {
                  const label = tag.Name ?? tag.name ?? tag;
                  return <span key={`${label}-${index}`}>{label}</span>;
                })}
              </div>
            )}
            {selectedPlace.phone && (
              <p className="detail-contact">Số điện thoại: {selectedPlace.phone}</p>
            )}
            {selectedPlace.informationPage &&
              /^https?:\/\//i.test(String(selectedPlace.informationPage)) && (
                <a
                  className="detail-link"
                  href={selectedPlace.informationPage}
                  target="_blank"
                  rel="noreferrer"
                >
                  Xem trang thông tin <ExternalLink size={15} />
                </a>
            )}
          </div>

          <section
            id={`place-panel-reviews-${selectedPlace.id}`}
            className="detail-content detail-tab-panel review-tab-panel"
            role="tabpanel"
            aria-labelledby={`place-tab-reviews-${selectedPlace.id}`}
            hidden={detailTab !== "reviews"}
          >
            <h2 className="review-tab-heading">Đánh giá tại {selectedPlace.name}</h2>
            <Suspense fallback={<p className="place-reviews-loading">Đang tải đánh giá…</p>}>
              <PlaceReviews
                key={String(selectedPlace.id)}
                placeId={selectedPlace.id}
                currentUser={currentUser}
                onRequestLogin={() => requestAuthentication("login")}
              />
            </Suspense>
          </section>

          <section
            id={`place-panel-events-${selectedPlace.id}`}
            className="detail-content detail-tab-panel event-tab-panel"
            role="tabpanel"
            aria-labelledby={`place-tab-events-${selectedPlace.id}`}
            hidden={detailTab !== "events"}
          >
            <h2 className="event-tab-heading">Sự kiện tại {selectedPlace.name}</h2>
            {placeEventStatus === "loading" ? (
              <p className="event-tab-state" role="status">Đang tải sự kiện…</p>
            ) : placeEventStatus === "error" ? (
              <p className="event-tab-state event-tab-error" role="alert">{placeEventError}</p>
            ) : placeEventStatus === "empty" || visiblePlaceEvents.length === 0 ? (
              <p className="event-tab-state">
                Hiện chưa có sự kiện được cập nhật tại địa điểm này
              </p>
            ) : (
              <div className="place-event-list">
                {visiblePlaceEvents.map((event) => {
                  const eventId = event.Event_id ?? event.event_id;
                  const registrationUrl = String(event.Registration_url ?? event.registration_url ?? "").trim();
                  const canRegister = /^https?:\/\//i.test(registrationUrl);
                  const price = formatPrice(event);
                  const imageUrl = getValue(event, "Image_url", "image_url");
                  const schedules = groupEventSchedules(event.schedules ?? []);
                  return (
                    <article className="place-event-card" key={eventId}>
                      {imageUrl && /^https?:\/\//i.test(String(imageUrl)) && (
                        <img
                          className="place-event-image"
                          src={imageUrl}
                          alt=""
                          onError={(imageEvent) => { imageEvent.currentTarget.hidden = true; }}
                        />
                      )}
                      <div className="place-event-heading">
                        <div>
                          {event.Event_type && <span className="place-event-type">{event.Event_type}</span>}
                          <h3>{event.Name ?? event.name ?? "Sự kiện"}</h3>
                        </div>
                        {price && <span className="place-event-price">{price}</span>}
                      </div>
                      {event.Description && <p className="place-event-description">{event.Description}</p>}
                      <div className="place-event-schedules">
                        {schedules.length > 0 ? schedules.map(({ schedule, days, key }) => {
                          return (
                            <div className="place-event-schedule" key={key}>
                              <span className="place-event-status">Thời gian</span>
                              <span className="place-event-schedule-details">{formatScheduleDetails(schedule, days)}</span>
                            </div>
                          );
                        }) : (
                          <div className="place-event-schedule">
                            <span className="place-event-status">Thời gian</span>
                            <span className="place-event-schedule-details">Chưa cập nhật thời gian</span>
                          </div>
                        )}
                      </div>
                      {canRegister && (
                        <a className="place-event-link" href={registrationUrl} target="_blank" rel="noreferrer">
                          Thông tin / đăng ký <ExternalLink size={14} aria-hidden="true" />
                        </a>
                      )}
                    </article>
                  );
                })}
              </div>
            )}
          </section>
        </aside>
      )}

      {error && <div className="map-notice">{error}</div>}

      {!loading && !error && (
        <div className="map-status">
          {filteredPlaces.length} địa điểm · Kéo bản đồ để khám phá
        </div>
      )}
    </main>
  );
}

export default App;
