"""Account endpoints."""

import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from psycopg.types.json import Json

from app.api.dependencies import get_db
from app.schemas.account import AccountCreate, AccountRead, BranchRead
from app.utils.security import get_current_user, require_roles

router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.get("/branches", response_model=list[BranchRead])
def list_branches(
    connection=Depends(get_db),
    _actor=Depends(require_roles("administrator")),
) -> list[BranchRead]:
    rows = connection.execute(
        "SELECT branch_id, branch_name, ifsc_code FROM branch ORDER BY branch_name, branch_id"
    ).fetchall()
    return [BranchRead.model_validate(row) for row in rows]


@router.post("", response_model=AccountRead, status_code=status.HTTP_201_CREATED)
def create_account(
    request: AccountCreate,
    connection=Depends(get_db),
    actor=Depends(require_roles("administrator")),
) -> AccountRead:
    customer = connection.execute(
        "SELECT customer_id FROM customer WHERE customer_id = %s AND status = 'active'",
        (request.customer_id,),
    ).fetchone()
    if customer is None:
        raise HTTPException(status_code=404, detail="Active customer not found")

    branch = connection.execute("SELECT branch_id FROM branch WHERE branch_id = %s", (request.branch_id,)).fetchone()
    if branch is None:
        raise HTTPException(status_code=404, detail="Branch not found")

    row = None
    for _ in range(5):
        account_number = f"SIM{secrets.token_hex(8).upper()}"
        row = connection.execute(
            """
            INSERT INTO account (customer_id, branch_id, account_number, account_type, currency_code)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (account_number) DO NOTHING
            RETURNING *
            """,
            (request.customer_id, request.branch_id, account_number, request.account_type, request.currency_code),
        ).fetchone()
        if row is not None:
            break
    if row is None:
        raise HTTPException(status_code=503, detail="Could not allocate a unique account number; please retry")

    connection.execute(
        """
        INSERT INTO audit_log (user_id, action, entity_type, entity_id, details)
        VALUES (%s, 'create_account', 'account', %s, %s)
        """,
        (
            actor["user_id"],
            row["account_id"],
            Json(
                {
                    "customer_id": request.customer_id,
                    "branch_id": request.branch_id,
                    "account_type": request.account_type,
                    "currency_code": request.currency_code,
                }
            ),
        ),
    )
    return AccountRead.model_validate(row)


def _account_visible(account: dict, user: dict) -> bool:
    return user["role_name"] != "customer" or account["customer_id"] == user.get("customer_id")


@router.get("", response_model=list[AccountRead])
def list_accounts(connection=Depends(get_db), user=Depends(get_current_user)) -> list[AccountRead]:
    if user["role_name"] == "customer":
        rows = connection.execute(
            "SELECT * FROM account WHERE customer_id = %s ORDER BY account_id",
            (user.get("customer_id"),),
        ).fetchall()
    else:
        rows = connection.execute("SELECT * FROM account ORDER BY account_id").fetchall()
    return [AccountRead.model_validate(row) for row in rows]


@router.get("/{account_id}", response_model=AccountRead)
def get_account(account_id: int, connection=Depends(get_db), user=Depends(get_current_user)) -> AccountRead:
    row = connection.execute("SELECT * FROM account WHERE account_id = %s", (account_id,)).fetchone()
    if row is None or not _account_visible(row, user):
        raise HTTPException(status_code=404, detail="Account not found")
    return AccountRead.model_validate(row)
