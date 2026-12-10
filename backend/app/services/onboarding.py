from sqlalchemy.orm import Session

from app.models import Membership, Pipeline, Stage, User, Workspace
from app.models.base import TenantMixin, new_id
from app.services.permissions import seed_roles

# (name, probability, color, is_won, is_lost) — a classic B2B pipeline.
DEFAULT_STAGES: list[tuple[str, int, str, bool, bool]] = [
    ("Lead In", 10, "slate", False, False),
    ("Qualified", 25, "blue", False, False),
    ("Discovery / Demo", 40, "violet", False, False),
    ("Proposal", 60, "amber", False, False),
    ("Negotiation", 80, "orange", False, False),
    ("Closed Won", 100, "emerald", True, False),
    ("Closed Lost", 0, "rose", False, True),
]


def default_stages(workspace_id: str, pipeline_id: str) -> list[Stage]:
    return [
        Stage(workspace_id=workspace_id, pipeline_id=pipeline_id, name=name, position=i, probability=p, color=color, is_won=won, is_lost=lost)
        for i, (name, p, color, won, lost) in enumerate(DEFAULT_STAGES)
    ]


# (name, colour) — the Clients board: qualify by hand, then customer and repeat customer. Names are translated in the UI.
CLIENT_STAGES: list[tuple[str, str]] = [
    ("New", "blue"), ("Contacted", "violet"), ("Interested", "amber"), ("Opportunity", "orange"),
    ("Customer", "emerald"), ("Repeat customer", "emerald"), ("Not a fit", "slate"),
]


def client_stages(workspace_id: str, pipeline_id: str) -> list[Stage]:
    return [Stage(workspace_id=workspace_id, pipeline_id=pipeline_id, name=name, position=i, color=color) for i, (name, color) in enumerate(CLIENT_STAGES)]


def client_pipeline(workspace_id: str, name: str = "Clients", is_default: bool = True) -> list[TenantMixin]:
    pipeline = Pipeline(id=new_id(), workspace_id=workspace_id, name=name, is_default=is_default, kind="clients")
    return [pipeline, *client_stages(workspace_id, pipeline.id)]


def default_pipeline(workspace_id: str, name: str = "Sales pipeline", is_default: bool = True) -> list[TenantMixin]:
    """A pipeline with the classic B2B stages; its id is set up front so the stages can point at it."""
    pipeline = Pipeline(id=new_id(), workspace_id=workspace_id, name=name, is_default=is_default)
    return [pipeline, *default_stages(workspace_id, pipeline.id)]


def workspace_defaults(workspace_id: str) -> list[TenantMixin]:
    """What every new company starts with: a deal pipeline, a client pipeline and the built-in access roles."""
    return [*default_pipeline(workspace_id), *client_pipeline(workspace_id), *seed_roles(workspace_id)]


def create_workspace(db: Session, owner: User, name: str, is_demo: bool = False) -> Workspace:
    workspace = Workspace(name=name, is_demo=is_demo)
    db.add(workspace)
    db.flush()
    db.add(Membership(workspace_id=workspace.id, user_id=owner.id, role="owner"))
    db.add_all(workspace_defaults(workspace.id))
    db.commit()
    return workspace
