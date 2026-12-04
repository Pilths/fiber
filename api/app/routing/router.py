from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query

from app.auth.deps import DB, get_current_user
from app.routing import service

router = APIRouter(prefix="/api/routes", dependencies=[Depends(get_current_user)])


@router.get("/endpoints")
def endpoints(db: DB) -> list[dict[str, Any]]:
    return service.endpoints(db)


@router.get("")
def routes(db: DB, frm: Annotated[int, Query(alias="from")], to: int, cores_needed: Annotated[int, Query(ge=1)],
           sort: Literal["km", "free_cores"] = "km") -> dict[str, Any]:
    return service.find_routes(db, frm, to, cores_needed, sort)

