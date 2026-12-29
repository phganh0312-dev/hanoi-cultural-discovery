import { useEffect, useState } from 'react'
import Header from '../components/Header.jsx'
import MapView from '../components/MapView.jsx'
import PlaceList from '../components/PlaceList.jsx'
import SearchBar from '../components/SearchBar.jsx'
import { getCategories, getPlaces } from '../services/api.js'

function getErrorMessage(error) {
  return error instanceof Error ? error.message : 'Đã xảy ra lỗi không xác định.'
}

function Home() {
  const [categories, setCategories] = useState([])
  const [places, setPlaces] = useState([])
  const [keyword, setKeyword] = useState('')
  const [categoryId, setCategoryId] = useState('')
  const [filters, setFilters] = useState({ keyword: '', categoryId: '' })
  const [selectedPlaceId, setSelectedPlaceId] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [categoryError, setCategoryError] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    getCategories({ signal: controller.signal })
      .then(setCategories)
      .catch((requestError) => {
        if (requestError.name !== 'AbortError') setCategoryError(getErrorMessage(requestError))
      })

    return () => controller.abort()
  }, [])

  useEffect(() => {
    const controller = new AbortController()

    getPlaces(filters, { signal: controller.signal })
      .then((results) => {
        setPlaces(results)
        setSelectedPlaceId((currentId) => (
          results.some((place) => place.Place_id === currentId) ? currentId : results[0]?.Place_id ?? null
        ))
      })
      .catch((requestError) => {
        if (requestError.name !== 'AbortError') setError(getErrorMessage(requestError))
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false)
      })

    return () => controller.abort()
  }, [filters])

  const selectedPlace = places.find((place) => place.Place_id === selectedPlaceId) ?? null

  function handleSearch(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setFilters({ keyword: keyword.trim(), categoryId })
  }

  function handleSelect(place) {
    setSelectedPlaceId(place.Place_id)
  }

  return (
    <div className="app-shell">
      <Header />
      <main className="page-content">
        <SearchBar
          keyword={keyword}
          onKeywordChange={setKeyword}
          categoryId={categoryId}
          onCategoryChange={setCategoryId}
          categories={categories}
          onSearch={handleSearch}
          loading={loading}
        />
        {categoryError && <p className="status-message status-error" role="alert">Không tải được danh mục: {categoryError}</p>}
        {error && <p className="status-message status-error" role="alert">Không tải được địa điểm: {error}</p>}
        <div className="results-layout">
          <PlaceList
            places={places}
            selectedPlaceId={selectedPlaceId}
            onSelect={handleSelect}
            loading={loading}
          />
          <MapView place={selectedPlace} />
        </div>
      </main>
    </div>
  )
}

export default Home
