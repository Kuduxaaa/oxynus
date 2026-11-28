"""
Provider kinds: which adapter serves each, and the presets the interface
offers (usual base URL, remote or local, whether a credential is needed).
"""

from dataclasses import dataclass
from typing import Dict, List, Literal, Optional, Type

from app.agents.providers.anthropic import AnthropicAdapter
from app.agents.providers.base import Adapter, ProviderConfig
from app.agents.providers.gemini import GeminiAdapter
from app.agents.providers.openai_compat import OpenAICompatAdapter


Kind = Literal['openai', 'anthropic', 'deepseek', 'gemini', 'openai_compatible', 'ollama', 'lmstudio']


@dataclass(frozen=True)
class Preset:
    """
    One provider preset.

    Attributes:
        kind: Provider kind.
        label: Display name.
        adapter: Adapter family (`openai_compat`, `anthropic`, `gemini`).
        base_url: Usual API base URL.
        mode: `remote` or `local`.
        needs_secret: Whether a credential is required.
        hint: One line shown in the interface.
    """

    kind:         str
    label:        str
    adapter:      str
    base_url:     str
    mode:         str
    needs_secret: bool
    hint:         str

    def to_json(self) -> Dict[str, object]:
        """
        Plain representation.
        """

        return dict(self.__dict__)


PRESETS: Dict[str, Preset] = {preset.kind: preset for preset in (
    Preset('openai', 'OpenAI', 'openai_compat', 'https://api.openai.com/v1', 'remote', True, 'API key from platform.openai.com'),
    Preset('anthropic', 'Anthropic', 'anthropic', 'https://api.anthropic.com', 'remote', True, 'API key from console.anthropic.com'),
    Preset('deepseek', 'DeepSeek', 'openai_compat', 'https://api.deepseek.com/v1', 'remote', True, 'API key from platform.deepseek.com'),
    Preset('gemini', 'Google Gemini', 'gemini', 'https://generativelanguage.googleapis.com/v1beta', 'remote', True, 'API key from Google AI Studio'),
    Preset('openai_compatible', 'OpenAI-compatible', 'openai_compat', 'https://', 'remote', False, 'Any endpoint that speaks /chat/completions'),
    Preset('ollama', 'Ollama', 'openai_compat', 'http://127.0.0.1:11434/v1', 'local', False, 'Ollama on this machine (its OpenAI endpoint)'),
    Preset('lmstudio', 'LM Studio', 'openai_compat', 'http://127.0.0.1:1234/v1', 'local', False, 'LM Studio local server'),
)}

ADAPTERS: Dict[str, Type[Adapter]] = {
    'openai_compat': OpenAICompatAdapter,
    'anthropic':     AnthropicAdapter,
    'gemini':        GeminiAdapter,
}


def preset_of(kind: str) -> Optional[Preset]:
    """
    The preset of a kind.
    """

    return PRESETS.get(kind)


def adapter_for(kind: str, config: ProviderConfig) -> Adapter:
    """
    The adapter serving a provider kind.

    Raises:
        KeyError: Unknown kind.
    """

    return ADAPTERS[PRESETS[kind].adapter](config)


def describe() -> List[Dict[str, object]]:
    """
    Every preset, for the interface.
    """

    return [preset.to_json() for preset in PRESETS.values()]
