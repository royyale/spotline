"""SQLAlchemy models for Spotline v1 (benefits layer).

Designed so `opportunities` (posted by partner orgs) and family `goals` can be added later:
users already hang off orgs, and nothing here assumes benefits are the only "tracked thing".
"""

import enum
import uuid
from datetime import UTC, date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(UTC)


def new_id() -> str:
    return str(uuid.uuid4())


class Base(DeclarativeBase):
    pass


class IdMixin:
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)


class CreatedMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# --- Enums -------------------------------------------------------------------


class OrgType(enum.StrEnum):
    shelter = "shelter"
    clinic = "clinic"
    plan = "plan"
    school = "school"
    other = "other"


class Language(enum.StrEnum):
    en = "en"
    es = "es"


class AgeBand(enum.StrEnum):
    """Youngest child's age band. Drives work-requirement rules; never store exact DOB."""

    under_6 = "under_6"
    six_to_13 = "6_13"
    fourteen_to_17 = "14_17"
    eighteen_plus = "18_plus"
    no_children = "none"


class Program(enum.StrEnum):
    SNAP = "SNAP"
    MEDICAID = "Medicaid"
    WIC = "WIC"
    TANF = "TANF"
    CCAP = "CCAP"


class BenefitStatus(enum.StrEnum):
    active = "active"
    renewing = "renewing"
    lapsed = "lapsed"
    unknown = "unknown"


class BenefitSource(enum.StrEnum):
    user = "user"
    letter = "letter"
    navigator = "navigator"


class ReminderKind(enum.StrEnum):
    t30 = "t30"
    t14 = "t14"
    t7 = "t7"
    t2 = "t2"


class Direction(enum.StrEnum):
    inbound = "in"
    outbound = "out"


class Activity(enum.StrEnum):
    work = "work"
    volunteer = "volunteer"
    training = "training"


class VerificationStatus(enum.StrEnum):
    pending = "pending"
    confirmed = "confirmed"
    denied = "denied"
    expired = "expired"


class HandoffStatus(enum.StrEnum):
    open = "open"
    claimed = "claimed"
    closed = "closed"


class OpportunityKind(enum.StrEnum):
    job = "job"
    training = "training"
    kids_program = "kids_program"
    housing = "housing"
    other = "other"


class NudgeResponse(enum.StrEnum):
    none = "none"
    yes = "yes"
    no = "no"


# --- Tables ------------------------------------------------------------------


class Org(IdMixin, CreatedMixin, Base):
    __tablename__ = "orgs"
    name: Mapped[str] = mapped_column(String(200))
    type: Mapped[OrgType] = mapped_column(Enum(OrgType))

    users: Mapped[list["User"]] = relationship(back_populates="org")
    navigators: Mapped[list["Navigator"]] = relationship(back_populates="org")


class User(IdMixin, CreatedMixin, Base):
    __tablename__ = "users"
    phone_encrypted: Mapped[str] = mapped_column(Text)
    phone_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    first_name: Mapped[str | None] = mapped_column(String(80))
    language: Mapped[Language] = mapped_column(Enum(Language), default=Language.en)
    consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    opted_out_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    youngest_child_age_band: Mapped[AgeBand | None] = mapped_column(Enum(AgeBand))
    org_id: Mapped[str | None] = mapped_column(ForeignKey("orgs.id"))
    # Conversation engine state (see app/engine). Kept here so one row = one phone.
    conversation_state: Mapped[str] = mapped_column(String(60), default="new")
    conversation_data: Mapped[dict] = mapped_column(JSON, default=dict)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    org: Mapped[Org | None] = relationship(back_populates="users")
    benefits: Mapped[list["Benefit"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    messages: Mapped[list["Message"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    documents: Mapped[list["Document"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    hours_entries: Mapped[list["HoursEntry"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    handoffs: Mapped[list["Handoff"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    goals: Mapped[list["Goal"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    nudges: Mapped[list["Nudge"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Benefit(IdMixin, CreatedMixin, Base):
    __tablename__ = "benefits"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    program: Mapped[Program] = mapped_column(Enum(Program))
    renewal_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[BenefitStatus] = mapped_column(Enum(BenefitStatus), default=BenefitStatus.active)
    source: Mapped[BenefitSource] = mapped_column(Enum(BenefitSource), default=BenefitSource.user)

    user: Mapped[User] = relationship(back_populates="benefits")
    reminders: Mapped[list["Reminder"]] = relationship(
        back_populates="benefit", cascade="all, delete-orphan"
    )


class Reminder(IdMixin, CreatedMixin, Base):
    __tablename__ = "reminders"
    benefit_id: Mapped[str] = mapped_column(
        ForeignKey("benefits.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[ReminderKind] = mapped_column(Enum(ReminderKind))
    send_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    benefit: Mapped[Benefit] = relationship(back_populates="reminders")


class Message(IdMixin, CreatedMixin, Base):
    __tablename__ = "messages"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    direction: Mapped[Direction] = mapped_column(Enum(Direction))
    body_redacted: Mapped[str] = mapped_column(Text, default="")
    media_ref: Mapped[str | None] = mapped_column(String(300))
    provider_sid: Mapped[str | None] = mapped_column(String(80))

    user: Mapped[User] = relationship(back_populates="messages")


class Document(IdMixin, CreatedMixin, Base):
    __tablename__ = "documents"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    storage_path: Mapped[str] = mapped_column(String(300))
    doc_type: Mapped[str | None] = mapped_column(String(40))
    extracted_json: Mapped[dict | None] = mapped_column(JSON)
    confidence: Mapped[float | None] = mapped_column(Float)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    saved: Mapped[bool] = mapped_column(Boolean, default=False)

    user: Mapped[User] = relationship(back_populates="documents")


class Site(IdMixin, CreatedMixin, Base):
    """A work or volunteer site that can confirm hours by text."""

    __tablename__ = "sites"
    name: Mapped[str] = mapped_column(String(200))
    address: Mapped[str | None] = mapped_column(String(300))  # site address, never a family's
    contact_phone_encrypted: Mapped[str | None] = mapped_column(Text)
    contact_phone_hash: Mapped[str | None] = mapped_column(String(64), index=True)
    accepts_verification: Mapped[bool] = mapped_column(Boolean, default=True)

    hours_entries: Mapped[list["HoursEntry"]] = relationship(back_populates="site")


class HoursEntry(IdMixin, CreatedMixin, Base):
    __tablename__ = "hours_entries"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    date: Mapped[date] = mapped_column(Date)
    hours: Mapped[float] = mapped_column(Float)
    activity: Mapped[Activity] = mapped_column(Enum(Activity))
    site_id: Mapped[str | None] = mapped_column(ForeignKey("sites.id"))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship(back_populates="hours_entries")
    site: Mapped[Site | None] = relationship(back_populates="hours_entries")
    verification: Mapped["Verification | None"] = relationship(
        back_populates="hours_entry", uselist=False, cascade="all, delete-orphan"
    )


class Verification(IdMixin, CreatedMixin, Base):
    __tablename__ = "verifications"
    hours_entry_id: Mapped[str] = mapped_column(
        ForeignKey("hours_entries.id", ondelete="CASCADE"), unique=True
    )
    site_contact_phone_hash: Mapped[str | None] = mapped_column(String(64), index=True)
    status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus), default=VerificationStatus.pending
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    pdf_path: Mapped[str | None] = mapped_column(String(300))

    hours_entry: Mapped[HoursEntry] = relationship(back_populates="verification")


class Navigator(IdMixin, CreatedMixin, Base):
    __tablename__ = "navigators"
    org_id: Mapped[str | None] = mapped_column(ForeignKey("orgs.id"))
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str | None] = mapped_column(String(200))
    role: Mapped[str | None] = mapped_column(String(80))

    org: Mapped[Org | None] = relationship(back_populates="navigators")
    handoffs: Mapped[list["Handoff"]] = relationship(back_populates="navigator")


class Handoff(IdMixin, CreatedMixin, Base):
    __tablename__ = "handoffs"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[HandoffStatus] = mapped_column(Enum(HandoffStatus), default=HandoffStatus.open)
    assigned_navigator_id: Mapped[str | None] = mapped_column(ForeignKey("navigators.id"))
    document_id: Mapped[str | None] = mapped_column(ForeignKey("documents.id"))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship(back_populates="handoffs")
    navigator: Mapped[Navigator | None] = relationship(back_populates="handoffs")
    document: Mapped[Document | None] = relationship()


Index("ix_handoffs_status_created", Handoff.status, Handoff.created_at)


# --- Layer 2: opportunities posted by partner orgs, family goals, nudges -----------------


class Opportunity(IdMixin, CreatedMixin, Base):
    """Posted by a partner org and approved by a navigator before it can be matched."""

    __tablename__ = "opportunities"
    org_id: Mapped[str | None] = mapped_column(ForeignKey("orgs.id"))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)  # one plain sentence, shown in the nudge
    kind: Mapped[OpportunityKind] = mapped_column(Enum(OpportunityKind))
    # Youngest-child bands this is for; empty list means any family.
    age_bands: Mapped[list] = mapped_column(JSON, default=list)
    languages: Mapped[list] = mapped_column(JSON, default=list)  # empty means any
    neighborhood: Mapped[str | None] = mapped_column(String(120))
    deadline: Mapped[date | None] = mapped_column(Date)
    how_to_apply: Mapped[str] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(String(300))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    active: Mapped[bool] = mapped_column(Boolean, default=True)

    org: Mapped[Org | None] = relationship()
    nudges: Mapped[list["Nudge"]] = relationship(back_populates="opportunity")


class Goal(IdMixin, CreatedMixin, Base):
    __tablename__ = "goals"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[OpportunityKind] = mapped_column(Enum(OpportunityKind))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship(back_populates="goals")


class Nudge(IdMixin, CreatedMixin, Base):
    __tablename__ = "nudges"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    opportunity_id: Mapped[str] = mapped_column(ForeignKey("opportunities.id"), index=True)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    response: Mapped[NudgeResponse] = mapped_column(Enum(NudgeResponse), default=NudgeResponse.none)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship(back_populates="nudges")
    opportunity: Mapped[Opportunity] = relationship(back_populates="nudges")
