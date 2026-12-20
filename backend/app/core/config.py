from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]
DEFAULT_FRONTEND_ORIGINS = [
    "http://localhost:4200",
    "http://127.0.0.1:4200",
    "https://sahidul2866.github.io",
]
DEFAULT_FRONTEND_ORIGIN_REGEX = r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"
# The Windows dev server can be opened through the host's LAN address (for
# example, 172.17.224.1) instead of localhost. Keep this restricted to private
# network ranges; production still relies on the explicit origin allowlist.
DEFAULT_DEVELOPMENT_FRONTEND_ORIGIN_REGEX = (
    r"^https?://(?:localhost|127\.0\.0\.1|\[::1\]|"
    r"10(?:\.\d{1,3}){3}|"
    r"192\.168(?:\.\d{1,3}){2}|"
    r"172\.(?:1[6-9]|2\d|3[0-1])(?:\.\d{1,3}){2})"
    r"(?::\d+)?$"
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = Field(default="MediProfit API", alias="APP_NAME")
    app_env: Literal["development", "staging", "production"] = Field(default="development", alias="APP_ENV")
    hospital_id: str | None = Field(default=None, alias="HOSPITAL_ID")
    hospital_name: str = Field(default="Hospital", alias="HOSPITAL_NAME")
    license_public_key: str | None = Field(default=None, alias="LICENSE_PUBLIC_KEY")
    license_enforcement: bool = Field(default=False, alias="LICENSE_ENFORCEMENT")
    debug: bool | str = Field(default=True, alias="DEBUG")
    # "Today" on operational dashboards follows the hospital's clock, not UTC (Dhaka is UTC+6, so UTC "today" lags until 06:00).
    hospital_timezone: str = Field(default="Asia/Dhaka", alias="HOSPITAL_TIMEZONE")
    api_v1_prefix: str = Field(default="/api/v1", alias="API_V1_PREFIX")
    secret_key: str = Field(alias="SECRET_KEY")
    access_token_expire_minutes: int = Field(default=15, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    refresh_token_expire_days: int = Field(default=7, alias="REFRESH_TOKEN_EXPIRE_DAYS")
    database_url: str = Field(alias="DATABASE_URL")
    frontend_origins: str | list[str] = Field(default_factory=lambda: DEFAULT_FRONTEND_ORIGINS.copy(), alias="FRONTEND_ORIGINS")
    frontend_origin_regex: str = Field(default=DEFAULT_DEVELOPMENT_FRONTEND_ORIGIN_REGEX, alias="FRONTEND_ORIGIN_REGEX")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    auto_db_bootstrap: bool | str = Field(default=True, alias="AUTO_DB_BOOTSTRAP")
    auto_seed_sample_data: bool | str = Field(default=False, alias="AUTO_SEED_SAMPLE_DATA")
    max_patients_per_mobile: int = Field(default=5, alias="MAX_PATIENTS_PER_MOBILE")
    azure_speech_key: str | None = Field(default=None, alias="AZURE_SPEECH_KEY")
    azure_speech_region: str | None = Field(default=None, alias="AZURE_SPEECH_REGION")
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")
    patient_bot_max_gemini_calls_per_day: int = Field(default=5, alias="PATIENT_BOT_MAX_GEMINI_CALLS_PER_DAY")
    pacs_enabled: bool = Field(default=True, alias="PACS_ENABLED")
    lis_integration_enabled: bool = Field(default=True, alias="LIS_INTEGRATION_ENABLED")
    orthanc_base_url: str = Field(default="http://localhost:8042", alias="ORTHANC_BASE_URL")
    orthanc_username: str = Field(default="orthanc", alias="ORTHANC_USERNAME")
    orthanc_password: str = Field(default="orthanc", alias="ORTHANC_PASSWORD")
    orthanc_dicomweb_root: str = Field(default="/dicom-web", alias="ORTHANC_DICOMWEB_ROOT")
    dicom_viewer_base_url: str = Field(default="http://localhost:8080", alias="DICOM_VIEWER_BASE_URL")
    dicom_viewer_url_template: str | None = Field(default=None, alias="DICOM_VIEWER_URL_TEMPLATE")
    machine_integration_key: str = Field(default="hms-machine-key", alias="MACHINE_INTEGRATION_KEY")
    telemedicine_video_provider: str = Field(default="jitsi", alias="TELEMEDICINE_VIDEO_PROVIDER")
    telemedicine_video_base_url: str = Field(default="https://meet.jit.si", alias="TELEMEDICINE_VIDEO_BASE_URL")

    def model_post_init(self, __context: object) -> None:
        self.debug = self._normalize_bool(self.debug, default=False)
        self.auto_db_bootstrap = self._normalize_bool(self.auto_db_bootstrap, default=True)
        self.auto_seed_sample_data = self._normalize_bool(self.auto_seed_sample_data, default=False)
        self.database_url = self._normalize_database_url(self.database_url)
        self.secret_key = self.secret_key.strip().strip("\"'")
        self.log_level = self.log_level.strip().strip("\"'")
        self.gemini_model = self.gemini_model.strip().strip("\"'")
        if self.gemini_api_key:
            self.gemini_api_key = self.gemini_api_key.strip().strip("\"'")
        self.orthanc_base_url = self.orthanc_base_url.strip().strip("\"'").rstrip("/")
        self.orthanc_username = self.orthanc_username.strip().strip("\"'")
        self.orthanc_password = self.orthanc_password.strip().strip("\"'")
        self.orthanc_dicomweb_root = "/" + self.orthanc_dicomweb_root.strip().strip("\"'").strip("/")
        self.dicom_viewer_base_url = self.dicom_viewer_base_url.strip().strip("\"'").rstrip("/")
        if self.dicom_viewer_url_template:
            self.dicom_viewer_url_template = self.dicom_viewer_url_template.strip().strip("\"'")
        self.machine_integration_key = self.machine_integration_key.strip().strip("\"'")
        self.telemedicine_video_provider = self.telemedicine_video_provider.strip().strip("\"'").lower()
        self.telemedicine_video_base_url = self.telemedicine_video_base_url.strip().strip("\"'").rstrip("/")
        if isinstance(self.frontend_origins, str):
            normalized = self.frontend_origins.strip().strip("\"'")
            self.frontend_origins = [item.strip().strip("\"'") for item in normalized.split(",") if item.strip()]
        self.frontend_origin_regex = self.frontend_origin_regex.strip().strip("\"'")

    @staticmethod
    def _normalize_bool(value: bool | str, *, default: bool) -> bool:
        if isinstance(value, bool):
            return value
        normalized = value.strip().strip("\"'").lower()
        if normalized in {"1", "true", "yes", "y", "on", "debug", "development"}:
            return True
        if normalized in {"0", "false", "no", "n", "off", "release", "prod", "production"}:
            return False
        return default

    @staticmethod
    def _normalize_database_url(value: str) -> str:
        normalized = value.strip().strip("\"'")
        if normalized.startswith("DATABASE_URL="):
            normalized = normalized.split("=", 1)[1].strip().strip("\"'")
        if normalized.startswith("postgresql://"):
            normalized = normalized.replace("postgresql://", "postgresql+psycopg://", 1)
        return normalized


@lru_cache
def get_settings() -> Settings:
    return Settings()
