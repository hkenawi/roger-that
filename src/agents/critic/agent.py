"""Compose the independent sufficiency reviewer with typed holistic output.

A different model can be configured explicitly; otherwise Gemini is used. Free
access to an alternative is never assumed, and the reviewer has no mutation tools."""

from pathlib import Path
from agents import (
    Agent,
    Model,
    ModelSettings,
)

from src.config.constants import RUNTIME
from src.config import ApplicationSettings
from src.agents.models import CriticVerdict


def create_critic_agent(
    settings: ApplicationSettings,
    model: Model | None = None,
    use_generator_model: bool = False,
) -> Agent[None]:
    """Build a reviewer without contacting the configured provider."""
    model_name: str = (
        settings.model_name if use_generator_model else settings.critic_model_name
    )
    selected_model: Model
    if model is None:
        from agents.extensions.models.litellm_model import LitellmModel

        selected_model = LitellmModel(model=model_name)
    else:
        selected_model = model
    return Agent(
        name="Roger reviewer",
        instructions=Path(__file__).with_name(RUNTIME.instruction_filename).read_text(),
        model=selected_model,
        model_settings=ModelSettings(
            include_usage=True,
            max_tokens=2000,
            extra_args=settings.model_arguments,
        ),
        output_type=CriticVerdict,
    )
