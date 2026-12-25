"""Records follow the client card they belong to.

Owner scopes (own / team) are per record, so when an admin hands a client card to another rep, the people, deals,
notes and tasks still owned by the admin would stay hidden from the new owner — the card would look empty. Like
HubSpot / Pipedrive, a record is therefore also readable (and editable) when the card, person or deal it is linked to
is in the caller's scope. Deleting still requires owning the record itself.
"""

from collections.abc import Callable

from sqlalchemy import ColumnElement, or_, select

from app.models import Activity, Company, Contact, Deal
from app.models.base import OwnedMixin
from app.services.permissions import Module
from app.services.visibility import Visibility

Scope = Callable[[Module], Visibility]

# child model → (foreign key, parent model)
LINKS: dict[type[OwnedMixin], tuple[tuple[str, type[OwnedMixin]], ...]] = {
    Contact: (("company_id", Company),),
    Deal: (("company_id", Company),),
    Activity: (("company_id", Company), ("contact_id", Contact), ("deal_id", Deal)),
}
MODULES: dict[type[OwnedMixin], Module] = {Company: "companies", Contact: "contacts", Deal: "deals", Activity: "activities"}


def readable(model: type[OwnedMixin], workspace_id: str, scope: Scope, visibility: Visibility | None = None) -> ColumnElement[bool]:
    """Rows of `model` the caller owns (by scope) or that hang off a parent record the caller can read."""
    mine = visibility or scope(MODULES[model])
    own = mine.where(model)
    links = LINKS.get(model, ())
    if mine.owners is None or not links:
        return own
    parents = [
        getattr(model, fk).in_(select(parent.id).where(parent.workspace_id == workspace_id, readable(parent, workspace_id, scope)))
        for fk, parent in links
    ]
    return or_(own, *parents)
