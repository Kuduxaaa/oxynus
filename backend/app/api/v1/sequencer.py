"""
Randomness analysis of token samples (`docs/guides/sequencer.md`).
"""

from fastapi import APIRouter

from app.api.deps import Sequencer
from app.schemas.sequencer import SequencerRead, SequencerRequest


router = APIRouter(tags=['sequencer'])


@router.post('/vaults/{vault_id}/sequencer/analyze', response_model=SequencerRead)
async def analyze_tokens(vault_id: int, payload: SequencerRequest, sequencer: Sequencer) -> SequencerRead:
    """
    Analyse tokens given in `samples`, or read from the vault's history by
    `source` (a cookie, a response header or a body pattern). The report
    holds statistics only, never the tokens.
    """

    return await sequencer.analyze(vault_id, payload)
