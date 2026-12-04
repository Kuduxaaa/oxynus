"""
Match and replace rules of the proxy.

Reading and testing the rules is open to anyone who may use the proxy;
changing them is for the user alone, because they rewrite every message
the browser sends and receives through Phantom.
"""

from fastapi import APIRouter

from app.api.deps import Rewrites
from app.api.v1.connections.guard import UserOnly
from app.schemas.rewrite import ReplaceRulesState, ReplaceRulesTest, ReplaceRulesTestResult, ReplaceRulesUpdate


router = APIRouter(tags=['proxy'])


@router.get('/proxy/match-replace', response_model=ReplaceRulesState)
async def get_match_replace(rewrites: Rewrites) -> ReplaceRulesState:
    """
    The saved match and replace rules, in the order they run.
    """

    return rewrites.rules()


@router.put('/proxy/match-replace', response_model=ReplaceRulesState, dependencies=UserOnly)
async def set_match_replace(payload: ReplaceRulesUpdate, rewrites: Rewrites) -> ReplaceRulesState:
    """
    Replace every match and replace rule with a full ordered list.
    """

    return await rewrites.set_rules(payload)


@router.post('/proxy/match-replace/test', response_model=ReplaceRulesTestResult)
async def test_match_replace(payload: ReplaceRulesTest, rewrites: Rewrites) -> ReplaceRulesTestResult:
    """
    Run rules on a sample message; nothing is changed.
    """

    return rewrites.test(payload)
