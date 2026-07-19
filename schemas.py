from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class FeeRecords(BaseModel):
    seat_member_id: int
    month: str
    fee_amount: float
    due_date_dt: Optional[Any]=None
    payment_status: str
    paid_on_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadFeeRecords(BaseModel):
    seat_member_id: int
    month: str
    fee_amount: float
    due_date_dt: Optional[Any]=None
    payment_status: str
    paid_on_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Notifications(BaseModel):
    seat_member_id: int
    message: str
    scheduled_date_dt: Any
    sent_status: str
    created_at_dt: Optional[Any]=None


class ReadNotifications(BaseModel):
    seat_member_id: int
    message: str
    scheduled_date_dt: Any
    sent_status: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class SeatMembers(BaseModel):
    seat_number: str
    name: str
    phone_number: str
    address: Optional[str]=None
    member_status: str
    created_at_dt: Optional[Any]=None


class ReadSeatMembers(BaseModel):
    seat_number: str
    name: str
    phone_number: str
    address: Optional[str]=None
    member_status: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostFeeRecords(BaseModel):
    seat_member_id: Union[int, float] = Field(...)
    month: str = Field(..., max_length=50)
    fee_amount: Any = Field(...)
    due_date_dt: Optional[str]=None
    payment_status: str = Field(..., max_length=20)
    paid_on_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutFeeRecordsId(BaseModel):
    id: str = Field(..., max_length=100)
    seat_member_id: Union[int, float] = Field(...)
    month: str = Field(..., max_length=50)
    fee_amount: Any = Field(...)
    due_date_dt: Optional[str]=None
    payment_status: str = Field(..., max_length=20)
    paid_on_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostNotifications(BaseModel):
    seat_member_id: int = Field(...)
    message: str = Field(..., max_length=100)
    scheduled_date_dt: str = Field(..., max_length=100)
    sent_status: str = Field(..., max_length=20)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutNotificationsId(BaseModel):
    id: str = Field(..., max_length=100)
    seat_member_id: int = Field(...)
    message: str = Field(..., max_length=100)
    scheduled_date_dt: str = Field(..., max_length=100)
    sent_status: str = Field(..., max_length=20)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostSeatMembers(BaseModel):
    seat_number: str = Field(..., max_length=50)
    name: str = Field(..., max_length=255)
    phone_number: str = Field(..., max_length=20)
    address: Optional[str]=None
    member_status: str = Field(..., max_length=20)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutSeatMembersId(BaseModel):
    id: str = Field(..., max_length=100)
    seat_number: str = Field(..., max_length=50)
    name: str = Field(..., max_length=255)
    phone_number: str = Field(..., max_length=20)
    address: Optional[str]=None
    member_status: str = Field(..., max_length=20)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetFeeRecordsIdQueryParams(BaseModel):
    """Query parameter validation for get_fee_records_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteFeeRecordsIdQueryParams(BaseModel):
    """Query parameter validation for delete_fee_records_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for get_notifications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteNotificationsIdQueryParams(BaseModel):
    """Query parameter validation for delete_notifications_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetSeatMembersIdQueryParams(BaseModel):
    """Query parameter validation for get_seat_members_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteSeatMembersIdQueryParams(BaseModel):
    """Query parameter validation for delete_seat_members_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
