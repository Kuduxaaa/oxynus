"""
The repositories of the Bridge services, bound to their unit of work.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories import (
    AgentRepository,
    ApprovalRepository,
    ConversationRepository,
    EventRepository,
    MessageRepository,
    TaskRepository,
)


class BridgeRepositories:
    """
    Repository accessors; the service provides `session`.
    """

    session: AsyncSession

    @property
    def conversations(self) -> ConversationRepository:
        """
        Conversation repository.
        """

        return ConversationRepository(self.session)

    @property
    def messages(self) -> MessageRepository:
        """
        Message repository.
        """

        return MessageRepository(self.session)

    @property
    def tasks(self) -> TaskRepository:
        """
        Task repository.
        """

        return TaskRepository(self.session)

    @property
    def approvals(self) -> ApprovalRepository:
        """
        Approval repository.
        """

        return ApprovalRepository(self.session)

    @property
    def events(self) -> EventRepository:
        """
        Event repository.
        """

        return EventRepository(self.session)

    @property
    def agents(self) -> AgentRepository:
        """
        Agent registry repository.
        """

        return AgentRepository(self.session)
