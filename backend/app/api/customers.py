"""Customer endpoints."""

import psycopg
from fastapi import APIRouter, Depends, HTTPException, status
from psycopg.types.json import Json

from app.api.dependencies import get_db
from app.schemas.customer import CustomerCreate, CustomerRead
from app.utils.security import get_current_user, require_roles

router = APIRouter(prefix="/customers", tags=["customers"])


@router.post("", response_model=CustomerRead, status_code=status.HTTP_201_CREATED)
def create_customer(
    request: CustomerCreate,
    connection=Depends(get_db),
    actor=Depends(require_roles("administrator")),
) -> CustomerRead:
    try:
        row = connection.execute(
            """
            INSERT INTO customer (full_name, email, phone, address)
            VALUES (%s, %s, %s, %s)
            RETURNING *
            """,
            (request.full_name, request.email, request.phone, request.address),
        ).fetchone()
    except psycopg.errors.UniqueViolation as exc:
        if exc.diag.constraint_name == "uq_customer_email_lower":
            raise HTTPException(status_code=409, detail="A customer with this email already exists") from exc
        raise

    connection.execute(
        """
        INSERT INTO audit_log (user_id, action, entity_type, entity_id, details)
        VALUES (%s, 'create_customer', 'customer', %s, %s)
        """,
        (actor["user_id"], row["customer_id"], Json({"email": row["email"]})),
    )
    return CustomerRead.model_validate(row)


@router.get("", response_model=list[CustomerRead])
def list_customers(connection=Depends(get_db), user=Depends(get_current_user)) -> list[CustomerRead]:
    if user["role_name"] == "customer":
        rows = connection.execute("SELECT * FROM customer WHERE customer_id = %s", (user.get("customer_id"),)).fetchall()
    else:
        rows = connection.execute("SELECT * FROM customer ORDER BY customer_id").fetchall()
    return [CustomerRead.model_validate(row) for row in rows]


@router.get("/{customer_id}", response_model=CustomerRead)
def get_customer(customer_id: int, connection=Depends(get_db), user=Depends(get_current_user)) -> CustomerRead:
    if user["role_name"] == "customer" and user.get("customer_id") != customer_id:
        raise HTTPException(status_code=404, detail="Customer not found")
    row = connection.execute("SELECT * FROM customer WHERE customer_id = %s", (customer_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return CustomerRead.model_validate(row)
