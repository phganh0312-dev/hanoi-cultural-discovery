import PlaceImage from './PlaceImage.jsx'

function formatPrice(minPrice, maxPrice) {
  if (minPrice == null && maxPrice == null) return 'Chưa có thông tin giá'
  const formatAmount = (value) => (Number(value) * 1000).toLocaleString('vi-VN')
  if (minPrice != null && maxPrice != null && Number(minPrice) === 0 && Number(maxPrice) === 0) {
    return 'Miễn phí'
  }
  if (minPrice == null) return `Tối đa ${formatAmount(maxPrice)} đ`
  if (maxPrice == null) return `Từ ${formatAmount(minPrice)} đ`
  return `${formatAmount(minPrice)} – ${formatAmount(maxPrice)} đ`
}

function PlaceList({ places, selectedPlaceId, onSelect, loading }) {
  return (
    <section className="place-list" aria-labelledby="places-heading">
      <h2 id="places-heading">Địa điểm ({places.length})</h2>
      {loading ? (
        <p className="status-message" role="status">Đang tải danh sách địa điểm...</p>
      ) : places.length === 0 ? (
        <p className="status-message">Không tìm thấy địa điểm phù hợp.</p>
      ) : (
        <div className="place-cards">
          {places.map((place) => (
            <button
              className="place-card"
              type="button"
              key={place.Place_id}
              aria-pressed={selectedPlaceId === place.Place_id}
              onClick={() => onSelect(place)}
            >
              <PlaceImage className="place-card-image" imageUrl={place.Image_url ?? place.image_url} alt="" />
              <h3>{place.Name}</h3>
              <p>{place.Address || 'Chưa cập nhật địa chỉ'}{place.Ward ? `, ${place.Ward}` : ''}</p>
              <p>{formatPrice(place.Min_price, place.Max_price)}</p>
              {place.Description && <p className="place-description">{place.Description}</p>}
            </button>
          ))}
        </div>
      )}
    </section>
  )
}

export default PlaceList
