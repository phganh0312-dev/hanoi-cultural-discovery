from io import BytesIO
import os
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4

from PIL import Image, UnidentifiedImageError

try:
    # Decode HEIC/HEIF files selected from mobile photo libraries.
    from pillow_heif import register_heif_opener

    register_heif_opener()
except ImportError:
    register_heif_opener = None

DEFAULT_MEDIA_DIRECTORY = Path(__file__).resolve().parents[1] / "uploads"
configured_media_directory = os.getenv("MEDIA_ROOT", "").strip()
if configured_media_directory:
    MEDIA_DIRECTORY = Path(configured_media_directory).expanduser()
    if not MEDIA_DIRECTORY.is_absolute():
        MEDIA_DIRECTORY = Path(__file__).resolve().parents[2] / MEDIA_DIRECTORY
    MEDIA_DIRECTORY = MEDIA_DIRECTORY.resolve()
else:
    MEDIA_DIRECTORY = DEFAULT_MEDIA_DIRECTORY
MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_IMAGE_PIXELS = 24_000_000
IMAGE_FORMATS = {"PNG": ".png", "JPEG": ".jpg", "WEBP": ".webp", "HEIF": ".jpg", "HEIC": ".jpg"}
IMAGE_FOLDERS = {"places", "avatars", "memories"}
PRIVATE_MEMORY_DIRECTORY = MEDIA_DIRECTORY.parent / "private-memory-images"


class ImageUploadError(ValueError):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def store_image(content: bytes, folder: str) -> tuple[str, str, int]:
    if folder not in IMAGE_FOLDERS:
        raise ValueError("Unsupported image folder")
    if not content:
        raise ImageUploadError(400, "Ảnh tải lên đang trống.")
    if len(content) > MAX_IMAGE_BYTES:
        raise ImageUploadError(413, "Ảnh quá lớn. Vui lòng chọn ảnh nhỏ hơn 8 MB.")

    try:
        with Image.open(BytesIO(content)) as image:
            image_format = image.format
            width, height = image.size
            if image_format not in IMAGE_FORMATS:
                raise ImageUploadError(415, "Chỉ hỗ trợ ảnh PNG, JPG, WebP hoặc HEIC.")
            if width < 1 or height < 1 or width * height > MAX_IMAGE_PIXELS:
                raise ImageUploadError(413, "Kích thước ảnh vượt quá giới hạn cho phép.")
            if getattr(image, "n_frames", 1) > 1:
                raise ImageUploadError(415, "Vui lòng chọn ảnh tĩnh, không dùng ảnh động.")
            image.verify()
        with Image.open(BytesIO(content)) as image:
            image.load()
            output_format = "JPEG" if image_format in {"HEIF", "HEIC"} else image_format
            mode = "RGBA" if "A" in image.getbands() and output_format != "JPEG" else "RGB"
            clean_image = image.convert(mode)
            clean_image.info.clear()
            clean_buffer = BytesIO()
            if output_format == "JPEG":
                save_options = {"quality": 88, "optimize": True, "exif": b""}
            elif output_format == "WEBP":
                save_options = {"quality": 88, "method": 4, "exif": b""}
            else:
                save_options = {"optimize": True, "exif": b""}
            clean_image.save(clean_buffer, format=output_format, **save_options)
            clean_content = clean_buffer.getvalue()
    except ImageUploadError:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ImageUploadError(415, "Tệp tải lên không phải ảnh hợp lệ.") from exc

    if len(clean_content) > MAX_IMAGE_BYTES:
        raise ImageUploadError(413, "Ảnh đã xử lý vượt quá giới hạn 8 MB.")

    output_format = "JPEG" if image_format in {"HEIF", "HEIC"} else image_format
    filename = f"{uuid4().hex}{IMAGE_FORMATS[output_format]}"
    directory = PRIVATE_MEMORY_DIRECTORY if folder == "memories" else MEDIA_DIRECTORY / folder
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / filename
    target.write_bytes(clean_content)
    url_path = (
        f"/auth/memories/photos/{filename}"
        if folder == "memories"
        else f"/media/{folder}/{filename}"
    )
    return url_path, str(target), len(clean_content)


def delete_uploaded_image(image_url: str | None, folder: str) -> None:
    if not image_url or folder not in IMAGE_FOLDERS:
        return
    url_path = urlparse(image_url).path
    prefix = "/auth/memories/photos/" if folder == "memories" else f"/media/{folder}/"
    if not url_path.startswith(prefix):
        return
    filename = url_path.removeprefix(prefix)
    if not filename or Path(filename).name != filename:
        return
    directory = (
        PRIVATE_MEMORY_DIRECTORY if folder == "memories" else MEDIA_DIRECTORY / folder
    ).resolve()
    target = (directory / filename).resolve()
    if target.parent != directory:
        return
    try:
        target.unlink(missing_ok=True)
    except OSError:
        pass
