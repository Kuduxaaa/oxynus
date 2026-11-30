"""
Bug bounty accounts and the program directory
(`docs/guides/programs.md`). User only: agent calls are refused.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, Response, status as http

from app.api.deps import ContainerDep, SessionDep
from app.api.v1.connections.guard import UserOnly
from app.schemas.bounty import AccountCreate, AccountRead, AccountUpdate, InboxItem, InboxSeen, ProgramDetail, ProgramRead, ProgramUpdate, SnapshotRead, SyncResult, VaultFromProgram
from app.services.bounty_service import BountyService


router = APIRouter(prefix='/bounty', tags=['bounty'], dependencies=UserOnly)


def bounty_service(session: SessionDep, container: ContainerDep) -> BountyService:
    """
    Provide a BountyService; `container.bounty_transport` replaces the
    network in tests.
    """

    return BountyService(session, container.bus, container.settings, transport=getattr(container, 'bounty_transport', None))


Bounty = Depends(bounty_service)


@router.get('/accounts', response_model=List[AccountRead])
async def list_accounts(bounty: BountyService = Bounty) -> List[AccountRead]:
    """
    Connected researcher accounts, without tokens.
    """

    return await bounty.accounts()


@router.post('/accounts', response_model=AccountRead, status_code=http.HTTP_201_CREATED)
async def connect_account(payload: AccountCreate, bounty: BountyService = Bounty) -> AccountRead:
    """
    Check the API credentials with the provider and keep them encrypted.
    """

    return await bounty.connect(payload)


@router.patch('/accounts/{account_id}', response_model=AccountRead)
async def update_account(account_id: int, payload: AccountUpdate, bounty: BountyService = Bounty) -> AccountRead:
    """
    Rename an account or replace its token (checked first).
    """

    return await bounty.update_account(account_id, payload)


@router.post('/accounts/{account_id}/check', response_model=AccountRead)
async def check_account(account_id: int, bounty: BountyService = Bounty) -> AccountRead:
    """
    Check the stored credentials again.
    """

    return await bounty.check(account_id)


@router.post('/accounts/{account_id}/sync', response_model=SyncResult)
async def sync_account(account_id: int, bounty: BountyService = Bounty) -> SyncResult:
    """
    Read the programs the account can see (read-only).
    """

    return await bounty.sync(account_id)


@router.delete('/accounts/{account_id}', status_code=http.HTTP_204_NO_CONTENT)
async def disconnect_account(account_id: int, bounty: BountyService = Bounty) -> Response:
    """
    Forget the account, its token, programs and snapshots; vaults stay.
    """

    await bounty.disconnect(account_id)

    return Response(status_code=http.HTTP_204_NO_CONTENT)


@router.get('/inbox', response_model=List[InboxItem])
async def scope_inbox(bounty: BountyService = Bounty) -> List[InboxItem]:
    """
    Scope changes not marked seen, newest first.
    """

    return await bounty.inbox()


@router.post('/inbox/seen')
async def mark_seen(payload: InboxSeen, bounty: BountyService = Bounty) -> dict:
    """
    Mark scope changes seen.
    """

    return {'seen': await bounty.mark_seen(payload.snapshot_ids)}


@router.get('/programs', response_model=List[ProgramRead])
async def list_programs(
    bounty:      BountyService = Bounty,
    search:      Optional[str] = Query(default=None, max_length=120),
    submissions: Optional[str] = Query(default=None, pattern='^(open|paused|closed|unknown)$'),
    bounties:    Optional[bool] = None,
    watched:     Optional[bool] = None,
    account_id:  Optional[int] = None,
) -> List[ProgramRead]:
    """
    The program directory with filters.
    """

    return await bounty.programs(search, submissions, bounties, watched, account_id)


@router.get('/programs/{program_id}', response_model=ProgramDetail)
async def get_program(program_id: int, bounty: BountyService = Bounty) -> ProgramDetail:
    """
    One program with its policy and the provider's raw fields.
    """

    return await bounty.program_detail(program_id)


@router.patch('/programs/{program_id}', response_model=ProgramRead)
async def update_program(program_id: int, payload: ProgramUpdate, bounty: BountyService = Bounty) -> ProgramRead:
    """
    Watch or unwatch a program.
    """

    return await bounty.update_program(program_id, payload)


@router.get('/programs/{program_id}/snapshots', response_model=List[SnapshotRead])
async def list_snapshots(program_id: int, bounty: BountyService = Bounty) -> List[SnapshotRead]:
    """
    Scope snapshots, newest first, each with its difference.
    """

    return await bounty.snapshots(program_id)


@router.post('/programs/{program_id}/refresh', response_model=SnapshotRead)
async def refresh_program(program_id: int, bounty: BountyService = Bounty) -> SnapshotRead:
    """
    Fetch the program and its scope; a changed scope makes a snapshot.
    """

    return await bounty.refresh_scope(program_id)


@router.post('/programs/{program_id}/snapshots/{snapshot_id}/adopt', response_model=SnapshotRead)
async def adopt_snapshot(program_id: int, snapshot_id: int, bounty: BountyService = Bounty) -> SnapshotRead:
    """
    Apply the reviewed latest snapshot to the linked vault.
    """

    return await bounty.adopt(program_id, snapshot_id)


@router.post('/programs/{program_id}/vault', response_model=ProgramRead, status_code=http.HTTP_201_CREATED)
async def vault_from_program(program_id: int, payload: VaultFromProgram, bounty: BountyService = Bounty) -> ProgramRead:
    """
    Create a vault from the program's latest scope, with confirmation.
    """

    return await bounty.create_vault(program_id, payload)
