const MAX_UPLOAD_BYTES = 8 * 1024 * 1024;
const MAX_UPLOAD_PIXELS = 16_000_000;
const MAX_IMAGE_EDGE = 4096;
const SUPPORTED_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);
const HEIF_TYPES = new Set(["image/heic", "image/heif"]);
const HEIF_EXTENSIONS = /\.(?:heic|heif)$/i;
const SUPPORTED_EXTENSIONS = /\.(?:jpe?g|png|webp)$/i;

function loadImage(url) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = () => reject(new Error("Tệp này không đọc được như một ảnh hợp lệ."));
    image.src = url;
  });
}

function canvasToBlob(canvas, type, quality) {
  return new Promise((resolve) => canvas.toBlob(resolve, type, quality));
}

async function encodeImage(canvas, context, image) {
  for (const quality of [0.86, 0.78, 0.68, 0.58]) {
    const blob = await canvasToBlob(canvas, "image/webp", quality);
    if (blob?.type === "image/webp" && blob.size <= MAX_UPLOAD_BYTES) return blob;
  }

  context.fillStyle = "#ffffff";
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.drawImage(image, 0, 0, canvas.width, canvas.height);
  for (const quality of [0.82, 0.72, 0.62, 0.52]) {
    const blob = await canvasToBlob(canvas, "image/jpeg", quality);
    if (blob?.type === "image/jpeg" && blob.size <= MAX_UPLOAD_BYTES) return blob;
  }

  throw new Error("Ảnh vẫn quá lớn sau khi giảm dung lượng. Hãy chọn ảnh nhỏ hơn 8 MB.");
}

export async function prepareImageUpload(file) {
  if (!file || file.size === 0) throw new Error("Tệp ảnh đang trống.");

  const mimeType = String(file.type || "").toLowerCase();
  const isHeif = HEIF_TYPES.has(mimeType) || HEIF_EXTENSIONS.test(file.name || "");
  const isImageFile = mimeType.startsWith("image/") || SUPPORTED_EXTENSIONS.test(file.name || "") || isHeif;
  if (!isImageFile) {
    throw new Error("Hãy chọn một tệp ảnh hợp lệ.");
  }

  // Some mobile browsers cannot decode HEIC/HEIF in canvas. Keep those files
  // intact so the backend can convert them through pillow-heif.
  if (isHeif) {
    if (file.size > MAX_UPLOAD_BYTES) {
      throw new Error("Ảnh quá lớn. Hãy chọn ảnh nhỏ hơn 8 MB.");
    }
    return file;
  }

  const objectUrl = URL.createObjectURL(file);
  try {
    const image = await loadImage(objectUrl);
    const pixels = image.naturalWidth * image.naturalHeight;
    if (!image.naturalWidth || !image.naturalHeight) {
      throw new Error("Không đọc được kích thước ảnh này.");
    }

    if (SUPPORTED_TYPES.has(mimeType) && file.size <= MAX_UPLOAD_BYTES && pixels <= MAX_UPLOAD_PIXELS) return file;

    const scale = Math.min(
      1,
      Math.sqrt(MAX_UPLOAD_PIXELS / pixels),
      MAX_IMAGE_EDGE / Math.max(image.naturalWidth, image.naturalHeight),
    );
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(image.naturalWidth * scale));
    canvas.height = Math.max(1, Math.round(image.naturalHeight * scale));
    const context = canvas.getContext("2d");
    if (!context) throw new Error("Trình duyệt không thể xử lý ảnh này.");
    context.drawImage(image, 0, 0, canvas.width, canvas.height);

    const blob = await encodeImage(canvas, context, image);
    const baseName = (file.name || "anh-dia-diem").replace(/\.[^.]+$/, "") || "anh-dia-diem";
    const extension = blob.type === "image/webp" ? "webp" : "jpg";
    return new File([blob], `${baseName}.${extension}`, {
      type: blob.type,
      lastModified: Date.now(),
    });
  } finally {
    URL.revokeObjectURL(objectUrl);
  }
}
