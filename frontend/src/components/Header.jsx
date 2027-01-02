function Header() {
  return (
    <header className="site-header">
      <a className="brand" href={import.meta.env.BASE_URL} aria-label="Hanoi Cultural Map - trang chủ">
        <span className="brand-mark" aria-hidden="true">H</span>
        <span>Hanoi Cultural Map</span>
      </a>
      <p>Khám phá những điểm giao lưu văn hóa tại Hà Nội</p>
    </header>
  )
}

export default Header
