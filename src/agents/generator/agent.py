"""Compose the autonomous generator from the approved SDK and Gemini adapter.

The SDK owns tool execution. Tests may supply a controlled external Model at this
same boundary without replacing internal recruiting operations."""

from pathlib import Path
from agents import Agent, Model, ModelSettings
from agents.extensions.models.litellm_model import LitellmModel

from src.config import ApplicationSettings
from src.agents.models import AgentCandidate
from src.agents.generator.tools import RecruitingContext, create_generator_tools


def create_generator_agent(
    settings: ApplicationSettings,
    model: Model | None = None,
) -> Agent[RecruitingContext]:
    """Build one typed tool-using agent without starting a network request."""
    return Agent(
        name="Roger",
        instructions=Path(__file__).with_name("instructions.md").read_text(),
        model=model or LitellmModel(model=settings.model_name),
        model_settings=ModelSettings(
            include_usage=True, max_tokens=6000,
            extra_args=settings.model_arguments,
        ),
        tools=create_generator_tools(),
        output_type=AgentCandidate,
    )
