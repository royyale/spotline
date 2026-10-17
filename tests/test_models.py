from datetime import date

from sqlalchemy import select

from app.models import Benefit, Program, User
from app.security import get_crypto


def test_user_lookup_by_hash_only(db):
    c = get_crypto()
    phone = "+13125550100"
    user = User(phone_encrypted=c.encrypt(phone), phone_hash=c.hash(phone), first_name="Tasha")
    user.benefits.append(Benefit(program=Program.SNAP, renewal_date=date(2026, 11, 15)))
    db.add(user)
    db.commit()

    found = db.scalar(select(User).where(User.phone_hash == c.hash(phone)))
    assert found is not None
    assert found.first_name == "Tasha"
    assert c.decrypt(found.phone_encrypted) == phone
    assert found.benefits[0].program is Program.SNAP
    # Raw phone never appears in the row
    assert phone not in found.phone_encrypted


def test_cascade_delete_wipes_children(db):
    c = get_crypto()
    user = User(phone_encrypted=c.encrypt("+13125550101"), phone_hash=c.hash("+13125550101"))
    user.benefits.append(Benefit(program=Program.MEDICAID))
    db.add(user)
    db.commit()
    db.delete(user)
    db.commit()
    assert db.scalar(select(Benefit)) is None
