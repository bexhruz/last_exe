from datetime import datetime
from decimal import Decimal
from typing import Optional, List
from uuid import UUID
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, func, or_, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.person import Person
from app.models.debt import Debt, DebtType
from app.models.currency import Currency
from app.schemas.debt import (
    DebtCreate,
    DebtUpdate,
    DebtResponse,
    DebtListResponse,
    DebtGroupedResponse,
    PersonDebtsGroup
)
from app.schemas.person import PersonResponse

router = APIRouter(prefix="/api/debts", tags=["debts"])


@router.post("/", response_model=DebtResponse, status_code=status.HTTP_201_CREATED)
async def create_debt(
    debt_data: DebtCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if debt_data.due_at < debt_data.borrowed_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="due_at must be greater than or equal to borrowed_at"
        )
    
    result = await db.execute(
        select(Currency).filter(Currency.code == debt_data.currency)
    )
    currency = result.scalar_one_or_none()
    if not currency:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid currency code"
        )
    
    person_id = debt_data.person_id
    
    if not person_id and debt_data.person:
        person = Person(
            user_id=current_user.id,
            full_name=debt_data.person.full_name,
            phone=debt_data.person.phone,
            note=debt_data.person.note,
            created_at=datetime.utcnow()
        )
        db.add(person)
        await db.flush()
        person_id = person.id
    elif person_id:
        result = await db.execute(
            select(Person).filter(
                Person.id == person_id,
                Person.user_id == current_user.id
            )
        )
        person = result.scalar_one_or_none()
        if not person:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Person not found"
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either person or person_id must be provided"
        )
    
    debt = Debt(
        user_id=current_user.id,
        person_id=person_id,
        debt_type=DebtType[debt_data.debt_type],
        amount=debt_data.amount,
        currency=debt_data.currency,
        description=debt_data.description,
        borrowed_at=debt_data.borrowed_at,
        due_at=debt_data.due_at,
        reminder_at=debt_data.reminder_at,
        created_at=datetime.utcnow()
    )
    
    db.add(debt)
    await db.commit()
    
    result = await db.execute(
        select(Debt).options(selectinload(Debt.__mapper__.relationships["person"])).filter(Debt.id == debt.id)
    )
    debt_with_person = result.scalar_one()
    
    result = await db.execute(select(Person).filter(Person.id == debt_with_person.person_id))
    person_obj = result.scalar_one()
    
    return DebtResponse(
        id=debt_with_person.id,
        user_id=debt_with_person.user_id,
        person_id=debt_with_person.person_id,
        person=PersonResponse.model_validate(person_obj),
        debt_type=debt_with_person.debt_type.value,
        amount=f"{debt_with_person.amount:.2f}",
        currency=debt_with_person.currency,
        description=debt_with_person.description,
        created_at=debt_with_person.created_at,
        borrowed_at=debt_with_person.borrowed_at,
        due_at=debt_with_person.due_at,
        returned=debt_with_person.returned,
        returned_at=debt_with_person.returned_at,
        reminder_at=debt_with_person.reminder_at,
        reminded_at=debt_with_person.reminded_at
    )


@router.get("/", response_model=DebtListResponse | DebtGroupedResponse)
async def list_debts(
    debt_type: Optional[str] = Query(None),
    person_id: Optional[UUID] = Query(None),
    q: Optional[str] = Query(None),
    currency: Optional[str] = Query(None),
    limit: int = Query(20, le=100),
    offset: int = Query(0, ge=0),
    sort: str = Query("-created_at"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if debt_type == "individual" and not person_id:
        result = await db.execute(
            select(Debt).filter(Debt.user_id == current_user.id)
        )
        all_debts = result.scalars().all()
        
        person_ids = set(debt.person_id for debt in all_debts)
        result = await db.execute(
            select(Person).filter(Person.id.in_(person_ids))
        )
        persons = {p.id: p for p in result.scalars().all()}
        
        grouped = defaultdict(lambda: {
            "person": None,
            "total_owed_to": Decimal("0"),
            "total_owed_by": Decimal("0"),
            "debts": []
        })
        
        for debt in all_debts:
            person = persons[debt.person_id]
            grouped[debt.person_id]["person"] = person
            
            if debt.debt_type == DebtType.owed_to:
                grouped[debt.person_id]["total_owed_to"] += Decimal(str(debt.amount))
            elif debt.debt_type == DebtType.owed_by:
                grouped[debt.person_id]["total_owed_by"] += Decimal(str(debt.amount))
            
            grouped[debt.person_id]["debts"].append(DebtResponse(
                id=debt.id,
                user_id=debt.user_id,
                person_id=debt.person_id,
                person=PersonResponse.model_validate(person),
                debt_type=debt.debt_type.value,
                amount=f"{debt.amount:.2f}",
                currency=debt.currency,
                description=debt.description,
                created_at=debt.created_at,
                borrowed_at=debt.borrowed_at,
                due_at=debt.due_at,
                returned=debt.returned,
                returned_at=debt.returned_at,
                reminder_at=debt.reminder_at,
                reminded_at=debt.reminded_at
            ))
        
        grouped_list = []
        for group_data in grouped.values():
            grouped_list.append(PersonDebtsGroup(
                person=PersonResponse.model_validate(group_data["person"]),
                total_owed_to=f"{group_data['total_owed_to']:.2f}",
                total_owed_by=f"{group_data['total_owed_by']:.2f}",
                debts=group_data["debts"]
            ))
        
        return DebtGroupedResponse(grouped_by_person=grouped_list)
    
    query = select(Debt).filter(Debt.user_id == current_user.id)
    
    if debt_type and debt_type != "individual":
        if debt_type not in ["owed_to", "owed_by"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid debt_type"
            )
        query = query.filter(Debt.debt_type == DebtType[debt_type])
    
    if person_id:
        query = query.filter(Debt.person_id == person_id)
    
    if currency:
        query = query.filter(Debt.currency == currency)
    
    if q:
        subquery = select(Person.id).filter(
            Person.user_id == current_user.id,
            Person.full_name.ilike(f"%{q}%")
        )
        query = query.filter(
            or_(
                Debt.description.ilike(f"%{q}%"),
                Debt.person_id.in_(subquery)
            )
        )
    
    sort_field = sort.lstrip("-")
    sort_direction = desc if sort.startswith("-") else asc
    
    if sort_field == "created_at":
        query = query.order_by(sort_direction(Debt.created_at))
    elif sort_field == "due_at":
        query = query.order_by(sort_direction(Debt.due_at))
    else:
        query = query.order_by(desc(Debt.created_at))
    
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    query = query.limit(limit).offset(offset)
    result = await db.execute(query)
    debts = result.scalars().all()
    
    person_ids = set(debt.person_id for debt in debts)
    if person_ids:
        result = await db.execute(
            select(Person).filter(Person.id.in_(person_ids))
        )
        persons = {p.id: p for p in result.scalars().all()}
    else:
        persons = {}
    
    items = []
    for debt in debts:
        person = persons.get(debt.person_id)
        if person:
            items.append(DebtResponse(
                id=debt.id,
                user_id=debt.user_id,
                person_id=debt.person_id,
                person=PersonResponse.model_validate(person),
                debt_type=debt.debt_type.value,
                amount=f"{debt.amount:.2f}",
                currency=debt.currency,
                description=debt.description,
                created_at=debt.created_at,
                borrowed_at=debt.borrowed_at,
                due_at=debt.due_at,
                returned=debt.returned,
                returned_at=debt.returned_at,
                reminder_at=debt.reminder_at,
                reminded_at=debt.reminded_at
            ))
    
    return DebtListResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset
    )


@router.patch("/{debt_id}/", response_model=DebtResponse)
async def update_debt(
    debt_id: UUID,
    debt_data: DebtUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Debt).filter(
            Debt.id == debt_id,
            Debt.user_id == current_user.id
        )
    )
    debt = result.scalar_one_or_none()
    
    if not debt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Debt not found"
        )
    
    if debt_data.currency:
        result = await db.execute(
            select(Currency).filter(Currency.code == debt_data.currency)
        )
        currency = result.scalar_one_or_none()
        if not currency:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid currency code"
            )
    
    if debt_data.person_id is not None:
        result = await db.execute(
            select(Person).filter(
                Person.id == debt_data.person_id,
                Person.user_id == current_user.id
            )
        )
        person = result.scalar_one_or_none()
        if not person:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Person not found"
            )
        debt.person_id = debt_data.person_id
    
    if debt_data.debt_type is not None:
        debt.debt_type = DebtType[debt_data.debt_type]
    if debt_data.amount is not None:
        debt.amount = debt_data.amount
    if debt_data.currency is not None:
        debt.currency = debt_data.currency
    if debt_data.description is not None:
        debt.description = debt_data.description
    if debt_data.borrowed_at is not None:
        debt.borrowed_at = debt_data.borrowed_at
    if debt_data.due_at is not None:
        debt.due_at = debt_data.due_at
    if debt_data.reminder_at is not None:
        debt.reminder_at = debt_data.reminder_at
    if debt_data.returned is not None:
        debt.returned = debt_data.returned
        if debt_data.returned:
            debt.returned_at = datetime.utcnow()
    
    borrowed_at = debt.borrowed_at
    due_at = debt.due_at
    if due_at < borrowed_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="due_at must be greater than or equal to borrowed_at"
        )
    
    await db.commit()
    await db.refresh(debt)
    
    result = await db.execute(select(Person).filter(Person.id == debt.person_id))
    person_obj = result.scalar_one()
    
    return DebtResponse(
        id=debt.id,
        user_id=debt.user_id,
        person_id=debt.person_id,
        person=PersonResponse.model_validate(person_obj),
        debt_type=debt.debt_type.value,
        amount=f"{debt.amount:.2f}",
        currency=debt.currency,
        description=debt.description,
        created_at=debt.created_at,
        borrowed_at=debt.borrowed_at,
        due_at=debt.due_at,
        returned=debt.returned,
        returned_at=debt.returned_at,
        reminder_at=debt.reminder_at,
        reminded_at=debt.reminded_at
    )


@router.delete("/{debt_id}/", status_code=status.HTTP_204_NO_CONTENT)
async def delete_debt(
    debt_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Debt).filter(
            Debt.id == debt_id,
            Debt.user_id == current_user.id
        )
    )
    debt = result.scalar_one_or_none()
    
    if not debt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Debt not found"
        )
    
    await db.delete(debt)
    await db.commit()
