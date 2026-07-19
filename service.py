from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def get_seat_members(
    request: Request,
    db: Session,
):

    query = db.query(models.SeatMembers)

    seat_members_all = query.all()
    seat_members_all = (
        [new_data.to_dict() for new_data in seat_members_all]
        if seat_members_all
        else seat_members_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"seat_members_all": seat_members_all},
    }
    return res


async def get_fee_records(
    request: Request,
    db: Session,
):

    query = db.query(models.FeeRecords)

    fee_records_all = query.all()
    fee_records_all = (
        [new_data.to_dict() for new_data in fee_records_all]
        if fee_records_all
        else fee_records_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"fee_records_all": fee_records_all},
    }
    return res


async def get_fee_records_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.FeeRecords)
    query = query.filter(and_(models.FeeRecords.id == id))

    fee_records_one = query.first()

    fee_records_one = (
        (
            fee_records_one.to_dict()
            if hasattr(fee_records_one, "to_dict")
            else vars(fee_records_one)
        )
        if fee_records_one
        else fee_records_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"fee_records_one": fee_records_one},
    }
    return res


async def post_fee_records(
    request: Request,
    db: Session,
    raw_data: schemas.PostFeeRecords,
):
    seat_member_id: Union[int, float] = raw_data.seat_member_id
    month: str = raw_data.month
    fee_amount: float = raw_data.fee_amount
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    payment_status: str = raw_data.payment_status
    paid_on_dt: str = convert_to_datetime(raw_data.paid_on_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "month": month,
        "fee_amount": fee_amount,
        "paid_on_dt": paid_on_dt,
        "due_date_dt": due_date_dt,
        "created_at_dt": created_at_dt,
        "payment_status": payment_status,
        "seat_member_id": seat_member_id,
    }
    new_fee_records = models.FeeRecords(**record_to_be_added)
    db.add(new_fee_records)
    db.commit()
    db.refresh(new_fee_records)
    fee_records_inserted_record = new_fee_records.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"fee_records_inserted_record": fee_records_inserted_record},
    }
    return res


async def put_fee_records_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutFeeRecordsId,
):
    id: str = raw_data.id
    seat_member_id: Union[int, float] = raw_data.seat_member_id
    month: str = raw_data.month
    fee_amount: float = raw_data.fee_amount
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    payment_status: str = raw_data.payment_status
    paid_on_dt: str = convert_to_datetime(raw_data.paid_on_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.FeeRecords)
    query = query.filter(and_(models.FeeRecords.id == id))
    fee_records_edited_record = query.first()

    if fee_records_edited_record:
        for key, value in {
            "id": id,
            "month": month,
            "fee_amount": fee_amount,
            "paid_on_dt": paid_on_dt,
            "due_date_dt": due_date_dt,
            "created_at_dt": created_at_dt,
            "payment_status": payment_status,
            "seat_member_id": seat_member_id,
        }.items():
            setattr(fee_records_edited_record, key, value)

        db.commit()

        db.refresh(fee_records_edited_record)

        fee_records_edited_record = (
            fee_records_edited_record.to_dict()
            if hasattr(fee_records_edited_record, "to_dict")
            else vars(fee_records_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"fee_records_edited_record": fee_records_edited_record},
    }
    return res


async def delete_fee_records_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.FeeRecords)
    query = query.filter(and_(models.FeeRecords.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        fee_records_deleted = record_to_delete.to_dict()
    else:
        fee_records_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"fee_records_deleted": fee_records_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """grVxIsIxa3Ktjo6TR43a2GGacLLIuHfkoCiTmwCHbbU="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_notifications(
    request: Request,
    db: Session,
):

    query = db.query(models.Notifications)

    notifications_all = query.all()
    notifications_all = (
        [new_data.to_dict() for new_data in notifications_all]
        if notifications_all
        else notifications_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_all": notifications_all},
    }
    return res


async def get_notifications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))

    notifications_one = query.first()

    notifications_one = (
        (
            notifications_one.to_dict()
            if hasattr(notifications_one, "to_dict")
            else vars(notifications_one)
        )
        if notifications_one
        else notifications_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_one": notifications_one},
    }
    return res


async def post_notifications(
    request: Request,
    db: Session,
    raw_data: schemas.PostNotifications,
):
    seat_member_id: Union[int, float] = raw_data.seat_member_id
    message: str = raw_data.message
    scheduled_date_dt: str = convert_to_datetime(raw_data.scheduled_date_dt)
    sent_status: str = raw_data.sent_status
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "message": message,
        "sent_status": sent_status,
        "created_at_dt": created_at_dt,
        "seat_member_id": seat_member_id,
        "scheduled_date_dt": scheduled_date_dt,
    }
    new_notifications = models.Notifications(**record_to_be_added)
    db.add(new_notifications)
    db.commit()
    db.refresh(new_notifications)
    notifications_inserted_record = new_notifications.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_inserted_record": notifications_inserted_record},
    }
    return res


async def put_notifications_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutNotificationsId,
):
    id: str = raw_data.id
    seat_member_id: Union[int, float] = raw_data.seat_member_id
    message: str = raw_data.message
    scheduled_date_dt: str = convert_to_datetime(raw_data.scheduled_date_dt)
    sent_status: str = raw_data.sent_status
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))
    notifications_edited_record = query.first()

    if notifications_edited_record:
        for key, value in {
            "id": id,
            "message": message,
            "sent_status": sent_status,
            "created_at_dt": created_at_dt,
            "seat_member_id": seat_member_id,
            "scheduled_date_dt": scheduled_date_dt,
        }.items():
            setattr(notifications_edited_record, key, value)

        db.commit()

        db.refresh(notifications_edited_record)

        notifications_edited_record = (
            notifications_edited_record.to_dict()
            if hasattr(notifications_edited_record, "to_dict")
            else vars(notifications_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_edited_record": notifications_edited_record},
    }
    return res


async def delete_notifications_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Notifications)
    query = query.filter(and_(models.Notifications.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        notifications_deleted = record_to_delete.to_dict()
    else:
        notifications_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"notifications_deleted": notifications_deleted},
    }
    return res


async def get_seat_members_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.SeatMembers)
    query = query.filter(and_(models.SeatMembers.id == id))

    seat_members_one = query.first()

    seat_members_one = (
        (
            seat_members_one.to_dict()
            if hasattr(seat_members_one, "to_dict")
            else vars(seat_members_one)
        )
        if seat_members_one
        else seat_members_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"seat_members_one": seat_members_one},
    }
    return res


async def post_seat_members(
    request: Request,
    db: Session,
    raw_data: schemas.PostSeatMembers,
):
    seat_number: str = raw_data.seat_number
    name: str = raw_data.name
    phone_number: str = raw_data.phone_number
    address: str = raw_data.address
    member_status: str = raw_data.member_status
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "name": name,
        "address": address,
        "seat_number": seat_number,
        "phone_number": phone_number,
        "created_at_dt": created_at_dt,
        "member_status": member_status,
    }
    new_seat_members = models.SeatMembers(**record_to_be_added)
    db.add(new_seat_members)
    db.commit()
    db.refresh(new_seat_members)
    seat_members_inserted_record = new_seat_members.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"seat_members_inserted_record": seat_members_inserted_record},
    }
    return res


async def put_seat_members_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutSeatMembersId,
):
    id: str = raw_data.id
    seat_number: str = raw_data.seat_number
    name: str = raw_data.name
    phone_number: str = raw_data.phone_number
    address: str = raw_data.address
    member_status: str = raw_data.member_status
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.SeatMembers)
    query = query.filter(and_(models.SeatMembers.id == id))
    seat_members_edited_record = query.first()

    if seat_members_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "address": address,
            "seat_number": seat_number,
            "phone_number": phone_number,
            "created_at_dt": created_at_dt,
            "member_status": member_status,
        }.items():
            setattr(seat_members_edited_record, key, value)

        db.commit()

        db.refresh(seat_members_edited_record)

        seat_members_edited_record = (
            seat_members_edited_record.to_dict()
            if hasattr(seat_members_edited_record, "to_dict")
            else vars(seat_members_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"seat_members_edited_record": seat_members_edited_record},
    }
    return res


async def delete_seat_members_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.SeatMembers)
    query = query.filter(and_(models.SeatMembers.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        seat_members_deleted = record_to_delete.to_dict()
    else:
        seat_members_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"seat_members_deleted": seat_members_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """grVxIsIxa3Ktjo6TR43a2GGacLLIuHfkoCiTmwCHbbU="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJraGF0cmlkaXZ5YTE3NUBnbWFpbC5jb20iLCAidXNlcl9pZCI6ICI4MTQxYjUzZjY0ZTc0ZTU0OGRiYjI4MzEwMTBmNDM4NCIsICJvcmdfaWQiOiAiTkEiLCAic3RhdGUiOiAic2lnbnVwIiwgInJvbGVfbmFtZSI6ICJOQSIsICJyb2xlX2lkIjogIk5BIiwgInBsYW5faWQiOiAiMTAxIiwgImFjY291bnRfdmVyaWZpZWQiOiAiMSIsICJhY2NvdW50X3N0YXR1cyI6ICIwIiwgInVzZXJfbmFtZSI6ICJEaXZ5YUtoYXRyaSIsICJzaWdudXBfcXVlc3Rpb24iOiAzLCAidG9rZW5fbGltaXQiOiBudWxsLCAidG9rZW5fdHlwZSI6ICJhY2Nlc3MiLCAiZXhwIjogMTc4NTA1OTkzNiwgImV4cGlyeV90aW1lIjogMTc4NTA1OTkzNn3-jqs5TVJB-z8OqIX9A9hK7Vw6Q_r_ogHo5C06B6Y4gs-Za1KKPmmhlGgIf2jYZqqTVfolc0xcRB_DEr26mgAO",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_183d01ad0eab4e30917d07c51bd09dba",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """grVxIsIxa3Ktjo6TR43a2GGacLLIuHfkoCiTmwCHbbU=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
