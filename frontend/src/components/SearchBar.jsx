function SearchBar({
  keyword,
  onKeywordChange,
  categoryId,
  onCategoryChange,
  categories,
  onSearch,
  loading,
}) {
  return (
    <form className="search-panel" onSubmit={onSearch}>
      <input
        aria-label="Tìm địa điểm"
        placeholder="Tìm theo tên, địa chỉ..."
        value={keyword}
        onChange={(event) => onKeywordChange(event.target.value)}
      />
      <select
        aria-label="Lọc theo danh mục"
        value={categoryId}
        onChange={(event) => onCategoryChange(event.target.value)}
      >
        <option value="">Tất cả danh mục</option>
        {categories.map((category) => (
          <option key={category.Category_id} value={category.Category_id}>
            {category.Name}
          </option>
        ))}
      </select>
      <button type="submit" disabled={loading}>
        {loading ? 'Đang tìm...' : 'Tìm kiếm'}
      </button>
    </form>
  )
}

export default SearchBar
