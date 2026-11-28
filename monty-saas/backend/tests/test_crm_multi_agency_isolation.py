"""Isolation multi-agences — couche domaine CRM (sans Postgres)."""

from __future__ import annotations

import pytest

from app.core.rbac import MontyRole, TenantContext
from app.domain.crm_service import ContactRole, CrmService
from app.domain.country_packs import CountryCode


def _ctx(agency_id: str, role: MontyRole = MontyRole.AGENT, user_id: str = "user-1") -> TenantContext:
    return TenantContext(user_id=user_id, agency_id=agency_id, role=role)


def test_list_contacts_does_not_leak_across_agencies() -> None:
    crm = CrmService()
    a1 = _ctx("agency-aaa", user_id="u-a")
    a2 = _ctx("agency-bbb", user_id="u-b")

    c1 = crm.create_contact(
        a1,
        full_name="Contact Agence A",
        email="a@example.com",
        role=ContactRole.LEAD,
        country_code=CountryCode.FR,
        consent_granted=True,
    )
    c2 = crm.create_contact(
        a2,
        full_name="Contact Agence B",
        email="b@example.com",
        role=ContactRole.LEAD,
        country_code=CountryCode.FR,
        consent_granted=True,
    )

    listed_a = crm.list_contacts(a1)
    listed_b = crm.list_contacts(a2)

    ids_a = {c.id for c in listed_a}
    ids_b = {c.id for c in listed_b}

    assert c1.id in ids_a
    assert c2.id not in ids_a
    assert c2.id in ids_b
    assert c1.id not in ids_b


def test_private_notes_blocked_across_agencies() -> None:
    crm = CrmService()
    a1 = _ctx("agency-aaa", role=MontyRole.AGENT, user_id="agent-a")
    a2 = _ctx("agency-bbb", role=MontyRole.AGENT, user_id="agent-b")

    contact = crm.create_contact(
        a1,
        full_name="Seul A",
        email="seul@example.com",
        role=ContactRole.BUYER,
        country_code=CountryCode.FR,
        consent_granted=True,
    )
    crm.add_private_note(a1, contact_id=contact.id, content="Note confidentielle agence A")

    with pytest.raises((PermissionError, ValueError)):
        crm.list_private_notes(a2, contact_id=contact.id)

    with pytest.raises((PermissionError, ValueError)):
        crm.add_private_note(a2, contact_id=contact.id, content="tentative intrusion")


def test_buyer_role_cannot_read_crm() -> None:
    crm = CrmService()
    buyer = _ctx("agency-aaa", role=MontyRole.BUYER, user_id="buyer-1")
    with pytest.raises(PermissionError):
        crm.list_contacts(buyer)


def test_rgpd_export_scoped_to_agency() -> None:
    crm = CrmService()
    a1 = _ctx("agency-aaa", role=MontyRole.ADMIN, user_id="admin-a")
    a2 = _ctx("agency-bbb", role=MontyRole.ADMIN, user_id="admin-b")
    contact = crm.create_contact(
        a1,
        full_name="RGPD A",
        email="rgpd@example.com",
        role=ContactRole.SELLER,
        country_code=CountryCode.FR,
        consent_granted=True,
    )
    export = crm.export_contact_rgpd(a1, contact_id=contact.id)
    assert export is not None
    with pytest.raises((PermissionError, ValueError)):
        crm.export_contact_rgpd(a2, contact_id=contact.id)
