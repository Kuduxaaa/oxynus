"""
Trusted plugin publishers and the signature policy
(`docs/plugins/signing.md`).

The user adds the public keys of publishers they trust; a package whose
signature verifies against one of them is installed as signed by that
publisher. With `require_signed` on, unsigned packages and packages
signed by a key the user does not trust are refused. Either way a
signed plugin's updates must be signed by the same publisher.
"""

from dataclasses import dataclass
from typing import Any, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, InvalidValueError, NotFoundError
from app.core.plugins.signing import SigningError, fingerprint, public_key, verify
from app.models.plugin import PluginPublisher
from app.schemas.plugin import PluginPolicy, PublisherCreate, PublisherRead
from app.services.setting_service import SettingService


POLICY_SETTING = 'plugins.require_signed'


@dataclass(frozen=True)
class Signer:
    """
    The publisher a package's signature verified against.
    """

    name: str
    key:  str


def publisher_read(row: PluginPublisher) -> PublisherRead:
    return PublisherRead(id=row.id, name=row.name, fingerprint=row.fingerprint, public_key=row.public_key, added_at=row.added_at)


class Publishers:
    """
    Trusted keys, the policy, and checking a package's signature.
    """

    def __init__(self, session: AsyncSession, bus: Any = None):
        self.session = session
        self.bus = bus

    async def list(self) -> List[PublisherRead]:
        rows = (await self.session.execute(select(PluginPublisher).order_by(PluginPublisher.name, PluginPublisher.id))).scalars()

        return [publisher_read(row) for row in rows]

    async def add(self, payload: PublisherCreate) -> PublisherRead:
        """
        Trust a publisher's key.

        Raises:
            InvalidValueError: Not an Ed25519 public key.
            ConflictError: The key is trusted already.
        """

        key = payload.public_key.strip()

        try:
            public_key(key)

        except SigningError as error:
            raise InvalidValueError(str(error), details={'field': 'public_key'}) from error

        mark = fingerprint(key)
        existing = (await self.session.execute(select(PluginPublisher).where(PluginPublisher.fingerprint == mark))).scalar_one_or_none()

        if existing is not None:
            raise ConflictError(f'This key is trusted already as {existing.name}', details={'fingerprint': mark})

        row = PluginPublisher(name=payload.name.strip(), public_key=key, fingerprint=mark)

        self.session.add(row)
        await self.session.commit()
        await self.session.refresh(row)

        return publisher_read(row)

    async def remove(self, publisher_id: int) -> None:
        """
        Stop trusting a key. Installed plugins keep running; their next
        update needs a key the user trusts.
        """

        row = await self.session.get(PluginPublisher, publisher_id)

        if row is None:
            raise NotFoundError('Publisher', publisher_id)

        await self.session.delete(row)
        await self.session.commit()

    async def policy(self) -> PluginPolicy:
        return PluginPolicy(require_signed=bool(await SettingService(self.session, None).get(POLICY_SETTING, False)))

    async def set_policy(self, payload: PluginPolicy) -> PluginPolicy:
        await SettingService(self.session, self.bus).set(POLICY_SETTING, payload.require_signed)

        return payload

    async def signer(self, signature: Optional[str], digest: str) -> Optional[Signer]:
        """
        The trusted publisher that signed this archive, or None when the
        package is unsigned.

        Raises:
            InvalidValueError: A signature that no trusted key verifies,
                or an unsigned package while signatures are required.
        """

        if signature is None:
            if (await self.policy()).require_signed:
                raise InvalidValueError('Only signed plugins can be installed; add the package\'s .sig file, or turn off "Require signatures"', details={'field': 'signature'})

            return None

        for row in (await self.session.execute(select(PluginPublisher))).scalars():
            if verify(row.public_key, signature, digest):
                return Signer(row.name, row.fingerprint)

        raise InvalidValueError('The signature does not match this package with any trusted publisher key', details={'field': 'signature'})
