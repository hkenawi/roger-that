"""Own the complete HTTP interface, schemas, lifecycle, and frontend serving."""

from src.api.app import create_application

__all__: list[str] = ["create_application"]
