import { useEffect, useRef, useState } from 'react'
import {
  ArrowLeft,
  Check,
  Clock3,
  Compass,
  Heart,
  KeyRound,
  LayoutDashboard,
  LogOut,
  MapPin,
  Pencil,
  ShieldCheck,
  Settings2,
  Sparkles,
  Upload,
  UserRound,
  X,
} from 'lucide-react'
import MintBlob from '../components/MintBlob.jsx'
import PlaceImage from '../components/PlaceImage.jsx'
import {
  changePassword,
  getExplorationHistory,
  getFavorites,
  removeFavorite,
  removeProfileAvatar,
  updateProfile,
  uploadProfileAvatar,
} from '../services/api.js'
import { getDiaryAIConsent, setDiaryAIConsent } from '../utils/diaryAIConsent.js'
import './ProfilePage.css'

const PROFILE_NAV = [
  { id: 'overview', label: 'Tổng quan', icon: LayoutDashboard },
  { id: 'favorites', label: 'Địa điểm yêu thích', icon: Heart },
  { id: 'history', label: 'Lịch sử khám phá', icon: Clock3 },
  { id: 'security', label: 'Bảo mật', icon: KeyRound },
  { id: 'settings', label: 'Cài đặt', icon: Settings2 },
]

function formatDate(value) {
  if (!value) return 'Chưa có thông tin'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return 'Chưa có thông tin'
  return new Intl.DateTimeFormat('vi-VN', { day: 'numeric', month: 'long', year: 'numeric' }).format(date)
}

function formatDateTime(value) {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return new Intl.DateTimeFormat('vi-VN', {
    day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit',
  }).format(date)
}

function FavoritePlaceImage({ imageUrl, variant }) {
  return (
    <span className={`profile-place-image-shell profile-place-image--${variant % 4}`} aria-hidden="true">
      <PlaceImage className="profile-place-image" imageUrl={imageUrl} alt="" />
      <span className="profile-place-image-pin"><MapPin size={14} fill="currentColor" /></span>
    </span>
  )
}

function ProfilePage({ user, onBack, onUserUpdated, onLogout, onSelectPlace, logoutError }) {
  const [activeSection, setActiveSection] = useState('overview')
  const [places, setPlaces] = useState([])
  const [listLoading, setListLoading] = useState(false)
  const [listError, setListError] = useState('')
  const [editingName, setEditingName] = useState(false)
  const [displayName, setDisplayName] = useState(user.display_name ?? '')
  const [profileMessage, setProfileMessage] = useState('')
  const [profileError, setProfileError] = useState('')
  const [profileSaving, setProfileSaving] = useState(false)
  const [avatarBusy, setAvatarBusy] = useState(false)
  const [avatarMessage, setAvatarMessage] = useState('')
  const [avatarError, setAvatarError] = useState('')
  const avatarInputRef = useRef(null)
  const [passwords, setPasswords] = useState({ current_password: '', new_password: '', confirm_password: '' })
  const [passwordMessage, setPasswordMessage] = useState('')
  const [passwordError, setPasswordError] = useState('')
  const [passwordSaving, setPasswordSaving] = useState(false)
  const [diaryAIConsent, setDiaryAIConsentState] = useState(() => getDiaryAIConsent(user.user_id))
  const isFavorites = activeSection === 'favorites'
  const isPlaceList = isFavorites || activeSection === 'history'
  const activeNav = PROFILE_NAV.find((item) => item.id === activeSection) ?? PROFILE_NAV[0]

  function toggleDiaryAIConsent() {
    const nextValue = diaryAIConsent === 'allowed' ? 'denied' : 'allowed'
    setDiaryAIConsentState(nextValue)
    setDiaryAIConsent(user.user_id, nextValue)
  }

  useEffect(() => {
    if (!isPlaceList) return undefined
    const controller = new AbortController()
    setListLoading(true)
    setListError('')
    const load = isFavorites ? getFavorites : getExplorationHistory
    load({ signal: controller.signal })
      .then((result) => setPlaces(result.data ?? []))
      .catch((error) => {
        if (error.name !== 'AbortError') setListError(error.message || 'Không thể tải danh sách lúc này.')
      })
      .finally(() => {
        if (!controller.signal.aborted) setListLoading(false)
      })
    return () => controller.abort()
  }, [isFavorites, isPlaceList])

  async function handleProfileSave(event) {
    event.preventDefault()
    setProfileMessage('')
    setProfileError('')
    const nextName = displayName.trim()
    if (!nextName) {
      setProfileError('Tên hiển thị không được để trống.')
      return
    }
    setProfileSaving(true)
    try {
      const updated = await updateProfile(nextName)
      onUserUpdated(updated)
      setEditingName(false)
      setProfileMessage('Tên hiển thị đã được cập nhật.')
    } catch (error) {
      setProfileError(error.message || 'Không thể cập nhật hồ sơ lúc này.')
    } finally {
      setProfileSaving(false)
    }
  }

  async function handleAvatarChange(event) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    setAvatarMessage('')
    setAvatarError('')
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      setAvatarError('Chọn ảnh PNG, JPG hoặc WEBP nhé.')
      return
    }
    if (file.size > 8 * 1024 * 1024) {
      setAvatarError('Ảnh đại diện cần nhỏ hơn 8 MB.')
      return
    }
    setAvatarBusy(true)
    try {
      const updated = await uploadProfileAvatar(file)
      onUserUpdated(updated)
      setAvatarMessage('Ảnh đại diện đã được cập nhật.')
    } catch (error) {
      setAvatarError(error.message || 'Không thể tải ảnh lên lúc này.')
    } finally {
      setAvatarBusy(false)
    }
  }

  async function handleAvatarRemove() {
    setAvatarBusy(true)
    setAvatarMessage('')
    setAvatarError('')
    try {
      const updated = await removeProfileAvatar()
      onUserUpdated(updated)
      setAvatarMessage('Đã gỡ ảnh đại diện.')
    } catch (error) {
      setAvatarError(error.message || 'Không thể gỡ ảnh đại diện lúc này.')
    } finally {
      setAvatarBusy(false)
    }
  }

  async function handlePasswordChange(event) {
    event.preventDefault()
    setPasswordMessage('')
    setPasswordError('')
    if (passwords.new_password.length < 8) {
      setPasswordError('Mật khẩu mới cần có ít nhất 8 ký tự.')
      return
    }
    if (passwords.new_password !== passwords.confirm_password) {
      setPasswordError('Mật khẩu xác nhận chưa khớp.')
      return
    }
    setPasswordSaving(true)
    try {
      const result = await changePassword(passwords)
      setPasswordMessage(result.message || 'Đổi mật khẩu thành công.')
      setPasswords({ current_password: '', new_password: '', confirm_password: '' })
    } catch (error) {
      setPasswordError(error.message || 'Không thể đổi mật khẩu lúc này.')
    } finally {
      setPasswordSaving(false)
    }
  }

  async function handleRemoveFavorite(placeId) {
    try {
      await removeFavorite(placeId)
      setPlaces((current) => current.filter((place) => (place.place_id ?? place.Place_id) !== placeId))
    } catch (error) {
      setListError(error.message || 'Không thể cập nhật danh sách yêu thích.')
    }
  }

  function renderPlaces() {
    if (listError && places.length === 0) return <p className="profile-inline-error" role="alert">{listError}</p>
    if (listLoading) return <div className="profile-list-state"><span className="profile-loader" /> Đang tải danh sách của bạn…</div>
    if (places.length === 0) {
      return (
        <div className="profile-empty-state">
          <span className="profile-empty-icon">{isFavorites ? <Heart size={23} /> : <Compass size={23} />}</span>
          <h3>{isFavorites ? 'Chưa có địa điểm yêu thích' : 'Hành trình còn đang chờ bạn'}</h3>
          <p>{isFavorites ? 'Chạm vào biểu tượng trái tim tại một địa điểm trên bản đồ để lưu lại nhé.' : 'Mở một địa điểm trên bản đồ để ghi lại chuyến khám phá.'}</p>
          <button type="button" className="profile-button profile-button--mint" onClick={onBack}>Khám phá bản đồ <MapPin size={15} /></button>
        </div>
      )
    }
    return (
      <div className={isFavorites ? 'profile-place-list' : 'profile-history-list'}>
        {places.map((place, index) => {
          const placeId = place.place_id ?? place.Place_id
          const placeName = place.name ?? place.Name ?? 'Một góc Hà Nội'
          const placeAddress = place.address ?? place.Address ?? place.ward ?? place.Ward
          const stamp = isFavorites ? place.saved_at : place.visited_at
          if (isFavorites) {
            return (
              <article className="profile-favorite-card" key={place.favorite_id ?? placeId}>
                <button className="profile-favorite-open" type="button" onClick={() => onSelectPlace?.(place)} aria-label={`Mở ${placeName} trên bản đồ`}>
                  <FavoritePlaceImage imageUrl={place.image_url ?? place.Image_url} variant={index} />
                  <span className="profile-favorite-details">
                    <strong>{placeName}</strong>
                    <span className="profile-favorite-address"><MapPin size={13} /> {placeAddress || 'Địa chỉ đang được cập nhật'}</span>
                    <span className="profile-favorite-description">{place.description ?? place.Description ?? 'Một góc Hà Nội với những câu chuyện đang chờ bạn khám phá.'}</span>
                    <small>Đã lưu{stamp ? ` · ${formatDateTime(stamp)}` : ''}</small>
                  </span>
                </button>
                <button type="button" className="profile-remove-favorite" onClick={() => handleRemoveFavorite(placeId)} aria-label={`Bỏ yêu thích ${placeName}`} title="Bỏ yêu thích"><Heart size={17} fill="currentColor" /></button>
              </article>
            )
          }
          return (
            <button className="profile-history-item" key={`${placeId}-${stamp ?? index}`} type="button" onClick={() => onSelectPlace?.(place)}>
              <PlaceImage
                className={`profile-history-art profile-history-art--${index % 4}`}
                imageUrl={place.image_url ?? place.Image_url}
                alt=""
              />
              <span className="profile-history-copy">
                <strong>{placeName}</strong>
                <span>{place.category_name ?? place.Category_name ?? placeAddress ?? 'Địa điểm văn hóa Hà Nội'}</span>
                <small>Khám phá gần đây{stamp ? ` · ${formatDateTime(stamp)}` : ''}</small>
              </span>
              <MapPin className="profile-history-pin" size={17} />
            </button>
          )
        })}
      </div>
    )
  }

  return (
    <main className="profile-admin-app">
      <aside className="profile-admin-sidebar">
        <a className="profile-admin-brand" href="/" onClick={(event) => { event.preventDefault(); onBack() }}>
          <span className="profile-admin-brand-mark"><MapPin size={19} /></span>
          <span><strong>HÀ NỘI</strong><small>CULTURAL DISCOVERY</small></span>
        </a>

        <p className="profile-admin-side-label">KHÔNG GIAN CỦA BẠN</p>
        <div className="profile-admin-user">
          <span className="profile-admin-avatar">
            {user.avatar_url ? <img src={user.avatar_url} alt="" /> : <UserRound size={21} />}
          </span>
          {editingName ? (
            <form className="profile-user-edit-form" onSubmit={handleProfileSave}>
              <label className="profile-visually-hidden" htmlFor="profile-display-name">Tên hiển thị</label>
              <input id="profile-display-name" maxLength={80} value={displayName} onChange={(event) => setDisplayName(event.target.value)} autoFocus />
              <div className="profile-user-edit-actions">
                <button type="button" aria-label="Hủy sửa tên" onClick={() => { setEditingName(false); setDisplayName(user.display_name || ''); setProfileError('') }}><X size={13} /></button>
                <button type="submit" aria-label="Lưu tên hiển thị" disabled={profileSaving}><Check size={13} /></button>
              </div>
            </form>
          ) : (
            <div className="profile-admin-user-copy">
              <strong>{user.display_name || user.username}</strong>
              <small>@{user.username}</small>
              <button type="button" className="profile-user-edit-button" aria-label="Chỉnh sửa tên hiển thị" title="Chỉnh sửa tên hiển thị" onClick={() => { setProfileMessage(''); setProfileError(''); setEditingName(true) }}><Pencil size={13} /></button>
            </div>
          )}
          {profileError && <p className="profile-user-edit-error" role="alert">{profileError}</p>}
          {profileMessage && <p className="profile-user-edit-success" role="status"><Check size={11} /> Đã cập nhật tên.</p>}
        </div>
        <nav className="profile-admin-navigation" aria-label="Điều hướng hồ sơ">
          {PROFILE_NAV.map(({ id, label, icon: Icon }) => (
            <button key={id} type="button" className={activeSection === id ? 'is-active' : ''} onClick={() => setActiveSection(id)} aria-current={activeSection === id ? 'page' : undefined}>
              <Icon size={17} /><span>{label}</span>
            </button>
          ))}
        </nav>

        <div className="profile-admin-sidebar-bottom">
          <button className="profile-side-action" type="button" onClick={onBack}><ArrowLeft size={16} /><span>Quay lại bản đồ</span></button>
          <button className="profile-side-action profile-side-action--logout" type="button" onClick={onLogout}><LogOut size={16} /><span>Đăng xuất</span></button>
          <div className="profile-sidebar-note"><Sparkles size={14} /> Mỗi chuyến đi là một câu chuyện</div>
        </div>
      </aside>

      <section className="profile-admin-workspace">
        <header className="profile-admin-topbar">
          <div><span>Hồ sơ cá nhân</span><span className="profile-topbar-divider">/</span><strong>{activeNav.label}</strong></div>
          <span className="profile-account-role"><ShieldCheck size={15} /> {user.role === 'admin' ? 'Quản trị viên' : 'Người khám phá'}</span>
        </header>
        <div className="profile-admin-content">
          {logoutError && <p className="profile-logout-error" role="alert">{logoutError}</p>}

          {activeSection === 'overview' && (
            <>
              <section className="profile-welcome-banner">
                <div className="profile-welcome-copy">
                  <span className="profile-eyebrow"><Sparkles size={14} /> GÓC NHỎ CỦA BẠN</span>
                  <h1>Chào, {user.display_name || user.username}!</h1>
                  <p>Hồ sơ và hành trình khám phá Hà Nội của bạn.</p>
                </div>
                <MintBlob className="profile-dino" label="Cục bông xanh mint đồng hành" />
                <span className="profile-welcome-sparkle profile-welcome-sparkle--one">✦</span>
                <span className="profile-welcome-sparkle profile-welcome-sparkle--two">✧</span>
              </section>

              <div className="profile-overview-grid">
                <section className="profile-panel profile-personal-panel">
                  <div className="profile-panel-heading">
                    <div><p className="profile-kicker">THÔNG TIN TÀI KHOẢN</p><h2>Thông tin cá nhân</h2></div>
                    <span className="profile-heading-icon profile-heading-icon--mint"><UserRound size={18} /></span>
                  </div>
                  <div className="profile-avatar-editor">
                    <div className="profile-avatar-large">
                      {user.avatar_url ? <img src={user.avatar_url} alt="Ảnh đại diện" /> : <UserRound size={34} />}
                    </div>
                    <div className="profile-avatar-actions">
                      <strong>Ảnh đại diện</strong>
                      <span>PNG, JPG hoặc WEBP · tối đa 8 MB</span>
                      <div className="profile-avatar-buttons">
                        <input ref={avatarInputRef} className="profile-file-input" type="file" accept="image/png,image/jpeg,image/webp" onChange={handleAvatarChange} />
                        <button className="profile-button profile-button--mint" type="button" onClick={() => avatarInputRef.current?.click()} disabled={avatarBusy}>
                          <Upload size={15} /> {avatarBusy ? 'Đang tải…' : 'Tải ảnh lên'}
                        </button>
                        {user.avatar_url && <button className="profile-button profile-button--quiet" type="button" onClick={handleAvatarRemove} disabled={avatarBusy}><X size={14} /> Gỡ ảnh</button>}
                      </div>
                    </div>
                  </div>
                  {avatarError && <p className="profile-inline-error" role="alert">{avatarError}</p>}
                  {avatarMessage && <p className="profile-inline-success" role="status"><Check size={14} /> {avatarMessage}</p>}
                  <div className="profile-info-list">
                    <div><span>Username</span><strong>{user.username}</strong><small>Username không thể thay đổi</small></div>
                    <div><span>Vai trò</span><strong>{user.role === 'admin' ? 'Quản trị viên' : 'Người dùng'}</strong></div>
                    <div><span>Ngày tham gia</span><strong>{formatDate(user.created_at)}</strong></div>
                  </div>
                </section>

              </div>
            </>
          )}

          {(activeSection === 'favorites' || activeSection === 'history') && (
            <section className="profile-panel profile-list-panel">
              <div className="profile-panel-heading">
                <div><p className="profile-kicker">HÀNH TRÌNH CỦA BẠN</p><h1>{isFavorites ? 'Địa điểm yêu thích' : 'Lịch sử khám phá'}</h1><p className="profile-panel-subtitle">{isFavorites ? 'Những nơi bạn muốn ghé thăm hoặc muốn nhớ mãi.' : 'Các địa điểm bạn đã mở trên bản đồ.'}</p></div>
                <span className={`profile-heading-icon ${isFavorites ? 'profile-heading-icon--pink' : 'profile-heading-icon--yellow'}`}>{isFavorites ? <Heart size={18} /> : <Compass size={18} />}</span>
              </div>
              {listError && places.length > 0 && <p className="profile-inline-error" role="alert">{listError}</p>}
              {renderPlaces()}
            </section>
          )}

          {activeSection === 'security' && (
            <section className="profile-panel profile-security-panel">
              <div className="profile-panel-heading">
                <div><p className="profile-kicker">GIỮ TÀI KHOẢN AN TOÀN</p><h1>Đổi mật khẩu</h1><p className="profile-panel-subtitle">Nhập mật khẩu hiện tại để xác nhận thay đổi.</p></div>
                <span className="profile-heading-icon profile-heading-icon--yellow"><KeyRound size={18} /></span>
              </div>
              <form className="profile-password-form" onSubmit={handlePasswordChange}>
                <label>Mật khẩu hiện tại<input type="password" autoComplete="current-password" value={passwords.current_password} onChange={(event) => { setPasswords({ ...passwords, current_password: event.target.value }); setPasswordError(''); setPasswordMessage('') }} required /></label>
                <div className="profile-password-pair">
                  <label>Mật khẩu mới<input type="password" autoComplete="new-password" minLength={8} value={passwords.new_password} onChange={(event) => { setPasswords({ ...passwords, new_password: event.target.value }); setPasswordError(''); setPasswordMessage('') }} required /></label>
                  <label>Xác nhận mật khẩu mới<input type="password" autoComplete="new-password" minLength={8} value={passwords.confirm_password} onChange={(event) => { setPasswords({ ...passwords, confirm_password: event.target.value }); setPasswordError(''); setPasswordMessage('') }} required /></label>
                </div>
                <div className="profile-password-footer"><p><ShieldCheck size={15} /> Mật khẩu hiện tại sẽ được kiểm tra trước khi đổi.</p><button type="submit" className="profile-button profile-button--forest" disabled={passwordSaving}>{passwordSaving ? 'Đang cập nhật…' : 'Cập nhật mật khẩu'}</button></div>
                {passwordError && <p className="profile-inline-error" role="alert">{passwordError}</p>}
                {passwordMessage && <p className="profile-inline-success" role="status"><Check size={14} /> {passwordMessage}</p>}
              </form>
            </section>
          )}

          {activeSection === 'settings' && (
            <section className="profile-panel profile-settings-panel">
              <div className="profile-panel-heading">
                <div><p className="profile-kicker">QUYỀN RIÊNG TƯ</p><h1>Cài đặt AI</h1><p className="profile-panel-subtitle">Bạn chọn những thông tin AI được dùng để cá nhân hoá gợi ý.</p></div>
                <span className="profile-heading-icon profile-heading-icon--mint"><Settings2 size={18} /></span>
              </div>
              <div className="profile-setting-row">
                <div className="profile-setting-copy">
                  <strong>Cho phép AI tham khảo nhật ký</strong>
                  <p>Khi bật, nội dung, địa điểm và cảm xúc của tối đa 24 dòng nhật ký gần đây có thể được gửi tới AI. Ảnh không được gửi. Bạn có thể tắt bất cứ lúc nào.</p>
                  <span className={diaryAIConsent === 'allowed' ? 'profile-setting-status is-enabled' : 'profile-setting-status'} role="status">
                    {diaryAIConsent === 'allowed' ? 'Đang bật' : 'Đang tắt'}
                  </span>
                </div>
                <button
                  type="button"
                  className={`profile-setting-switch${diaryAIConsent === 'allowed' ? ' is-enabled' : ''}`}
                  role="switch"
                  aria-checked={diaryAIConsent === 'allowed'}
                  aria-label="Cho phép AI tham khảo nhật ký"
                  onClick={toggleDiaryAIConsent}
                >
                  <span />
                </button>
              </div>
            </section>
          )}

          <footer className="profile-footer"><span>Hanoi Cultural Discovery</span><span>Thêm một góc phố vào câu chuyện của bạn <span className="profile-footer-star">✦</span></span></footer>
        </div>
      </section>
    </main>
  )
}

export default ProfilePage
