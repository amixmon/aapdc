from __future__ import annotations

import os
import warnings
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from uuid import UUID, uuid4

from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.exceptions import AppError

ALLOWED_LOGO_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_SOURCE_PIXELS = 25_000_000


@dataclass(frozen=True, slots=True)
class StoredBankLogo:
    relative_path: str
    width: int
    height: int
    size_bytes: int


class BankLogoStorage:
    def __init__(
        self,
        root: Path,
        *,
        max_upload_bytes: int,
        max_dimension: int,
        webp_quality: int,
    ) -> None:
        self.root = root
        self.max_upload_bytes = max_upload_bytes
        self.max_dimension = max_dimension
        self.webp_quality = webp_quality

    def store(self, bank_id: UUID, content: bytes, content_type: str | None) -> StoredBankLogo:
        if content_type not in ALLOWED_LOGO_CONTENT_TYPES:
            raise AppError(
                code="UNSUPPORTED_BANK_LOGO_TYPE",
                message="Bank logos must be PNG, JPEG, or WebP images",
            )
        if not content:
            raise AppError(code="EMPTY_BANK_LOGO", message="The uploaded logo is empty")
        if len(content) > self.max_upload_bytes:
            raise AppError(
                code="BANK_LOGO_TOO_LARGE",
                message=(
                    f"Bank logos must be no larger than {self.max_upload_bytes // 1_048_576} MB"
                ),
            )

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(BytesIO(content)) as source:
                    if source.width * source.height > MAX_SOURCE_PIXELS:
                        raise AppError(
                            code="BANK_LOGO_PIXEL_LIMIT_EXCEEDED",
                            message="The uploaded logo has unsafe image dimensions",
                        )
                    if getattr(source, "n_frames", 1) != 1:
                        raise AppError(
                            code="ANIMATED_BANK_LOGO_NOT_ALLOWED",
                            message="Animated bank logos are not supported",
                        )
                    source.load()
                    image = ImageOps.exif_transpose(source)
                    has_transparency = image.mode in {"RGBA", "LA"} or "transparency" in image.info
                    image = image.convert("RGBA" if has_transparency else "RGB")
        except AppError:
            raise
        except (Image.DecompressionBombError, Image.DecompressionBombWarning):
            raise AppError(
                code="BANK_LOGO_PIXEL_LIMIT_EXCEEDED",
                message="The uploaded logo has unsafe image dimensions",
            ) from None
        except (UnidentifiedImageError, OSError, ValueError):
            raise AppError(
                code="INVALID_BANK_LOGO",
                message="The uploaded file is not a valid supported image",
            ) from None

        image.thumbnail((self.max_dimension, self.max_dimension), Image.Resampling.LANCZOS)
        destination_dir = self.root / "bank-logos"
        destination_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{bank_id}-{uuid4().hex}.webp"
        destination = destination_dir / filename
        temporary = destination_dir / f".{filename}.tmp"
        try:
            image.save(
                temporary,
                format="WEBP",
                quality=self.webp_quality,
                method=6,
                exact=has_transparency,
            )
            os.replace(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)

        return StoredBankLogo(
            relative_path=f"bank-logos/{filename}",
            width=image.width,
            height=image.height,
            size_bytes=destination.stat().st_size,
        )

    def delete(self, relative_path: str | None) -> None:
        if not relative_path:
            return
        candidate = (self.root / relative_path).resolve()
        root = self.root.resolve()
        if candidate.is_relative_to(root):
            candidate.unlink(missing_ok=True)
