from decimal import Decimal
from secrets import token_bytes

import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import select

from app.models.billing import BillingItemConfig, ReferredDoctor
from app.models.branch import Branch
from app.models.pharmacy import PharmacyInvestigationSetting
from app.scripts.import_saveon_catalog import CONTEXT, Catalog, import_catalog, load_catalog
from test_opd_workflow_integration import database, db  # noqa: F401


def sample():
    return Catalog(
        exams=[dict(code="0009", name="Demo investigation", area="laboratory", category="Tests",
                    specimen=None, turnaround="6 h", price="120.00", urgent_price="175.50", stat_price="210.00",
                    normal_hours=6, urgent_hours=2, stat_hours=None, discount_allowed=False, is_active=True,
                    description="Test service")],
        referrals=[dict(doctor_code="R01", full_name="Test Referrer", specialty=None,
                        phone=None, referrer_type="external_doctor")],
    )


def test_encrypted_catalogue_requires_matching_key(tmp_path):
    key = tmp_path / "key"
    bundle = tmp_path / "catalog.enc"
    key.write_bytes(AESGCM.generate_key(bit_length=256))
    nonce = token_bytes(12)
    bundle.write_bytes(nonce + AESGCM(key.read_bytes()).encrypt(nonce, sample().model_dump_json().encode(), CONTEXT))
    assert load_catalog(bundle, key) == sample()
    key.write_bytes(AESGCM.generate_key(bit_length=256))
    with pytest.raises(ValueError, match="Cannot open"):
        load_catalog(bundle, key)


def test_add_only_import_preserves_existing_records(db):
    branch = Branch(name="Training clinic", code="TRAINING")
    db.add(branch)
    db.flush()
    report = import_catalog(db, branch, sample())
    assert report["new_diagnostic_links"] == 1
    assert not db.scalar(select(BillingItemConfig.id))
    assert report == import_catalog(db, branch, sample(), apply=True)
    item = db.scalars(select(BillingItemConfig)).one()
    linked = db.scalars(select(PharmacyInvestigationSetting)).one()
    assert item.source_entity_id == linked.id and item.service_code == linked.code == "0009"
    assert linked.fee == item.unit_price == 120
    assert item.urgent_price == Decimal("175.50") and item.urgent_hours == 2
    assert item.stat_price == 210 and item.stat_hours is None
    item.urgent_price = 300
    ref = db.scalars(select(ReferredDoctor)).one()
    ref.full_name = "Updated name"
    db.flush()
    repeated = import_catalog(db, branch, sample(), apply=True)
    assert repeated["existing_services"] == repeated["existing_referrals"] == 1
    assert repeated["new_services"] == repeated["new_referrals"] == 0
    assert db.scalars(select(BillingItemConfig)).one().urgent_price == 300
    assert db.scalars(select(ReferredDoctor)).one().full_name == "Updated name"
