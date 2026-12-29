import { MapPin } from "lucide-react";
import PlaceImage from "./PlaceImage.jsx";
import "./AssistantPlaceCard.css";

export default function AssistantPlaceCard({ place, canViewOnMap, onViewOnMap }) {
  const imageUrl = typeof place?.image_url === "string" ? place.image_url.trim() : "";
  const address = typeof place?.address === "string" ? place.address.trim() : "";
  const reason = typeof place?.reason === "string" ? place.reason.trim() : "";
  const tags = Array.isArray(place?.tags)
    ? place.tags.filter((tag) => typeof tag?.name === "string" && tag.name.trim()).slice(0, 3)
    : [];

  return (
    <article className="assistant-place-card">
      <div className="assistant-place-card__top">
        <PlaceImage
          className="assistant-place-card__image-wrap"
          imageUrl={imageUrl}
          alt=""
        />

        <div className="assistant-place-card__identity">
          <h3>{place.name}</h3>
          {address && (
            <p className="assistant-place-card__address">
              <MapPin size={13} aria-hidden="true" />
              <span>{address}</span>
            </p>
          )}
        </div>
      </div>

      {reason && <p className="assistant-place-card__reason">{reason}</p>}

      {tags.length > 0 && (
        <ul className="assistant-place-card__tags" aria-label="Đặc điểm địa điểm">
          {tags.map((tag, index) => (
            <li key={tag.tag_id || `${tag.name}-${index}`}>{tag.name}</li>
          ))}
        </ul>
      )}

      <button
        type="button"
        className="assistant-place-card__map-button"
        disabled={!canViewOnMap}
        title={canViewOnMap ? undefined : "Địa điểm chưa có tọa độ trên bản đồ"}
        aria-label={canViewOnMap ? `Xem ${place.name} trên bản đồ` : `${place.name} chưa có tọa độ trên bản đồ`}
        onClick={() => onViewOnMap?.(place.place_id)}
      >
        <MapPin size={15} aria-hidden="true" />
        <span>{canViewOnMap ? "Xem trên bản đồ" : "Chưa có vị trí bản đồ"}</span>
      </button>
    </article>
  );
}
