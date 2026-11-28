"""
Delivery use cases of messages: the recipient acknowledges or fails a
message, the user retries a failed one.
"""

from typing import List, Optional

from app.core.agents.permissions import Action
from app.core.agents.principal import Principal
from app.core.bridge.protocol import Delivery, EventType
from app.core.exceptions import InvalidStateError, NotFoundError
from app.schemas.bridge import MessageRead
from app.services.agents.status import utc_now
from app.services.bridge.access import sender_key
from app.services.bridge.messages import MessageService


class DeliveryService(MessageService):
    """
    Acknowledge, fail and retry messages.
    """

    async def ack(self, principal: Optional[Principal], message_ids: List[int]) -> List[int]:
        """
        Acknowledge messages the calling agent received.

        Returns:
            The ids that moved to delivered.
        """

        self.agent_id_of(principal)

        delivered: List[int] = []

        for message_id in dict.fromkeys(message_ids):
            message = await self.messages.get(message_id)

            if message is None:
                raise NotFoundError('Message', message_id)

            conversation = await self.conversation(principal, message.conversation_id, Action.UPDATE)

            if message.sender_key != sender_key(principal):
                delivered += await self.deliver(conversation, [message])

        return delivered

    async def fail(self, principal: Optional[Principal], message_id: int, reason: str) -> MessageRead:
        """
        The recipient agent could not process a message.

        Raises:
            InvalidStateError: Its own message, or already failed.
        """

        self.agent_id_of(principal)

        message, conversation = await self.own(principal, message_id, Action.UPDATE)

        if message.sender_key == sender_key(principal) or message.delivery == Delivery.FAILED.value:
            raise InvalidStateError('Only a received, unfailed message can be failed', details={'message_id': message_id})

        await self.messages.update(message, {'delivery': Delivery.FAILED.value, 'failed_reason': reason, 'failed_at': utc_now()})
        await self.record(EventType.MESSAGE_FAILED, message, conversation, reason=reason)
        await self.commit_and_publish()

        return await self.read(message)

    async def retry(self, principal: Optional[Principal], message_id: int) -> MessageRead:
        """
        Queue a failed message of the user again (user only).

        Raises:
            InvalidStateError: The message did not fail or is not the user's.
        """

        self.user_only(principal, 'retry a message')

        message, conversation = await self.own(principal, message_id, Action.UPDATE)

        if message.delivery != Delivery.FAILED.value or message.sender_key != 'user':
            raise InvalidStateError('Only a failed message of the user can be retried', details={'message_id': message_id})

        await self.messages.update(message, {
            'delivery':      Delivery.QUEUED.value,
            'failed_reason': None,
            'failed_at':     None,
            'attempts':      (message.attempts or 0) + 1,
        })

        await self.record(EventType.MESSAGE_RETRIED, message, conversation)
        await self.commit_and_publish()

        return await self.read(message)
