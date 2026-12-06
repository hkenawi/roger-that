"""Compose the autonomous generator from the approved SDK and Gemini adapter.

The SDK owns tool execution. Tests may supply a controlled external Model at this
same boundary without replacing internal recruiting operations."""

from pathlib import Path
from agents import (
    Agent,
    Model,
    ModelSettings,
)

from src.config.constants import RUNTIME
from src.config import ApplicationSettings
from src.agents.models import AgentCandidate
from src.agents.generator.tools import (
    RecruitingContext,
    create_generator_tools,
)


def create_generator_agent(
    settings: ApplicationSettings,
    model: Model | None = None,
) -> Agent[RecruitingContext]:
    """Build one typed tool-using agent without starting a network request."""
    selected_model: Model
    if model is None:
        from agents.extensions.models.litellm_model import LitellmModel

        selected_model = LitellmModel(model=settings.model_name)
    else:
        selected_model = model
    return Agent(
        name=RUNTIME.application_name,
        instructions=Path(__file__).with_name(RUNTIME.instruction_filename).read_text(),
        model=selected_model,
        model_settings=ModelSettings(
            include_usage=True,
            max_tokens=6000,
            extra_args=settings.model_arguments,
        ),
        tools=list(create_generator_tools()),
        output_type=AgentCandidate,
    )
