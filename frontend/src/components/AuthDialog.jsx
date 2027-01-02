import { useEffect, useState } from "react";
import { Eye, EyeOff, LockKeyhole, MapPin, UserRound, X } from "lucide-react";
import MintBlob from "./MintBlob.jsx";
import { getCurrentUser, IS_STATIC_DEMO_MODE } from "../services/api.js";
import "./AuthDialog.css";

const viteEnvironment = import.meta.env ?? {};
const API_URL = (viteEnvironment.VITE_API_BASE_URL ?? "/api").replace(/\/$/, "");

function getResponseMessage(data) {
  if (typeof data?.detail === "string") return data.detail;
  if (Array.isArray(data?.detail)) return data.detail[0]?.msg ?? "Thông tin chưa hợp lệ.";
  return data?.message ?? "Yêu cầu chưa thể hoàn tất. Vui lòng thử lại.";
}

function AuthIllustration() {
  return (
    <aside className="auth-illustration-panel" aria-label="Hanoi Cultural Discovery illustration">
      <div className="auth-sunburst auth-sunburst--one" />
      <div className="auth-sunburst auth-sunburst--two" />
      <div className="auth-illustration-copy">
        <span className="auth-illustration-kicker">Mỗi góc phố, một câu chuyện</span>
        <h2>Cùng bạn khám phá những góc phố Hà Nội nhé!</h2>
      </div>
      <MintBlob className="auth-dino" label="Cục bông xanh mint đồng hành khám phá Hà Nội" />
      <div className="auth-illustration-caption">
        <MapPin size={15} aria-hidden="true" />
        <span>Hanoi Cultural Discovery</span>
      </div>
    </aside>
  );
}

function AuthDialog({ mode, onClose, onModeChange, onAuthenticated }) {
  const [form, setForm] = useState({ username: "", displayName: "", password: "", confirmPassword: "", remember: true });
  const [errors, setErrors] = useState({});
  const [notice, setNotice] = useState(null);
  const [loading, setLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const isRegister = mode === "register";

  useEffect(() => {
    function closeOnEscape(event) {
      if (event.key === "Escape" && !loading) onClose();
    }
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [loading, onClose]);

  function changeMode(nextMode) {
    setErrors({});
    setNotice(null);
    setForm((current) => ({ ...current, password: "", confirmPassword: "" }));
    setShowPassword(false);
    setShowConfirmPassword(false);
    onModeChange(nextMode);
  }

  function updateField(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
    setErrors((current) => ({ ...current, [field]: "", form: "" }));
    setNotice(null);
  }

  function validate() {
    const nextErrors = {};
    const username = form.username.trim();

    if (!username) nextErrors.username = "Vui lòng nhập Username.";
    else if (username.length < 3) nextErrors.username = "Username cần có ít nhất 3 ký tự.";
    else if (username.length > 32) nextErrors.username = "Username không được dài quá 32 ký tự.";

    if (!form.password) nextErrors.password = "Vui lòng nhập mật khẩu.";
    else if (isRegister && form.password.length < 8) nextErrors.password = "Mật khẩu cần có ít nhất 8 ký tự.";

    if (isRegister && form.password !== form.confirmPassword) {
      nextErrors.confirmPassword = "Mật khẩu nhập lại chưa khớp.";
    }

    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setNotice(null);
    if (IS_STATIC_DEMO_MODE) {
      setErrors({ form: "Đăng nhập và đăng ký cần backend; bản demo tĩnh không tạo tài khoản giả." });
      return;
    }
    if (!validate()) return;

    setLoading(true);
    setErrors({});
    const username = form.username.trim();
    const payload = isRegister
      ? {
          username,
          display_name: form.displayName.trim() || username,
          password: form.password,
          confirm_password: form.confirmPassword,
        }
      : { username, password: form.password, remember_me: form.remember };

    try {
      const response = await fetch(`${API_URL}/auth/${isRegister ? "register" : "login"}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify(payload),
      });
      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        const detail = getResponseMessage(data);
        if (isRegister && (response.status === 409 || /username|tên đăng nhập|đã tồn tại|already exists/i.test(detail))) {
          setErrors({ username: "Username này đã được sử dụng. Hãy chọn tên khác." });
        } else if (!isRegister && response.status === 401) {
          setErrors({ password: "Username hoặc mật khẩu chưa chính xác." });
        } else if (response.status === 404) {
          setErrors({ form: "Máy chủ chưa bật API đăng nhập/đăng ký." });
        } else {
          setErrors({ form: detail });
        }
        return;
      }

      if (isRegister) {
        setNotice({ type: "success", text: "Tạo tài khoản thành công! Bạn có thể đăng nhập ngay." });
        setForm((current) => ({ ...current, displayName: "", password: "", confirmPassword: "" }));
      } else {
        let authenticatedUser;
        try {
          authenticatedUser = await getCurrentUser();
          if (
            data.user?.user_id != null &&
            authenticatedUser?.user_id != null &&
            String(data.user.user_id) !== String(authenticatedUser.user_id)
          ) {
            throw new Error("Phiên đăng nhập không khớp tài khoản.");
          }
        } catch {
          setErrors({ form: "Đăng nhập đã nhận phản hồi nhưng phiên chưa hoạt động. Hãy kiểm tra kết nối rồi thử lại." });
          return;
        }
        setNotice({ type: "success", text: "Đăng nhập thành công. Chào mừng bạn quay lại!" });
        onAuthenticated?.(authenticatedUser);
      }
    } catch {
      setErrors({ form: "Chưa thể kết nối máy chủ. Vui lòng thử lại sau." });
    } finally {
      setLoading(false);
    }
  }

  function fieldError(name) {
    return errors[name] ? <small className="auth-field-error" id={`auth-${name}-error`}>{errors[name]}</small> : null;
  }

  return (
    <div className="auth-overlay" onMouseDown={(event) => event.target === event.currentTarget && !loading && onClose()}>
      <section className="auth-card" role="dialog" aria-modal="true" aria-labelledby="auth-title">
        <AuthIllustration />
        <div className="auth-form-panel">
          <button type="button" className="auth-close" onClick={onClose} aria-label="Đóng" disabled={loading}>
            <X size={19} />
          </button>
          <div className="auth-brand">
            <span className="auth-brand-mark"><MapPin size={18} aria-hidden="true" /></span>
            <span><strong>HÀ NỘI</strong><small>CULTURAL DISCOVERY</small></span>
          </div>
          <p className="auth-eyebrow">{isRegister ? "BẮT ĐẦU HÀNH TRÌNH" : "RẤT VUI ĐƯỢC GẶP LẠI"}</p>
          <h1 id="auth-title">{isRegister ? "Tạo tài khoản mới" : "Chào mừng bạn trở lại!"}</h1>
          <p className="auth-intro">
            {isRegister ? "Lưu lại những góc Hà Nội bạn yêu thích." : "Đăng nhập để tiếp tục khám phá Hà Nội nhé."}
          </p>

          <form className="auth-form" onSubmit={handleSubmit} noValidate>
            <div className="auth-field">
              <label htmlFor="auth-username">Username</label>
              <span className={`auth-input-wrap ${errors.username ? "has-error" : ""}`}>
                <UserRound size={17} aria-hidden="true" />
                <input
                  type="text"
                  id="auth-username"
                  name="username"
                  autoComplete="username"
                  value={form.username}
                  onChange={(event) => updateField("username", event.target.value)}
                  placeholder="Tên đăng nhập của bạn"
                  aria-invalid={Boolean(errors.username)}
                  aria-describedby={errors.username ? "auth-username-error" : undefined}
                  disabled={loading}
                />
              </span>
              {fieldError("username")}
            </div>

            {isRegister && (
              <div className="auth-field">
                <label htmlFor="auth-display-name">Display Name <small>(không bắt buộc)</small></label>
                <span className="auth-input-wrap">
                  <UserRound size={17} aria-hidden="true" />
                  <input
                    type="text"
                    id="auth-display-name"
                    name="displayName"
                    autoComplete="nickname"
                    value={form.displayName}
                    onChange={(event) => updateField("displayName", event.target.value)}
                    placeholder="Tên hiển thị, mặc định là Username"
                    disabled={loading}
                  />
                </span>
              </div>
            )}

            <div className="auth-field">
              <label htmlFor="auth-password">Password</label>
              <span className={`auth-input-wrap ${errors.password ? "has-error" : ""}`}>
                <LockKeyhole size={17} aria-hidden="true" />
                <input
                  type={showPassword ? "text" : "password"}
                  id="auth-password"
                  name="password"
                  autoComplete={isRegister ? "new-password" : "current-password"}
                  value={form.password}
                  onChange={(event) => updateField("password", event.target.value)}
                  placeholder={isRegister ? "Tối thiểu 8 ký tự" : "Nhập mật khẩu"}
                  aria-invalid={Boolean(errors.password)}
                  aria-describedby={errors.password ? "auth-password-error" : undefined}
                  disabled={loading}
                />
                <button type="button" className="auth-password-toggle" onClick={() => setShowPassword((visible) => !visible)} aria-label={showPassword ? "Ẩn mật khẩu" : "Hiện mật khẩu"}>
                  {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                </button>
              </span>
              {fieldError("password")}
            </div>

            {isRegister && (
              <div className="auth-field">
                <label htmlFor="auth-confirm-password">Confirm Password</label>
                <span className={`auth-input-wrap ${errors.confirmPassword ? "has-error" : ""}`}>
                  <LockKeyhole size={17} aria-hidden="true" />
                  <input
                    type={showConfirmPassword ? "text" : "password"}
                    id="auth-confirm-password"
                    name="confirmPassword"
                    autoComplete="new-password"
                    value={form.confirmPassword}
                    onChange={(event) => updateField("confirmPassword", event.target.value)}
                    placeholder="Nhập lại mật khẩu"
                    aria-invalid={Boolean(errors.confirmPassword)}
                    aria-describedby={errors.confirmPassword ? "auth-confirmPassword-error" : undefined}
                    disabled={loading}
                  />
                  <button type="button" className="auth-password-toggle" onClick={() => setShowConfirmPassword((visible) => !visible)} aria-label={showConfirmPassword ? "Ẩn mật khẩu" : "Hiện mật khẩu"}>
                    {showConfirmPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                  </button>
                </span>
                {fieldError("confirmPassword")}
              </div>
            )}

            {!isRegister && (
              <label className="auth-remember">
                <input type="checkbox" checked={form.remember} onChange={(event) => updateField("remember", event.target.checked)} disabled={loading} />
                <span>Ghi nhớ đăng nhập trên thiết bị này</span>
              </label>
            )}

            {errors.form && <p className="auth-form-error" role="alert">{errors.form}</p>}
            {notice && <p className={`auth-form-notice auth-form-notice--${notice.type}`} role="status">{notice.text}</p>}

            <button className="auth-submit" type="submit" disabled={loading}>
              {loading ? <><span className="auth-spinner" /> Đang gửi...</> : isRegister ? "Đăng ký" : "Đăng nhập"}
            </button>
          </form>

          <p className="auth-switch">
            {isRegister ? "Đã có tài khoản?" : "Bạn chưa có tài khoản?"}{" "}
            <button type="button" onClick={() => changeMode(isRegister ? "login" : "register")} disabled={loading}>
              {isRegister ? "Đăng nhập" : "Đăng ký ngay"}
            </button>
          </p>
        </div>
      </section>
    </div>
  );
}

export default AuthDialog;
