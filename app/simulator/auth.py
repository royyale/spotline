"""One shared password for the demo console (/sim), its reset/clock/queue controls and the staff
page (/nav). The family chat's endpoints (/sim/send, /sim/thread, /sim/photo, /sim/media) stay
open because /try depends on them.

Off when STAFF_PASSWORD is unset (local dev and tests). On in any public deployment: the console can
wipe the database and the queue shows families' threads."""

import secrets

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from app.config import get_settings

_basic = HTTPBasic(auto_error=False)


def require_staff(
    request: Request, credentials: HTTPBasicCredentials | None = Depends(_basic)
) -> None:
    expected = get_settings().staff_password
    if not expected:
        return
    given = credentials.password if credentials else ""
    if not secrets.compare_digest(given.encode(), expected.encode()):
        raise HTTPException(
            status_code=401,
            detail="Staff only.",
            headers={"WWW-Authenticate": 'Basic realm="Spotline staff"'},
        )


STAFF = [Depends(require_staff)]
