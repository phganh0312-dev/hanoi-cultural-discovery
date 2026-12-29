import { useEffect, useMemo } from "react";
import { Marker, Popup, useMap, useMapEvents } from "react-leaflet";
import L from "leaflet";

function createPersonalMemoryIcon(isSelected) {
  return L.divIcon({
    className: `personal-memory-marker-wrap${isSelected ? " is-selected" : ""}`,
    html: '<span class="personal-memory-marker" aria-hidden="true"><span>✦</span></span>',
    iconSize: [34, 36],
    iconAnchor: [17, 35],
  });
}

function MapClickCapture({ active, onLocationPick }) {
  useMapEvents({
    click(event) {
      if (active) onLocationPick({ latitude: event.latlng.lat, longitude: event.latlng.lng });
    },
  });
  return null;
}

function FocusSelectedMemory({ places, selectedPlaceId }) {
  const map = useMap();

  useEffect(() => {
    if (selectedPlaceId == null) return;
    const place = places.find((item) => String(item.personal_place_id) === String(selectedPlaceId));
    if (!place) return;
    const latitude = Number(place.latitude);
    const longitude = Number(place.longitude);
    if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) return;
    map.flyTo([latitude, longitude], Math.max(map.getZoom(), 15), { duration: 0.4 });
  }, [map, places, selectedPlaceId]);

  return null;
}

export default function PersonalMapLayer({ places, placing, selectedPlaceId, onLocationPick, onSelect }) {
  const validPlaces = useMemo(() => (Array.isArray(places) ? places : []).filter((place) => {
    const latitude = Number(place.latitude);
    const longitude = Number(place.longitude);
    return Number.isFinite(latitude) && latitude >= -90 && latitude <= 90 &&
      Number.isFinite(longitude) && longitude >= -180 && longitude <= 180;
  }), [places]);

  return (
    <>
      <FocusSelectedMemory places={validPlaces} selectedPlaceId={selectedPlaceId} />
      <MapClickCapture active={placing} onLocationPick={onLocationPick} />
      {validPlaces.map((place) => (
        <Marker
          key={place.personal_place_id}
          position={[Number(place.latitude), Number(place.longitude)]}
          icon={createPersonalMemoryIcon(
            selectedPlaceId != null && String(place.personal_place_id) === String(selectedPlaceId),
          )}
          title={`Kỷ niệm: ${place.name || "Địa điểm cá nhân"}`}
          bubblingMouseEvents={false}
          eventHandlers={{ click: (event) => event.originalEvent?.stopPropagation() }}
        >
          <Popup className="personal-memory-popup" maxWidth={240} minWidth={160}>
            <div className="personal-memory-popup-content">
              <strong>{place.name || "Địa điểm chưa đặt tên"}</strong>
              {typeof place.description === "string" && place.description.trim() && (
                <p className="personal-memory-popup-description">{place.description.trim()}</p>
              )}
              {place.visit_date && <small>Ngày ghé: {String(place.visit_date).slice(0, 10)}</small>}
              <button
                type="button"
                onClick={(event) => {
                  event.stopPropagation();
                  onSelect(place);
                }}
              >
                Xem chi tiết
              </button>
            </div>
          </Popup>
        </Marker>
      ))}
    </>
  );
}
