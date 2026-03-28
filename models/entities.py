import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base


class Service(Base):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    environment: Mapped[str] = mapped_column(String(64), default="unknown")
    owner: Mapped[str | None] = mapped_column(String(255), nullable=True)
    data_sensitivity: Mapped[str] = mapped_column(String(32), default="medium")
    criticality: Mapped[str] = mapped_column(String(32), default="medium")
    raw_cbom: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    endpoints: Mapped[list["Endpoint"]] = relationship(back_populates="service", cascade="all, delete-orphan")
    libraries: Mapped[list["Library"]] = relationship(back_populates="service", cascade="all, delete-orphan")
    algorithms: Mapped[list["Algorithm"]] = relationship(back_populates="service", cascade="all, delete-orphan")
    keys_certs: Mapped[list["KeyCert"]] = relationship(back_populates="service", cascade="all, delete-orphan")
    findings: Mapped[list["Finding"]] = relationship(back_populates="service", cascade="all, delete-orphan")


class Endpoint(Base):
    __tablename__ = "endpoints"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id", ondelete="CASCADE"), index=True)
    uri: Mapped[str] = mapped_column(String(500))
    is_public: Mapped[bool] = mapped_column(Boolean, default=False)

    service: Mapped[Service] = relationship(back_populates="endpoints")
    protocols: Mapped[list["Protocol"]] = relationship(back_populates="endpoint", cascade="all, delete-orphan")


class Protocol(Base):
    __tablename__ = "protocols"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    endpoint_id: Mapped[int] = mapped_column(ForeignKey("endpoints.id", ondelete="CASCADE"), index=True)
    tls_version: Mapped[str] = mapped_column(String(32))
    cipher_suite: Mapped[str] = mapped_column(String(255))

    endpoint: Mapped[Endpoint] = relationship(back_populates="protocols")


class Library(Base):
    __tablename__ = "libraries"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    version: Mapped[str] = mapped_column(String(64))

    service: Mapped[Service] = relationship(back_populates="libraries")


class Algorithm(Base):
    __tablename__ = "algorithms"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(128))
    algorithm_type: Mapped[str] = mapped_column(String(64))
    purpose: Mapped[str] = mapped_column(String(128))

    service: Mapped[Service] = relationship(back_populates="algorithms")


class KeyCert(Base):
    __tablename__ = "keys_certs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id", ondelete="CASCADE"), index=True)
    key_algorithm: Mapped[str] = mapped_column(String(64))
    key_size: Mapped[int] = mapped_column(Integer)
    cert_expiry: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    issuer: Mapped[str | None] = mapped_column(String(255), nullable=True)
    storage: Mapped[str] = mapped_column(String(64), default="software")

    service: Mapped[Service] = relationship(back_populates="keys_certs")


class Finding(Base):
    __tablename__ = "findings"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    finding_id: Mapped[str] = mapped_column(String(64), default=lambda: str(uuid.uuid4()), unique=True, index=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id", ondelete="CASCADE"), index=True)
    severity: Mapped[str] = mapped_column(String(16), index=True)
    evidence: Mapped[dict] = mapped_column(JSONB)
    policy_reference: Mapped[str] = mapped_column(String(255))
    remediation: Mapped[str] = mapped_column(Text)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    priority_band: Mapped[str] = mapped_column(String(8), default="P4")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    service: Mapped[Service] = relationship(back_populates="findings")
