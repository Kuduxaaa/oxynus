from sqlalchemy import Column, JSON, String

from app.models.base import BaseModel


class AppSetting(BaseModel):
    """
    A persisted workstation setting.

    Settings changed from the UI (for example the proxy listener address)
    are stored here as JSON values under a dotted key such as
    'proxy.listen', and take precedence over environment defaults.
    """

    __tablename__ = 'app_settings'

    key = Column(String(128), unique=True, index=True, nullable=False)
    value = Column(JSON, nullable=False)

    def __repr__(self) -> str:
        """
        Text representation of a setting.
        """

        return f'<AppSetting {self.key}>'
