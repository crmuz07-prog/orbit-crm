from sqlalchemy.orm import Session

from app.models import Membership, Pipeline, Stage, User, Workspace
from app.models.base import TenantMixin, new_id
from app.services.permissions import seed_roles

# (name, probability, color, is_won, is_lost) — a classic B2B pipeline. Seeded in Uzbek (the product's first language);
# names are workspace data and are never translated in the UI.
DEFAULT_STAGES: list[tuple[str, int, str, bool, bool]] = [
    ("Yangi lid", 10, "slate", False, False),
    ("Saralangan", 25, "blue", False, False),
    ("Tanishuv / Demo", 40, "violet", False, False),
    ("Taklif", 60, "amber", False, False),
    ("Muzokara", 80, "orange", False, False),
    ("Yutildi", 100, "emerald", True, False),
    ("Yoʻqotildi", 0, "rose", False, True),
]


def default_stages(workspace_id: str, pipeline_id: str) -> list[Stage]:
    return [
        Stage(workspace_id=workspace_id, pipeline_id=pipeline_id, name=name, position=i, probability=p, color=color, is_won=won, is_lost=lost)
        for i, (name, p, color, won, lost) in enumerate(DEFAULT_STAGES)
    ]


# (name, colour) — the Clients board: qualify by hand, then customer and repeat customer. Names are data: shown as written, renamed freely.
CLIENT_STAGES: list[tuple[str, str]] = [
    ("Yangi", "blue"), ("Bogʻlanildi", "violet"), ("Qiziqdi", "amber"), ("Potentsial", "orange"),
    ("Mijoz", "emerald"), ("Doimiy mijoz", "emerald"), ("Mos emas", "slate"),
]


def client_stages(workspace_id: str, pipeline_id: str) -> list[Stage]:
    # "Mos emas" asks for a reason when a client is moved there (is_lost on a client pipeline).
    return [Stage(workspace_id=workspace_id, pipeline_id=pipeline_id, name=name, position=i, color=color, is_lost=name == "Mos emas")
            for i, (name, color) in enumerate(CLIENT_STAGES)]


def client_pipeline(workspace_id: str, name: str = "Mijozlar voronkasi", is_default: bool = True) -> list[TenantMixin]:
    pipeline = Pipeline(id=new_id(), workspace_id=workspace_id, name=name, is_default=is_default, kind="clients")
    return [pipeline, *client_stages(workspace_id, pipeline.id)]


def default_pipeline(workspace_id: str, name: str = "Savdo voronkasi", is_default: bool = True) -> list[TenantMixin]:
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
