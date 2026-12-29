import { useEffect, useMemo, useState } from 'react'
import {
  ArrowLeft,
  CalendarDays,
  Check,
  ChevronRight,
  Image as ImageIcon,
  LayoutDashboard,
  LockKeyhole,
  LogOut,
  MapPin,
  Pencil,
  Plus,
  Search,
  ShieldCheck,
  Shapes,
  Tag,
  Trash2,
  UnlockKeyhole,
  Upload,
  Users,
  X,
} from 'lucide-react'
import {
  deleteAdminRecord,
  getAdminAccounts,
  getAdminDashboard,
  getAdminRecords,
  saveAdminRecord,
  uploadAdminImage,
  updateAccountLock,
} from '../services/adminApi.js'
import { prepareImageUpload } from '../utils/prepareImageUpload.js'
import './AdminPage.css'

const NAV_ITEMS = [
  { id: 'dashboard', label: 'Tổng quan', icon: LayoutDashboard },
  { id: 'accounts', label: 'Tài khoản', icon: Users },
  { id: 'places', label: 'Địa điểm', icon: MapPin },
  { id: 'categories', label: 'Loại địa điểm', icon: Shapes },
  { id: 'tags', label: 'Đặc điểm', icon: Tag },
  { id: 'events', label: 'Sự kiện', icon: CalendarDays },
]

function normalizeTimeValue(value) {
  if (value == null || value === '') return ''
  if (typeof value === 'number' && Number.isFinite(value)) {
    const totalSeconds = Math.max(0, Math.min(86399, Math.trunc(value)))
    return `${String(Math.floor(totalSeconds / 3600)).padStart(2, '0')}:${String(Math.floor((totalSeconds % 3600) / 60)).padStart(2, '0')}`
  }
  const text = String(value).trim()
  const match = text.match(/^(\d{1,2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?$/)
  if (!match) return ''
  const hours = Number(match[1])
  const minutes = Number(match[2])
  const seconds = match[3] == null ? 0 : Number(match[3])
  if (hours > 23 || minutes > 59 || seconds > 59) return ''
  return `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}`
}

const ENTITY_CONFIG = {
  places: {
    title: 'Địa điểm',
    idField: 'place_id',
    fields: [
      { key: 'place_id', label: 'Mã địa điểm', required: true, maxLength: 10 },
      { key: 'name', label: 'Tên địa điểm', required: true, maxLength: 255 },
      { key: 'category_id', label: 'Loại địa điểm', type: 'select', optionSet: 'categories' },
      { key: 'address', label: 'Địa chỉ', maxLength: 255 },
      { key: 'ward', label: 'Phường / xã', maxLength: 150 },
      { key: 'latitude', label: 'Vĩ độ', type: 'number', step: 'any' },
      { key: 'longitude', label: 'Kinh độ', type: 'number', step: 'any' },
      { key: 'min_price', label: 'Giá thấp nhất', type: 'number', min: 0, step: 'any' },
      { key: 'max_price', label: 'Giá cao nhất', type: 'number', min: 0, step: 'any' },
      { key: 'open_time', label: 'Giờ mở cửa', type: 'time' },
      { key: 'close_time', label: 'Giờ đóng cửa', type: 'time' },
      { key: 'opening_days', label: 'Ngày hoạt động', maxLength: 255 },
      { key: 'phone', label: 'Số điện thoại', maxLength: 50 },
      { key: 'information_page', label: 'Trang thông tin', maxLength: 500 },
      { key: 'image_url', label: 'URL hình ảnh', maxLength: 500 },
      { key: 'description', label: 'Mô tả', type: 'textarea', full: true },
    ],
    columns: [
      { key: 'place_id', label: 'Mã' },
      { key: 'name', label: 'Địa điểm' },
      { key: 'category_name', label: 'Loại' },
      { key: 'address', label: 'Địa chỉ' },
    ],
  },
  categories: {
    title: 'Loại địa điểm',
    idField: 'category_id',
    fields: [
      { key: 'category_id', label: 'Mã loại', required: true, maxLength: 10 },
      { key: 'name', label: 'Tên loại địa điểm', required: true, maxLength: 150 },
    ],
    columns: [{ key: 'category_id', label: 'Mã' }, { key: 'name', label: 'Tên loại địa điểm' }],
  },
  tags: {
    title: 'Đặc điểm',
    idField: 'tag_id',
    fields: [
      { key: 'tag_id', label: 'Mã đặc điểm', required: true, maxLength: 10 },
      { key: 'name', label: 'Tên đặc điểm', required: true, maxLength: 150 },
      { key: 'tag_group', label: 'Nhóm', maxLength: 100 },
      { key: 'description', label: 'Mô tả', type: 'textarea', full: true },
    ],
    columns: [
      { key: 'tag_id', label: 'Mã' },
      { key: 'name', label: 'Đặc điểm' },
      { key: 'tag_group', label: 'Nhóm' },
      { key: 'description', label: 'Mô tả' },
    ],
  },
  events: {
    title: 'Sự kiện',
    idField: 'event_id',
    fields: [
      { key: 'event_id', label: 'Mã sự kiện', required: true, maxLength: 10 },
      { key: 'place_id', label: 'Địa điểm tổ chức', type: 'select', optionSet: 'places', required: true },
      { key: 'name', label: 'Tên sự kiện', required: true, maxLength: 255 },
      { key: 'event_type', label: 'Loại sự kiện', maxLength: 150 },
      { key: 'registration_url', label: 'Đường dẫn đăng ký', maxLength: 500 },
      { key: 'min_price', label: 'Giá thấp nhất', type: 'number', min: 0, step: 'any' },
      { key: 'max_price', label: 'Giá cao nhất', type: 'number', min: 0, step: 'any' },
      { key: 'description', label: 'Mô tả', type: 'textarea', full: true },
    ],
    columns: [
      { key: 'event_id', label: 'Mã' },
      { key: 'name', label: 'Sự kiện' },
      { key: 'place_name', label: 'Địa điểm' },
      { key: 'event_type', label: 'Loại' },
    ],
  },
}

const STAT_CARDS = [
  { key: 'total_places', label: 'Địa điểm', icon: MapPin, tone: 'mint' },
  { key: 'total_accounts', label: 'Tài khoản', icon: Users, tone: 'pink' },
  { key: 'total_favorites', label: 'Lượt yêu thích', icon: ShieldCheck, tone: 'yellow' },
  { key: 'total_events', label: 'Sự kiện', icon: CalendarDays, tone: 'lilac' },
]

function formatDate(value) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '—'
  return new Intl.DateTimeFormat('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' }).format(date)
}

function AdminAccessDenied({ onBack, onLogin }) {
  return (
    <main className="admin-guard-page">
      <section className="admin-guard-card">
        <span className="admin-guard-icon"><LockKeyhole size={28} /></span>
        <p className="admin-eyebrow">KHU VỰC QUẢN TRỊ</p>
        <h1>Không có quyền truy cập</h1>
        <p>Trang này chỉ dành cho tài khoản có vai trò quản trị viên.</p>
        <div className="admin-guard-actions">
          <button type="button" className="admin-button admin-button--light" onClick={onBack}>Về bản đồ</button>
          <button type="button" className="admin-button admin-button--primary" onClick={onLogin}>Đăng nhập</button>
        </div>
      </section>
    </main>
  )
}

function AdminPage({ user, onBack, onLogout, logoutError }) {
  const [section, setSection] = useState('dashboard')
  const [dashboard, setDashboard] = useState(null)
  const [records, setRecords] = useState([])
  const [accounts, setAccounts] = useState([])
  const [accountTotal, setAccountTotal] = useState(0)
  const [accountOffset, setAccountOffset] = useState(0)
  const [references, setReferences] = useState({ categories: [], places: [] })
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [uploadingImage, setUploadingImage] = useState(false)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [revision, setRevision] = useState(0)
  const [query, setQuery] = useState('')
  const [accountQuery, setAccountQuery] = useState('')
  const [editor, setEditor] = useState(null)
  const [busyAccount, setBusyAccount] = useState(null)

  useEffect(() => {
    let active = true
    Promise.all([getAdminDashboard(), getAdminRecords('categories'), getAdminRecords('places')])
      .then(([stats, categories, places]) => {
        if (!active) return
        setDashboard(stats)
        setReferences({ categories: categories.data ?? [], places: places.data ?? [] })
      })
      .catch((requestError) => {
        if (active) setError(requestError.message || 'Không thể tải thông tin quản trị.')
      })
    return () => { active = false }
  }, [revision])

  useEffect(() => {
    if (section === 'dashboard') return undefined
    let active = true
    setLoading(true)
    setError('')
    if (section === 'accounts') {
      const timer = window.setTimeout(() => {
        getAdminAccounts(accountQuery, accountOffset)
          .then((result) => {
            if (!active) return
            setAccounts(result.data ?? [])
            setAccountTotal(result.total ?? 0)
          })
          .catch((requestError) => { if (active) setError(requestError.message) })
          .finally(() => { if (active) setLoading(false) })
      }, 220)
      return () => { active = false; window.clearTimeout(timer) }
    }
    const timer = window.setTimeout(() => {
      getAdminRecords(section, query)
        .then((result) => { if (active) setRecords(result.data ?? []) })
        .catch((requestError) => { if (active) setError(requestError.message) })
        .finally(() => { if (active) setLoading(false) })
    }, 180)
    return () => { active = false; window.clearTimeout(timer) }
  }, [section, query, accountQuery, accountOffset, revision])

  const visibleRecords = useMemo(() => {
    const normalized = query.trim().toLocaleLowerCase('vi')
    if (!normalized) return records
    return records.filter((record) => Object.values(record).some((value) => String(value ?? '').toLocaleLowerCase('vi').includes(normalized)))
  }, [records, query])

  function startCreate() {
    const config = ENTITY_CONFIG[section]
    const values = Object.fromEntries(config.fields.map((field) => [field.key, '']))
    setEditor({ editing: false, values })
    setError('')
  }

  function startEdit(record) {
    const config = ENTITY_CONFIG[section]
    const values = Object.fromEntries(config.fields.map((field) => [field.key, record[field.key] ?? '']))
    setEditor({ editing: true, values })
    setError('')
  }

  async function submitEditor(event) {
    event.preventDefault()
    setSaving(true)
    setError('')
    setNotice('')
    const values = { ...editor.values }
    const config = ENTITY_CONFIG[section]
    const recordId = values[config.idField]
    if (editor.editing) delete values[config.idField]
    for (const field of config.fields) {
      if (field.type === 'number') values[field.key] = values[field.key] === '' ? null : Number(values[field.key])
      else if (field.type === 'time') values[field.key] = normalizeTimeValue(values[field.key]) || null
      else if (!field.required && values[field.key] === '') values[field.key] = null
    }
    try {
      await saveAdminRecord(section, editor.editing ? recordId : null, values)
      setEditor(null)
      setNotice(editor.editing ? 'Đã cập nhật dữ liệu.' : 'Đã thêm dữ liệu mới.')
      setRevision((current) => current + 1)
    } catch (requestError) {
      setError(requestError.message || 'Không thể lưu dữ liệu.')
    } finally {
      setSaving(false)
    }
  }

  async function handleImageUpload(event) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    setUploadingImage(true)
    setError('')
    try {
      const preparedImage = await prepareImageUpload(file)
      const result = await uploadAdminImage(preparedImage)
      setEditor((current) => ({
        ...current,
        values: { ...current.values, image_url: result.url },
      }))
      setNotice('Tải ảnh xong. Hãy lưu địa điểm để áp dụng ảnh này.')
    } catch (requestError) {
      setError(requestError.message || 'Không thể tải ảnh lên.')
    } finally {
      setUploadingImage(false)
    }
  }

  async function removeRecord(record) {
    const config = ENTITY_CONFIG[section]
    const id = record[config.idField]
    if (!window.confirm(`Xóa “${record.name ?? id}”? Hành động này không thể hoàn tác.`)) return
    setError('')
    setNotice('')
    try {
      await deleteAdminRecord(section, id)
      setNotice('Đã xóa dữ liệu.')
      setRevision((current) => current + 1)
    } catch (requestError) {
      setError(requestError.message || 'Không thể xóa dữ liệu.')
    }
  }

  async function toggleAccount(account) {
    const locked = account.status !== 'locked'
    setBusyAccount(account.user_id)
    setError('')
    setNotice('')
    try {
      await updateAccountLock(account.user_id, locked)
      setAccounts((current) => current.map((item) => item.user_id === account.user_id ? { ...item, status: locked ? 'locked' : 'active' } : item))
      setNotice(locked ? `Đã khóa tài khoản @${account.username}.` : `Đã mở khóa tài khoản @${account.username}.`)
      setRevision((current) => current + 1)
    } catch (requestError) {
      setError(requestError.message || 'Không thể cập nhật tài khoản.')
    } finally {
      setBusyAccount(null)
    }
  }

  const activeNav = NAV_ITEMS.find((item) => item.id === section)
  const sectionConfig = ENTITY_CONFIG[section]

  function renderField(field) {
    const rawValue = editor.values[field.key] ?? ''
    const value = field.type === 'time' ? normalizeTimeValue(rawValue) : rawValue
    const disabledId = editor.editing && field.key === sectionConfig.idField
    const setValue = (nextValue) => setEditor((current) => ({
      ...current,
      values: { ...current.values, [field.key]: nextValue },
    }))
    const label = <span className="admin-field-label">{field.label}{field.required && <b> *</b>}</span>
    if (field.type === 'select') {
      const options = references[field.optionSet] ?? []
      const optionId = field.optionSet === 'categories' ? 'category_id' : 'place_id'
      return (
        <label className={`admin-field ${field.full ? 'admin-field--full' : ''}`} key={field.key}>
          {label}
          <select value={value} required={field.required} onChange={(event) => setValue(event.target.value)}>
            {!field.required && <option value="">Chưa phân loại</option>}
            {options.map((option) => <option key={option[optionId]} value={option[optionId]}>{option.name}</option>)}
          </select>
        </label>
      )
    }
    const common = {
      id: `admin-field-${field.key}`,
      value,
      required: field.required,
      disabled: disabledId,
      maxLength: field.maxLength,
      onChange: (event) => setValue(event.target.value),
    }
    return (
      <label className={`admin-field ${field.full ? 'admin-field--full' : ''}`} key={field.key} htmlFor={common.id}>
        {label}
        {field.type === 'textarea'
          ? <textarea {...common} rows={4} />
          : <input {...common} type={field.type ?? 'text'} min={field.min} step={field.step} />}
      </label>
    )
  }

  return (
    <main className="admin-app">
      <aside className="admin-sidebar">
        <a className="admin-brand" href="/" onClick={(event) => { event.preventDefault(); onBack() }}>
          <span className="admin-brand-mark"><MapPin size={18} /></span>
          <span><strong>HANOI</strong><small>CULTURAL DISCOVERY</small></span>
        </a>
        <div className="admin-side-label">KHÔNG GIAN QUẢN TRỊ</div>
        <nav className="admin-navigation" aria-label="Điều hướng quản trị">
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => (
            <button type="button" className={section === id ? 'is-active' : ''} key={id} onClick={() => { setSection(id); setError(''); setNotice('') }}>
              <Icon size={17} /><span>{label}</span>{section === id && <ChevronRight size={15} className="admin-nav-chevron" />}
            </button>
          ))}
        </nav>
        <div className="admin-sidebar-bottom">
          <div className="admin-user-chip"><span className="admin-user-avatar"><ShieldCheck size={17} /></span><span><strong>{user.display_name || user.username}</strong><small>Quản trị viên</small></span></div>
          <button type="button" className="admin-side-action" onClick={onBack}><ArrowLeft size={15} /> Về bản đồ</button>
          <button type="button" className="admin-side-action admin-side-action--logout" onClick={onLogout}><LogOut size={15} /> Đăng xuất</button>
        </div>
      </aside>

      <section className="admin-workspace">
        <header className="admin-topbar">
          <div><span className="admin-breadcrumb">Quản trị <ChevronRight size={13} /> {activeNav?.label}</span><h1>{section === 'dashboard' ? 'Tổng quan hệ thống' : `Quản lý ${activeNav?.label.toLocaleLowerCase('vi')}`}</h1></div>
          <div className="admin-topbar-user"><span className="admin-online-dot" /> Đang hoạt động <span className="admin-topbar-divider" /> {user.username}</div>
        </header>

        <div className="admin-content">
          {logoutError && <div className="admin-alert admin-alert--error" role="alert">{logoutError}</div>}
          {error && <div className="admin-alert admin-alert--error" role="alert">{error}</div>}
          {notice && <div className="admin-alert admin-alert--success" role="status"><Check size={15} />{notice}<button type="button" aria-label="Đóng thông báo" onClick={() => setNotice('')}><X size={14} /></button></div>}

          {section === 'dashboard' ? (
            <>
              <div className="admin-welcome-card"><div><span className="admin-eyebrow">HANOI CULTURAL DISCOVERY</span><h2>Chào {user.display_name || user.username}!</h2><p>Đây là tình hình hiện tại của hệ thống.</p></div><div className="admin-welcome-art"><span>✦</span><MapPin size={36} /><i /></div></div>
              <div className="admin-stats-grid">
                {STAT_CARDS.map(({ key, label, icon: Icon, tone }) => (
                  <article className="admin-stat-card" key={key}>
                    <span className={`admin-stat-icon admin-stat-icon--${tone}`}><Icon size={19} /></span>
                    <span className="admin-stat-label">{label}</span>
                    <strong>{dashboard ? Number(dashboard[key] ?? 0).toLocaleString('vi-VN') : '—'}</strong>
                    <small>Đang có trong hệ thống</small>
                  </article>
                ))}
              </div>
              <section className="admin-panel admin-quick-panel"><div className="admin-panel-heading"><div><span className="admin-eyebrow">TRUY CẬP NHANH</span><h2>Quản lý nội dung</h2></div><span className="admin-panel-caption">Dữ liệu được lưu trực tiếp vào MySQL</span></div><div className="admin-quick-grid">{NAV_ITEMS.slice(1).map(({ id, label, icon: Icon }) => <button type="button" key={id} onClick={() => setSection(id)}><span><Icon size={17} /></span><strong>{label}</strong><ChevronRight size={15} /></button>)}</div></section>
            </>
          ) : section === 'accounts' ? (
            <section className="admin-panel">
              <div className="admin-panel-heading"><div><span className="admin-eyebrow">THÀNH VIÊN</span><h2>Danh sách tài khoản</h2></div><span className="admin-total-pill">{accountTotal} tài khoản</span></div>
              <label className="admin-search"><Search size={17} /><input value={accountQuery} onChange={(event) => { setAccountQuery(event.target.value); setAccountOffset(0) }} placeholder="Tìm theo Username…" /><kbd>⌕</kbd></label>
              {error ? null : loading ? <div className="admin-loading">Đang tải tài khoản…</div> : accounts.length ? (
                <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Tài khoản</th><th>Display Name</th><th>Vai trò</th><th>Ngày đăng ký</th><th>Trạng thái</th><th>Thao tác</th></tr></thead><tbody>{accounts.map((account) => {
                  const canManage = account.role === 'user' && account.user_id !== user.user_id
                  return <tr key={account.user_id}><td><strong className="admin-username">@{account.username}</strong><small className="admin-row-id">ID {account.user_id}</small></td><td>{account.display_name}</td><td><span className={`admin-role-badge ${account.role === 'admin' ? 'admin-role-badge--admin' : ''}`}>{account.role === 'admin' ? 'Admin' : 'User'}</span></td><td>{formatDate(account.created_at)}</td><td><span className={`admin-status ${account.status === 'locked' ? 'admin-status--locked' : ''}`}><i />{account.status === 'locked' ? 'Đã khóa' : 'Hoạt động'}</span></td><td>{canManage ? <button type="button" className={`admin-row-action ${account.status === 'locked' ? 'is-unlock' : 'is-lock'}`} disabled={busyAccount === account.user_id} onClick={() => toggleAccount(account)}>{account.status === 'locked' ? <><UnlockKeyhole size={14} /> Mở khóa</> : <><LockKeyhole size={14} /> Khóa</>}</button> : <span className="admin-protected-note">Không thể thay đổi</span>}</td></tr>
                })}</tbody></table></div>
              ) : <div className="admin-empty">Không tìm thấy tài khoản phù hợp.</div>}
              {accountTotal > 50 && <div className="admin-pagination"><span>{accountOffset + 1}–{Math.min(accountOffset + accounts.length, accountTotal)} / {accountTotal}</span><button type="button" disabled={accountOffset === 0} onClick={() => setAccountOffset((offset) => Math.max(0, offset - 50))}>Trước</button><button type="button" disabled={accountOffset + 50 >= accountTotal} onClick={() => setAccountOffset((offset) => offset + 50)}>Tiếp</button></div>}
              <p className="admin-permission-note"><ShieldCheck size={15} /> Danh sách chỉ hiển thị thông tin công khai. Không có thao tác thay đổi vai trò quản trị.</p>
            </section>
          ) : (
            <section className="admin-panel">
              <div className="admin-panel-heading"><div><span className="admin-eyebrow">NỘI DUNG HỆ THỐNG</span><h2>{sectionConfig.title}</h2></div><button type="button" className="admin-button admin-button--primary" onClick={startCreate}><Plus size={16} /> Thêm {sectionConfig.title.toLocaleLowerCase('vi')}</button></div>
              <label className="admin-search"><Search size={17} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder={`Tìm trong ${sectionConfig.title.toLocaleLowerCase('vi')}…`} /><kbd>⌕</kbd></label>
              {loading ? <div className="admin-loading">Đang tải dữ liệu…</div> : visibleRecords.length ? (
                <div className="admin-table-wrap"><table className="admin-table"><thead><tr>{sectionConfig.columns.map((column) => <th key={column.key}>{column.label}</th>)}<th>Thao tác</th></tr></thead><tbody>{visibleRecords.map((record) => {
                  const recordId = record[sectionConfig.idField]
                  return <tr key={recordId}>{sectionConfig.columns.map((column) => <td key={column.key}>{column.key === 'image_url' && record[column.key] ? <img className="admin-image-preview" src={record[column.key]} alt="" /> : <span className="admin-cell-text" title={String(record[column.key] ?? '')}>{record[column.key] || '—'}</span>}</td>)}<td><div className="admin-row-actions"><button type="button" className="admin-icon-action" aria-label={`Sửa ${record.name ?? recordId}`} onClick={() => startEdit(record)}><Pencil size={15} /></button><button type="button" className="admin-icon-action admin-icon-action--delete" aria-label={`Xóa ${record.name ?? recordId}`} onClick={() => removeRecord(record)}><Trash2 size={15} /></button></div></td></tr>
                })}</tbody></table></div>
              ) : <div className="admin-empty"><span><Shapes size={22} /></span><strong>Chưa có dữ liệu</strong><p>Thêm mục đầu tiên để bắt đầu quản lý.</p></div>}
              <p className="admin-table-footnote">Hiển thị {visibleRecords.length} mục{query ? ' khớp tìm kiếm' : ''}. Tệp hình ảnh có thể quản lý bằng URL trong biểu mẫu địa điểm.</p>
            </section>
          )}
        </div>
      </section>

      {editor && sectionConfig && (
        <div className="admin-modal-backdrop" onMouseDown={(event) => event.target === event.currentTarget && !saving && !uploadingImage && setEditor(null)}>
          <section className="admin-editor-modal" role="dialog" aria-modal="true" aria-labelledby="admin-editor-title">
            <header className="admin-editor-header"><div><span className="admin-eyebrow">{editor.editing ? 'CẬP NHẬT HỆ THỐNG' : 'THÊM NỘI DUNG'}</span><h2 id="admin-editor-title">{editor.editing ? 'Sửa' : 'Thêm'} {sectionConfig.title.toLocaleLowerCase('vi')}</h2></div><button type="button" className="admin-close-button" onClick={() => setEditor(null)} disabled={saving || uploadingImage} aria-label="Đóng"><X size={19} /></button></header>
            <form onSubmit={submitEditor}>
              <div className="admin-form-grid">{sectionConfig.fields.filter((field) => section !== 'places' || field.key !== 'image_url').map((field) => renderField(field))}</div>
              {section === 'places' && (
                <div className="admin-image-manager">
                  <div className="admin-image-manager-heading"><span><ImageIcon size={16} /> Ảnh đại diện địa điểm</span><small>PNG, JPG hoặc WebP · ảnh lớn sẽ tự giảm dung lượng</small></div>
                  <label className="admin-field admin-image-url-field" htmlFor="admin-place-image-url">
                    <span className="admin-field-label">Dán link ảnh trực tiếp</span>
                    <input
                      id="admin-place-image-url"
                      type="text"
                      inputMode="url"
                      autoComplete="url"
                      maxLength={500}
                      value={editor.values.image_url ?? ''}
                      placeholder="https://example.com/anh-dia-diem.jpg"
                      disabled={saving || uploadingImage}
                      onChange={(event) => setEditor((current) => ({
                        ...current,
                        values: { ...current.values, image_url: event.target.value },
                      }))}
                    />
                    <small className="admin-image-url-hint">Dùng đường dẫn trực tiếp tới ảnh; xem trước bên dưới rồi lưu địa điểm.</small>
                  </label>
                  <label className="admin-upload-button">
                    <input type="file" accept="image/png,image/jpeg,image/webp" onChange={handleImageUpload} disabled={uploadingImage || saving} />
                    <span><Upload size={15} /> {uploadingImage ? 'Đang tải ảnh lên…' : 'Chọn ảnh để tải lên'}</span>
                  </label>
                  {editor.values.image_url && <div className="admin-image-field-preview"><img src={editor.values.image_url} alt="Xem trước ảnh đại diện" onError={(event) => { event.currentTarget.hidden = true }} onLoad={(event) => { event.currentTarget.hidden = false }} /><button type="button" className="admin-clear-image" onClick={() => setEditor((current) => ({ ...current, values: { ...current.values, image_url: '' } }))}>Bỏ ảnh</button></div>}
                </div>
              )}
              {error && <p className="admin-form-error" role="alert">{error}</p>}
              <footer className="admin-editor-footer"><button type="button" className="admin-button admin-button--light" onClick={() => setEditor(null)} disabled={saving || uploadingImage}>Hủy</button><button type="submit" className="admin-button admin-button--primary" disabled={saving || uploadingImage}>{uploadingImage ? 'Đang tải ảnh…' : saving ? 'Đang lưu…' : <><Check size={16} /> Lưu thay đổi</>}</button></footer>
            </form>
          </section>
        </div>
      )}
    </main>
  )
}

export { AdminAccessDenied }
export default AdminPage
