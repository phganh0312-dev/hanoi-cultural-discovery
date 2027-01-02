import { useCallback, useEffect, useState } from 'react'
import { Star, Trash2 } from 'lucide-react'
import {
  createPlaceReview,
  deleteMyPlaceReview,
  getMyPlaceReview,
  getPlaceReviews,
  IS_STATIC_DEMO_MODE,
  updateMyPlaceReview,
} from '../services/api.js'
import './PlaceReviews.css'

function ReviewStars({ rating }) {
  return (
    <span className="review-stars" aria-label={`${rating} trên 5 sao`}>
      {[1, 2, 3, 4, 5].map((value) => (
        <Star
          key={value}
          size={15}
          fill={value <= rating ? 'currentColor' : 'none'}
          aria-hidden="true"
        />
      ))}
    </span>
  )
}

function formatReviewDate(value) {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return new Intl.DateTimeFormat('vi-VN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  }).format(date)
}

function PlaceReviews({ placeId, currentUser, onRequestLogin }) {
  const [publicData, setPublicData] = useState(null)
  const [myReviewData, setMyReviewData] = useState(null)
  const [rating, setRating] = useState(0)
  const [comment, setComment] = useState('')
  const [saving, setSaving] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [publicError, setPublicError] = useState(null)
  const [myReviewError, setMyReviewError] = useState(null)
  const [feedback, setFeedback] = useState({ placeId: null, error: '', notice: '' })

  const currentPublicData = publicData?.placeId === placeId ? publicData : null
  const currentMyReviewData =
    myReviewData?.placeId === placeId &&
    myReviewData?.userId === currentUser?.user_id
      ? myReviewData
      : null
  const myReview = currentMyReviewData?.review ?? null
  const loading = !currentPublicData && publicError?.placeId !== placeId
  const myReviewLoading =
    Boolean(currentUser) &&
    !currentMyReviewData &&
    myReviewError?.placeId !== placeId
  const error =
    (publicError?.placeId === placeId && publicError.message) ||
    (myReviewError?.placeId === placeId && myReviewError.message) ||
    ''
  const formError = feedback.placeId === placeId ? feedback.error : ''
  const notice = feedback.placeId === placeId ? feedback.notice : ''
  const reviews = currentPublicData?.data ?? []
  const averageRating = currentPublicData?.averageRating ?? null
  const totalReviews = currentPublicData?.totalReviews ?? 0

  const refreshPublicReviews = useCallback(async (options = {}) => {
    const result = await getPlaceReviews(placeId, options)
    setPublicData({
      placeId,
      data: result.data ?? [],
      averageRating: result.average_rating,
      totalReviews: result.total_reviews ?? 0,
    })
    setPublicError(null)
  }, [placeId])

  useEffect(() => {
    if (IS_STATIC_DEMO_MODE) return undefined

    setPublicData(null)
    setMyReviewData(null)
    setPublicError(null)
    setMyReviewError(null)
    setRating(0)
    setComment('')
    setFeedback({ placeId: null, error: '', notice: '' })

    const controller = new AbortController()
    getPlaceReviews(placeId, { signal: controller.signal })
      .then((result) => {
        if (controller.signal.aborted) return
        setPublicData({
          placeId,
          data: result.data ?? [],
          averageRating: result.average_rating,
          totalReviews: result.total_reviews ?? 0,
        })
        setPublicError(null)
      })
      .catch((requestError) => {
        if (requestError.name !== 'AbortError') {
          setPublicError({
            placeId,
            message: requestError.message || 'Không thể tải đánh giá.',
          })
        }
      })

    if (currentUser) {
      getMyPlaceReview(placeId, { signal: controller.signal })
        .then(({ review }) => {
          if (controller.signal.aborted) return
          setMyReviewData({
            placeId,
            userId: currentUser.user_id,
            review,
          })
          setMyReviewError(null)
          setRating(review?.rating ?? 0)
          setComment(review?.comment ?? '')
        })
        .catch((requestError) => {
          if (requestError.name !== 'AbortError') {
            setMyReviewError({
              placeId,
              message: requestError.message || 'Không thể tải đánh giá của bạn.',
            })
          }
        })
    }

    return () => controller.abort()
  }, [currentUser, placeId])

  async function handleSubmit(event) {
    event.preventDefault()
    setFeedback({ placeId, error: '', notice: '' })
    if (rating < 1 || rating > 5) {
      setFeedback({ placeId, error: 'Hãy chọn số sao từ 1 đến 5.', notice: '' })
      return
    }
    if (!comment.trim()) {
      setFeedback({ placeId, error: 'Vui lòng nhập nhận xét.', notice: '' })
      return
    }

    setSaving(true)
    try {
      const payload = { rating, comment: comment.trim() }
      const result = myReview
        ? await updateMyPlaceReview(placeId, payload)
        : await createPlaceReview(placeId, payload)
      setMyReviewData({
        placeId,
        userId: currentUser.user_id,
        review: result.review,
      })
      setRating(result.review.rating)
      setComment(result.review.comment)
      setFeedback({ placeId, error: '', notice: result.message })
      try {
        await refreshPublicReviews()
      } catch (requestError) {
        setPublicError({
          placeId,
          message: requestError.message || 'Đánh giá đã lưu nhưng không thể tải lại danh sách.',
        })
      }
    } catch (requestError) {
      setFeedback({
        placeId,
        error: requestError.message || 'Không thể lưu đánh giá.',
        notice: '',
      })
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete() {
    if (!window.confirm('Bạn muốn xóa đánh giá của mình?')) return
    setDeleting(true)
    setFeedback({ placeId, error: '', notice: '' })
    try {
      const result = await deleteMyPlaceReview(placeId)
      setMyReviewData({ placeId, userId: currentUser.user_id, review: null })
      setRating(0)
      setComment('')
      setFeedback({ placeId, error: '', notice: result.message })
      try {
        await refreshPublicReviews()
      } catch (requestError) {
        setPublicError({
          placeId,
          message: requestError.message || 'Đánh giá đã xóa nhưng không thể tải lại danh sách.',
        })
      }
    } catch (requestError) {
      setFeedback({
        placeId,
        error: requestError.message || 'Không thể xóa đánh giá.',
        notice: '',
      })
    } finally {
      setDeleting(false)
    }
  }

  return (
    <section className="place-reviews" aria-labelledby="place-reviews-title">
      <div className="place-reviews-heading">
        <h3 id="place-reviews-title">Đánh giá</h3>
        {totalReviews > 0 ? (
          <div className="place-reviews-summary">
            <strong>{Number(averageRating).toFixed(1)}</strong>
            <ReviewStars rating={Number(averageRating)} />
            <span>{totalReviews} lượt</span>
          </div>
        ) : (
          <span className="place-reviews-empty-summary">Chưa có đánh giá</span>
        )}
      </div>

      {IS_STATIC_DEMO_MODE ? (
        <p className="place-reviews-notice" role="status">
          Đánh giá chưa có trong dữ liệu mẫu. Cần kết nối backend để xem hoặc gửi đánh giá.
        </p>
      ) : <>
      {error && <p className="place-reviews-error" role="alert">{error}</p>}

      {currentUser ? (
        myReviewLoading ? (
          <p className="place-reviews-loading">Đang tải đánh giá của bạn…</p>
        ) : myReviewError?.placeId === placeId && !currentMyReviewData ? null : (
          <form className="place-review-form" onSubmit={handleSubmit}>
            <label className="place-review-label">Chọn số sao</label>
            <div className="place-review-rating" role="radiogroup" aria-label="Đánh giá từ 1 đến 5 sao">
              {[1, 2, 3, 4, 5].map((value) => (
                <button
                  key={value}
                  type="button"
                  role="radio"
                  aria-checked={rating === value}
                  aria-label={`${value} sao`}
                  className={value <= rating ? 'is-selected' : ''}
                  onClick={() => {
                    setRating(value)
                    setFeedback({ placeId, error: '', notice: '' })
                  }}
                  disabled={saving || deleting}
                >
                  <Star size={21} fill={value <= rating ? 'currentColor' : 'none'} />
                </button>
              ))}
            </div>
            <label className="place-review-label" htmlFor={`place-review-comment-${placeId}`}>
              Nhận xét
            </label>
            <textarea
              id={`place-review-comment-${placeId}`}
              value={comment}
              onChange={(event) => {
                setComment(event.target.value)
                setFeedback({ placeId, error: '', notice: '' })
              }}
              maxLength={2000}
              rows={3}
              placeholder="Chia sẻ trải nghiệm của bạn…"
              disabled={saving || deleting}
            />
            <div className="place-review-form-footer">
              <span>{comment.length}/2000</span>
              <div>
                {myReview && (
                  <button
                    className="place-review-delete"
                    type="button"
                    onClick={handleDelete}
                    disabled={saving || deleting}
                  >
                    <Trash2 size={14} /> {deleting ? 'Đang xóa…' : 'Xóa'}
                  </button>
                )}
                <button
                  className="place-review-submit"
                  type="submit"
                  disabled={saving || deleting}
                >
                  {saving ? 'Đang lưu…' : myReview ? 'Cập nhật' : 'Gửi đánh giá'}
                </button>
              </div>
            </div>
            {formError && <p className="place-reviews-error" role="alert">{formError}</p>}
            {notice && <p className="place-reviews-notice" role="status">{notice}</p>}
          </form>
        )
      ) : (
        <button className="place-review-login" type="button" onClick={onRequestLogin}>
          Đăng nhập để viết đánh giá
        </button>
      )}

      <div className="place-review-list" aria-live="polite">
        {loading ? (
          <p className="place-reviews-loading">Đang tải nhận xét…</p>
        ) : reviews.length === 0 ? (
          <p className="place-reviews-no-reviews">Chưa có nhận xét cho địa điểm này.</p>
        ) : (
          reviews.map((review, index) => (
            <article className="place-review-item" key={`${review.display_name}-${review.created_at}-${index}`}>
              <div className="place-review-item-heading">
                <strong>{review.display_name}</strong>
                <ReviewStars rating={review.rating} />
              </div>
              <p>{review.comment}</p>
              <time>{formatReviewDate(review.updated_at || review.created_at)}</time>
            </article>
          ))
        )}
      </div>
      </>}
    </section>
  )
}

export default PlaceReviews
