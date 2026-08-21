import io
from datetime import timedelta

from minio import Minio
from minio.error import S3Error

from app.config import settings

_client = Minio(
    settings.minio_endpoint,
    access_key=settings.minio_access_key,
    secret_key=settings.minio_secret_key,
    secure=settings.minio_secure,
)


def init_bucket() -> None:
    if not _client.bucket_exists(settings.minio_bucket):
        _client.make_bucket(settings.minio_bucket)


def put_file(object_key: str, data: bytes, content_type: str = "application/octet-stream") -> None:
    _client.put_object(
        settings.minio_bucket,
        object_key,
        io.BytesIO(data),
        length=len(data),
        content_type=content_type,
    )


def get_file(object_key: str) -> bytes:
    response = _client.get_object(settings.minio_bucket, object_key)
    try:
        return response.read()
    finally:
        response.close()
        response.release_conn()


def presigned_url(object_key: str, expires_minutes: int = 15) -> str | None:
    try:
        return _client.presigned_get_object(
            settings.minio_bucket, object_key, expires=timedelta(minutes=expires_minutes)
        )
    except S3Error:
        return None
