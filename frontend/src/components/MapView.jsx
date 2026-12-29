function MapView({ place }) {
  const latitude = Number(place?.Latitude)
  const longitude = Number(place?.Longitude)
  const hasCoordinates = Number.isFinite(latitude) && Number.isFinite(longitude)

  if (!hasCoordinates) {
    return (
      <section className="map-panel" aria-labelledby="map-heading">
        <h2 id="map-heading">Bản đồ</h2>
        <div className="map-empty">
          {place ? 'Địa điểm này chưa có tọa độ.' : 'Chọn một địa điểm có tọa độ để xem trên bản đồ.'}
        </div>
      </section>
    )
  }

  const padding = 0.015
  const bounds = [
    longitude - padding,
    latitude - padding,
    longitude + padding,
    latitude + padding,
  ].join(',')
  const mapUrl = `https://www.openstreetmap.org/export/embed.html?bbox=${bounds}&layer=mapnik&marker=${latitude},${longitude}`

  return (
    <section className="map-panel" aria-labelledby="map-heading">
      <h2 id="map-heading">Bản đồ{place.Name ? `: ${place.Name}` : ''}</h2>
      <iframe
        className="map-frame"
        title={`Bản đồ vị trí ${place.Name || 'địa điểm'}`}
        src={mapUrl}
        loading="lazy"
        referrerPolicy="no-referrer"
      />
      <a href={`https://www.openstreetmap.org/?mlat=${latitude}&mlon=${longitude}#map=16/${latitude}/${longitude}`} target="_blank" rel="noreferrer">
        Mở bản đồ lớn
      </a>
    </section>
  )
}

export default MapView
