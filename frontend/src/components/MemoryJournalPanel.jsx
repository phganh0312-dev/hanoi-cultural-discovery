import { useEffect, useMemo, useState } from "react";
import { ArrowLeft, BookHeart, CalendarDays, Heart, History, ImagePlus, MapPin, Plus, Trash2, X } from "lucide-react";
import { prepareImageUpload } from "../utils/prepareImageUpload.js";
import "./MemoryJournalPanel.css";

const EMOTIONS = ["Bình yên", "Vui vẻ", "Hoài niệm", "Bất ngờ", "Hứng thú", "Khác"];
const today = () => new Date().toISOString().slice(0, 10);
const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? "/api").replace(/\/$/, "");

function imageUrl(value) {
  if (typeof value !== "string" || !value.trim()) return "";
  const trimmed = value.trim();
  try {
    const parsed = new URL(trimmed, window.location.origin);
    if (parsed.pathname.startsWith("/auth/memories/photos/")) {
      return `${API_BASE_URL}${parsed.pathname}${parsed.search}`;
    }
  } catch {
    return trimmed;
  }
  return trimmed;
}

function shortDate(value) {
  if (typeof value !== "string" || !value.trim()) return "";
  const match = value.trim().match(/^(\d{4})-(\d{2})-(\d{2})/);
  return match ? `${match[3]}/${match[2]}/${match[1]}` : value.trim().slice(0, 20);
}

export default function MemoryJournalPanel({
  open,
  onClose,
  places,
  entries,
  placing,
  pendingCoordinates,
  onStartPlacing,
  onSavePlace,
  onDeletePlace,
  onSaveEntry,
  onDeleteEntry,
  selectedPlaceId,
  onSelectPlace,
  systemPlace,
  culturalPlaces = [],
  favoritePlaces = [],
  visitedPlaces = [],
  onViewSystemPlace,
  onCancelDraft,
  loadError,
  activityError,
}) {
  const [view, setView] = useState("personal");
  const [editingPlace, setEditingPlace] = useState(null);
  const [entryTarget, setEntryTarget] = useState(null);
  const [entryChooserOpen, setEntryChooserOpen] = useState(false);
  const [entryPlaceQuery, setEntryPlaceQuery] = useState("");
  const [editingEntry, setEditingEntry] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [entryPhotoFiles, setEntryPhotoFiles] = useState([]);
  const entryPhotoPreviews = useMemo(
    () => entryPhotoFiles.map((file) => URL.createObjectURL(file)),
    [entryPhotoFiles],
  );

  useEffect(() => () => entryPhotoPreviews.forEach((url) => URL.revokeObjectURL(url)), [entryPhotoPreviews]);

  const selectedPlace = places.find((place) => String(place.personal_place_id) === String(selectedPlaceId)) ?? null;
  const draft = editingPlace ?? {};
  const activeView = editingPlace || pendingCoordinates || placing
    ? "personal"
    : selectedPlaceId != null && view === "personal"
      ? "detail"
      : view;
  const selectedEntries = selectedPlace
    ? entries.filter((entry) => String(entry.personal_place_id) === String(selectedPlace.personal_place_id))
    : [];
  const editingEntryImages = Array.isArray(editingEntry?.image_urls) && editingEntry.image_urls.length
    ? editingEntry.image_urls
    : imageUrl(editingEntry?.image_url) ? [imageUrl(editingEntry.image_url)] : [];
  const normalizedEntryPlaceQuery = entryPlaceQuery.trim().toLocaleLowerCase("vi");
  const matchingPersonalPlaces = useMemo(() => places.filter((place) =>
    !normalizedEntryPlaceQuery || `${place.name ?? ""} ${place.address ?? ""}`.toLocaleLowerCase("vi").includes(normalizedEntryPlaceQuery),
  ), [places, normalizedEntryPlaceQuery]);
  const matchingCulturalPlaces = useMemo(() => culturalPlaces.filter((place) =>
    String(place.id) !== String(systemPlace?.id) &&
    (!normalizedEntryPlaceQuery || `${place.name ?? ""} ${place.address ?? ""}`.toLocaleLowerCase("vi").includes(normalizedEntryPlaceQuery)),
  ), [culturalPlaces, normalizedEntryPlaceQuery, systemPlace?.id]);
  const matchesCurrentSystemPlace = Boolean(systemPlace && (
    !normalizedEntryPlaceQuery || String(systemPlace.name ?? "").toLocaleLowerCase("vi").includes(normalizedEntryPlaceQuery)
  ));

  if (!open) return null;

  function changeView(nextView) {
    onCancelDraft();
    onSelectPlace(null);
    setEditingPlace(null);
    setEntryTarget(null);
    setEntryChooserOpen(false);
    setEntryPlaceQuery("");
    setEditingEntry(null);
    setEntryPhotoFiles([]);
    setError("");
    setView(nextView);
  }

  function beginEntryAt(target) {
    setEditingEntry(null);
    setEntryPhotoFiles([]);
    setEntryChooserOpen(false);
    setEntryPlaceQuery("");
    setEntryTarget(target);
  }

  function culturalPlaceRow(place, kind) {
    const placeId = place.place_id ?? place.id;
    const title = place.name ?? place.Name ?? "Địa điểm văn hóa";
    const date = kind === "visited" ? shortDate(place.visited_at ?? place.visit_date) : "";
    const address = typeof place.address === "string" ? place.address.trim() : "";
    return (
      <button
        type="button"
        className="memory-place-row"
        key={`${kind}-${placeId}`}
        onClick={() => onViewSystemPlace?.(placeId)}
        aria-label={`Mở ${title} trên bản đồ`}
      >
        {imageUrl(place.image_url)
          ? <img src={imageUrl(place.image_url)} alt="" />
          : <span className="memory-place-placeholder"><MapPin size={18} /></span>}
        <span className="memory-place-copy">
          <strong>{title}</strong>
          {address && <small className="memory-place-address">{address}</small>}
          {date && <small className="memory-place-date">Đã ghé · {date}</small>}
        </span>
        <MapPin className="memory-row-map-icon" size={16} aria-hidden="true" />
      </button>
    );
  }

  function openEntryPlace(entry) {
    if (entry.personal_place_id) {
      setView("personal");
      onSelectPlace(entry.personal_place_id);
    } else if (entry.place_id) {
      onViewSystemPlace?.(entry.place_id);
    }
  }

  async function savePlace(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const form = new FormData(event.currentTarget);
    if (draft.personal_place_id) {
      form.set("latitude", String(draft.latitude));
      form.set("longitude", String(draft.longitude));
    } else if (pendingCoordinates) {
      form.set("latitude", String(pendingCoordinates.latitude));
      form.set("longitude", String(pendingCoordinates.longitude));
    }
    if (!form.get("visit_date")) form.delete("visit_date");
    if (form.get("image")?.size === 0) form.delete("image");
    try {
      const image = form.get("image");
      if (image instanceof File && image.size > 0) {
        const preparedImage = await prepareImageUpload(image);
        form.set("image", preparedImage, preparedImage.name);
      }
      await onSavePlace(form, draft.personal_place_id ?? null);
      setEditingPlace(null);
    } catch (requestError) {
      setError(requestError.message || "Chưa lưu được địa điểm.");
    } finally {
      setBusy(false);
    }
  }

  async function saveEntry(event) {
    event.preventDefault();
    if (!entryTarget) return;
    setBusy(true);
    setError("");
    const form = new FormData(event.currentTarget);
    const selectedImages = entryPhotoFiles.filter((file) => file instanceof File && file.size > 0);
    form.delete("images");
    if (entryTarget.personalPlaceId) form.set("personal_place_id", String(entryTarget.personalPlaceId));
    if (entryTarget.placeId) form.set("place_id", String(entryTarget.placeId));
    try {
      for (const image of selectedImages) {
        const preparedImage = await prepareImageUpload(image);
        form.append("images", preparedImage, preparedImage.name);
      }
      await onSaveEntry(form, editingEntry?.diary_entry_id ?? null);
      setEntryTarget(null);
      setEditingEntry(null);
      setEntryPhotoFiles([]);
    } catch (requestError) {
      setError(requestError.message || "Chưa lưu được nhật ký.");
    } finally {
      setBusy(false);
    }
  }

  async function removePlace(place) {
    if (!window.confirm(`Xóa “${place.name}” và các nhật ký gắn với địa điểm này?`)) return;
    setError("");
    try {
      await onDeletePlace(place.personal_place_id);
      setView("personal");
    } catch (requestError) {
      setError(requestError.message || "Chưa xóa được địa điểm.");
    }
  }

  async function removeEntry(entry) {
    if (!window.confirm("Xóa nhật ký này?")) return;
    setError("");
    try {
      await onDeleteEntry(entry.diary_entry_id);
    } catch (requestError) {
      setError(requestError.message || "Chưa xóa được nhật ký.");
    }
  }

  function entryCard(entry) {
    const entryDate = shortDate(entry.entry_date);
    const content = typeof entry.content === "string" && entry.content.trim()
      ? entry.content.trim()
      : "Chưa có nội dung.";
    const entryImages = Array.isArray(entry.image_urls) && entry.image_urls.length
      ? entry.image_urls
      : imageUrl(entry.image_url) ? [imageUrl(entry.image_url)] : [];
    return (
      <article className="memory-entry" key={entry.diary_entry_id}>
        <div className="memory-entry-gallery">
          {entryImages.length
            ? entryImages.map((url, index) => <img
                className={index === 0 ? "memory-entry-image memory-entry-image--main" : "memory-entry-image memory-entry-image--extra"}
                key={`${entry.diary_entry_id}-${index}-${url}`}
                src={imageUrl(url)}
                alt={index === 0 ? `Ảnh nhật ký tại ${entry.place_name || "địa điểm"}` : `Ảnh ${index + 1} trong nhật ký`}
                loading="lazy"
              />)
            : <span className="memory-entry-image-placeholder"><BookHeart size={22} aria-hidden="true" /><small>Chưa có ảnh</small></span>}
        </div>
        <div className="memory-entry-main">
          {entryDate && <div className="memory-entry-topline"><span><CalendarDays size={13} /> {entryDate}</span>{entry.emotion && <span>{entry.emotion}</span>}</div>}
          <strong className="memory-entry-place">{entry.place_name || "Địa điểm chưa đặt tên"}</strong>
          <p className="memory-entry-excerpt">{content}</p>
        </div>
        <div className="memory-entry-actions">
          {(entry.personal_place_id || entry.place_id) && (
            <button
              type="button"
              className="memory-entry-map"
              aria-label={`Xem vị trí: ${entry.place_name || "Địa điểm"}`}
              onClick={() => openEntryPlace(entry)}
            >
              <MapPin size={14} /> Xem vị trí
            </button>
          )}
          <button type="button" onClick={() => {
            setEditingEntry(entry);
            setEntryPhotoFiles([]);
            setEntryChooserOpen(false);
            setEntryTarget(entry.personal_place_id
              ? { personalPlaceId: entry.personal_place_id, placeName: entry.place_name }
              : { placeId: entry.place_id, placeName: entry.place_name });
          }}>Sửa</button>
          <button type="button" onClick={() => removeEntry(entry)} aria-label="Xóa nhật ký"><Trash2 size={14} /></button>
        </div>
      </article>
    );
  }

  return (
    <aside id="personal-places-panel" className="memory-panel" aria-label="Địa điểm cá nhân và hành trình">
      <header className="memory-header">
        <div><h2><BookHeart size={19} /> Hành trình của tôi</h2></div>
        <button type="button" className="memory-close" onClick={onClose} aria-label="Đóng địa điểm cá nhân"><X size={19} /></button>
      </header>
      <nav className="memory-tabs" aria-label="Danh mục hành trình">
        <button type="button" aria-label="Địa điểm đã lưu" aria-pressed={view === "saved"} onClick={() => changeView("saved")}>
          <Heart size={15} /><span>Đã lưu</span><b>{favoritePlaces.length}</b>
        </button>
        <button type="button" aria-label="Địa điểm của tôi" aria-pressed={view === "personal"} onClick={() => changeView("personal")}>
          <MapPin size={15} /><span>Của tôi</span><b>{places.length}</b>
        </button>
        <button type="button" aria-label="Địa điểm đã ghé thăm" aria-pressed={view === "visited"} onClick={() => changeView("visited")}>
          <History size={15} /><span>Đã ghé</span><b>{visitedPlaces.length}</b>
        </button>
        <button type="button" aria-label="Nhật ký và kỷ niệm" aria-pressed={view === "diary"} onClick={() => changeView("diary")}>
          <BookHeart size={15} /><span>Nhật ký</span><b>{entries.length}</b>
        </button>
      </nav>

      {placing && <p className="memory-pick-hint" role="status"><MapPin size={16} /> Chạm vào bản đồ để chọn vị trí địa điểm mới.</p>}
      {loadError && <p className="memory-error" role="alert">{loadError}</p>}
      {activityError && <p className="memory-error" role="alert">{activityError}</p>}
      {error && <p className="memory-error" role="alert">{error}</p>}

      {activeView === "saved" && !entryTarget && (
        <section className="memory-body">
          {favoritePlaces.length
            ? favoritePlaces.map((place) => culturalPlaceRow(place, "saved"))
            : <div className="memory-empty-card"><Heart size={22} /><strong>Chưa có địa điểm đã lưu</strong><p>Mở một địa điểm văn hóa trên bản đồ rồi chạm biểu tượng trái tim để lưu tại đây.</p><button type="button" className="memory-text-action" onClick={onClose}>Quay lại bản đồ</button></div>}
        </section>
      )}

      {activeView === "visited" && !entryTarget && (
        <section className="memory-body">
          {visitedPlaces.length
            ? visitedPlaces.map((place) => culturalPlaceRow(place, "visited"))
            : <div className="memory-empty-card"><History size={22} /><strong>Hành trình của bạn sẽ hiện ở đây</strong><p>Các địa điểm văn hóa bạn mở khi đăng nhập sẽ được ghi lại tại đây.</p><button type="button" className="memory-text-action" onClick={onClose}>Khám phá bản đồ</button></div>}
        </section>
      )}

      {activeView === "diary" && !entryTarget && (
        <section className="memory-body">
          <div className="memory-section-heading memory-section-heading--action">
            <div><h3>Nhật ký của tôi</h3></div>
            <button type="button" className="memory-add-place" onClick={() => { setEntryChooserOpen((current) => !current); setEntryPlaceQuery(""); }}><Plus size={16} /> Thêm nhật ký</button>
          </div>
          {entryChooserOpen && (
            <section className="memory-entry-place-picker" aria-label="Chọn địa điểm cho nhật ký">
              <h4>Chọn địa điểm</h4>
              <input type="search" value={entryPlaceQuery} onChange={(event) => setEntryPlaceQuery(event.target.value)} placeholder="Tìm theo tên địa điểm…" aria-label="Tìm địa điểm gắn với nhật ký" />
              {matchesCurrentSystemPlace && (
                <button type="button" className="memory-entry-place-choice" onClick={() => beginEntryAt({ placeId: systemPlace.id, placeName: systemPlace.name })}><MapPin size={15} /><span><strong>{systemPlace.name}</strong><small>Địa điểm đang xem</small></span></button>
              )}
              {matchingPersonalPlaces.length > 0 && <p className="memory-entry-place-label">Địa điểm cá nhân</p>}
              {matchingPersonalPlaces.map((place) => (
                <button type="button" className="memory-entry-place-choice" key={`personal-${place.personal_place_id}`} onClick={() => beginEntryAt({ personalPlaceId: place.personal_place_id, placeName: place.name })}>
                  <MapPin size={15} /><span><strong>{place.name}</strong><small>Địa điểm của tôi</small></span>
                </button>
              ))}
              {matchingCulturalPlaces.length > 0 && <p className="memory-entry-place-label">Địa điểm văn hóa</p>}
              {matchingCulturalPlaces.map((place) => (
                <button type="button" className="memory-entry-place-choice" key={`cultural-${place.id}`} onClick={() => beginEntryAt({ placeId: place.id, placeName: place.name })}>
                  <MapPin size={15} /><span><strong>{place.name}</strong><small>{place.address || "Địa điểm văn hóa Hà Nội"}</small></span>
                </button>
              ))}
              {matchingPersonalPlaces.length === 0 && matchingCulturalPlaces.length === 0 && !matchesCurrentSystemPlace && <p className="memory-entry-place-empty">Không tìm thấy địa điểm phù hợp.</p>}
              <button type="button" className="memory-entry-place-cancel" onClick={() => { setEntryChooserOpen(false); setEntryPlaceQuery(""); }}>Đóng danh sách</button>
            </section>
          )}
          {entries.length
            ? entries.map(entryCard)
            : <div className="memory-empty-card"><BookHeart size={22} /><strong>Chưa có dòng nhật ký nào</strong><p>Chọn “Thêm nhật ký”, chọn địa điểm rồi ghi lại cảm nhận và ảnh của bạn.</p></div>}
        </section>
      )}

      {activeView === "personal" && !editingPlace && !pendingCoordinates && !selectedPlace && (
        <section className="memory-body">
          <div className="memory-section-heading memory-section-heading--action">
            <div><h3>Địa điểm của tôi</h3></div>
            <button type="button" className="memory-add-place" onClick={onStartPlacing}><Plus size={16} /> Thêm địa điểm</button>
          </div>
          {places.length ? places.map((place) => (
            <button type="button" className="memory-place-row" key={place.personal_place_id} onClick={() => onSelectPlace(place.personal_place_id)}>
              {imageUrl(place.image_url) ? <img src={imageUrl(place.image_url)} alt="" /> : <span className="memory-place-placeholder"><MapPin size={18} /></span>}
              <span className="memory-place-copy">
                <strong>{place.name || "Địa điểm chưa đặt tên"}</strong>
                {typeof place.address === "string" && place.address.trim() && <small className="memory-place-address">{place.address.trim()}</small>}
              </span>
              <MapPin className="memory-row-map-icon" size={16} aria-hidden="true" />
            </button>
          )) : <div className="memory-empty-card"><MapPin size={22} /><strong>Chưa có địa điểm cá nhân</strong><p>Dùng nút “Thêm địa điểm” phía trên để ghim một nơi lên bản đồ, rồi gắn ghi chú, ngày ghé thăm và ảnh nếu bạn muốn.</p></div>}
        </section>
      )}

      {activeView === "personal" && (editingPlace || pendingCoordinates) && (
        <section className="memory-body">
          <button type="button" className="memory-back" onClick={() => { setEditingPlace(null); if (!draft.personal_place_id) onCancelDraft(); }}><ArrowLeft size={15} /> Quay lại</button>
          <h3>{draft.personal_place_id ? "Chỉnh sửa địa điểm" : "Thêm địa điểm cá nhân"}</h3>
          {pendingCoordinates && <p className="memory-coordinate">Đã ghim vị trí trên bản đồ</p>}
          <form className="memory-form" onSubmit={savePlace}>
            <label>Tên địa điểm<input name="name" required maxLength="160" defaultValue={draft.name ?? ""} /></label>
            <label>Mô tả<textarea name="description" maxLength="5000" defaultValue={draft.description ?? ""} /></label>
            <label>Ngày ghé thăm<input type="date" name="visit_date" defaultValue={String(draft.visit_date ?? "").slice(0, 10)} /></label>
            <label>Ghi chú riêng<textarea name="personal_note" maxLength="5000" defaultValue={draft.personal_note ?? ""} /></label>
            <label className="memory-file-label"><ImagePlus size={16} /> Ảnh kỷ niệm<input type="file" name="image" accept="image/*,.heic,.heif" /></label>
            {draft.image_url && <label className="memory-remove-image"><input type="checkbox" name="remove_image" value="true" /> Bỏ ảnh hiện tại</label>}
            <button className="memory-primary" disabled={busy}>{busy ? "Đang lưu…" : "Lưu địa điểm"}</button>
          </form>
        </section>
      )}

      {activeView === "detail" && selectedPlace && !entryTarget && (
        <section className="memory-body">
          <button type="button" className="memory-back" onClick={() => { onSelectPlace(null); setView("personal"); }}><ArrowLeft size={15} /> Địa điểm của tôi</button>
          {imageUrl(selectedPlace.image_url) && <img className="memory-detail-image" src={imageUrl(selectedPlace.image_url)} alt={selectedPlace.name} />}
          <h3>{selectedPlace.name}</h3>
          {selectedPlace.description && <p>{selectedPlace.description}</p>}
          {selectedPlace.visit_date && <p className="memory-coordinate">Ghé thăm: {String(selectedPlace.visit_date).slice(0, 10)}</p>}
          <p className="memory-coordinate">Vị trí: {Number(selectedPlace.latitude).toFixed(5)}, {Number(selectedPlace.longitude).toFixed(5)}</p>
          {selectedPlace.personal_note && <blockquote>{selectedPlace.personal_note}</blockquote>}
          <div className="memory-detail-actions">
            <button type="button" onClick={() => setEditingPlace(selectedPlace)}>Chỉnh sửa</button>
            <button type="button" onClick={() => removePlace(selectedPlace)}>Xóa địa điểm</button>
          </div>
          <button type="button" className="memory-primary" onClick={() => beginEntryAt({ personalPlaceId: selectedPlace.personal_place_id, placeName: selectedPlace.name })}><Plus size={16} /> Thêm dòng nhật ký</button>
          <h4>Nhật ký tại đây</h4>
          {selectedEntries.length ? selectedEntries.map(entryCard) : <p className="memory-empty">Chưa có dòng nhật ký nào.</p>}
        </section>
      )}

      {entryTarget && (
        <section className="memory-body">
          <button type="button" className="memory-back" onClick={() => { setEntryTarget(null); setEditingEntry(null); setEntryPhotoFiles([]); }}><ArrowLeft size={15} /> Quay lại</button>
          <h3>{editingEntry ? "Sửa nhật ký" : "Một dòng trong nhật ký"}</h3>
          <p className="memory-coordinate">{editingEntry?.place_name || entryTarget.placeName || selectedPlace?.name || systemPlace?.name || "Địa điểm đã chọn"}</p>
          <form className="memory-form" onSubmit={saveEntry}>
            <label>Ngày viết<input type="date" name="entry_date" required defaultValue={String(editingEntry?.entry_date ?? today()).slice(0, 10)} /></label>
            <label>Cảm xúc<select name="emotion" defaultValue={editingEntry?.emotion ?? "Khác"}>{EMOTIONS.map((emotion) => <option key={emotion}>{emotion}</option>)}</select></label>
            {editingEntryImages.length > 0 && (
              <div className="memory-form-photo-block">
                <span>Ảnh hiện có · ảnh mới sẽ được thêm vào</span>
                <div className="memory-form-photo-grid">
                  {editingEntryImages.map((url, index) => <img key={`${url}-${index}`} src={imageUrl(url)} alt={`Ảnh hiện có ${index + 1}`} />)}
                </div>
              </div>
            )}
            {editingEntryImages.length > 0 && <label className="memory-remove-image"><input type="checkbox" name="remove_image" value="true" /> Bỏ ảnh hiện có và thay bằng ảnh mới</label>}
            <label className="memory-file-label"><ImagePlus size={16} /> Ảnh nhật ký · chọn nhiều ảnh<input type="file" name="images" accept="image/*,.heic,.heif" multiple onChange={(event) => {
              const files = Array.from(event.target.files ?? []);
              const clearExisting = Boolean(event.currentTarget.form?.elements.namedItem("remove_image")?.checked);
              const remainingSlots = Math.max(0, 8 - (clearExisting ? 0 : editingEntryImages.length) - entryPhotoFiles.length);
              if (files.length > remainingSlots) setError(`Mỗi dòng nhật ký có thể có tối đa 8 ảnh. Bạn còn ${remainingSlots} chỗ.`);
              else setError("");
              setEntryPhotoFiles((current) => [...current, ...files.slice(0, remainingSlots)]);
              event.target.value = "";
            }} /></label>
            <small className="memory-upload-hint">Chọn nhiều ảnh từ thư viện trên điện thoại · tối đa 8 ảnh, 8 MB mỗi ảnh.</small>
            {entryPhotoPreviews.length > 0 && (
              <div className="memory-form-photo-block">
                <span>Ảnh sẽ tải lên</span>
                <div className="memory-form-photo-grid">
                  {entryPhotoPreviews.map((url, index) => <div className="memory-pending-photo" key={`${url}-${index}`}><img src={url} alt={`Ảnh sắp tải lên ${index + 1}`} /><button type="button" aria-label={`Bỏ ảnh ${index + 1}`} onClick={() => setEntryPhotoFiles((current) => current.filter((_, fileIndex) => fileIndex !== index))}><X size={14} /></button></div>)}
                </div>
              </div>
            )}
            <label>Nội dung cảm nhận<textarea name="content" required maxLength="10000" defaultValue={editingEntry?.content ?? ""} /></label>
            <button className="memory-primary" disabled={busy}>{busy ? "Đang lưu…" : "Lưu nhật ký"}</button>
          </form>
        </section>
      )}
    </aside>
  );
}
