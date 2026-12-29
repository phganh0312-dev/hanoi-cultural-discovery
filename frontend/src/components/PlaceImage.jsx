import { useState } from "react";
import { MapPin } from "lucide-react";
import "./PlaceImage.css";

export default function PlaceImage({
  imageUrl,
  alt = "",
  className = "",
  placeholderLabel = "Chưa có ảnh",
}) {
  const normalizedUrl = typeof imageUrl === "string" ? imageUrl.trim() : "";
  const isValidUrl = /^https?:\/\//i.test(normalizedUrl);
  const [loadedUrl, setLoadedUrl] = useState("");
  const [failedUrl, setFailedUrl] = useState("");
  const isLoaded = loadedUrl === normalizedUrl;
  const isFailed = failedUrl === normalizedUrl;
  const hasImage = isValidUrl && !isFailed;

  return (
    <div
      className={`place-image ${className}`.trim()}
      role={alt ? "img" : undefined}
      aria-label={alt || undefined}
      aria-hidden={alt ? undefined : true}
      aria-busy={hasImage && !isLoaded ? "true" : undefined}
    >
      {hasImage && (
        <img
          className={`place-image__content${isLoaded ? " is-loaded" : ""}`}
          src={normalizedUrl}
          alt=""
          loading="lazy"
          decoding="async"
          onLoad={() => setLoadedUrl(normalizedUrl)}
          onError={() => setFailedUrl(normalizedUrl)}
        />
      )}
      {(!hasImage || !isLoaded) && (
        <span
          className={`place-image__placeholder${hasImage ? " is-loading" : ""}`}
          aria-hidden="true"
        >
          <MapPin size={22} strokeWidth={1.8} />
          <span>{hasImage ? "Đang tải ảnh" : placeholderLabel}</span>
        </span>
      )}
    </div>
  );
}
