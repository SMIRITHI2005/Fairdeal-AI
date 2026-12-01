"""SQLAlchemy ORM models mapping directly to the inspected dealership CSV dataset."""

from __future__ import annotations

from sqlalchemy import Boolean, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Store(Base):
    __tablename__ = "stores"

    store_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    store_name: Mapped[str] = mapped_column(String(120), nullable=False)
    region: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(10), nullable=False)
    dealership_type: Mapped[str] = mapped_column(String(60), nullable=False)
    store_size: Mapped[str] = mapped_column(String(20), nullable=False)
    opening_date: Mapped[str] = mapped_column(String(10), nullable=False)
    monthly_transaction_capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    active_status: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    advisors: Mapped[list["Advisor"]] = relationship(back_populates="store")
    transactions: Mapped[list["Transaction"]] = relationship(back_populates="store")


class Advisor(Base):
    __tablename__ = "advisors"

    advisor_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    advisor_name: Mapped[str] = mapped_column(String(120), nullable=False)
    store_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("stores.store_id"), nullable=False, index=True
    )
    region: Mapped[str] = mapped_column(String(40), nullable=False)
    experience_years: Mapped[int] = mapped_column(Integer, nullable=False)
    joining_date: Mapped[str] = mapped_column(String(10), nullable=False)
    employment_status: Mapped[str] = mapped_column(String(30), nullable=False)
    advisor_role: Mapped[str] = mapped_column(String(60), nullable=False)
    assigned_department: Mapped[str] = mapped_column(String(60), nullable=False)
    training_completed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    compliance_training_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    performance_period: Mapped[str] = mapped_column(String(40), nullable=False)

    store: Mapped["Store"] = relationship(back_populates="advisors")
    transactions: Mapped[list["Transaction"]] = relationship(back_populates="advisor")


class Customer(Base):
    __tablename__ = "customers"

    customer_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    customer_segment: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    customer_type: Mapped[str] = mapped_column(String(30), nullable=False)
    customer_relationship_duration: Mapped[int] = mapped_column(Integer, nullable=False)
    first_time_buyer: Mapped[bool] = mapped_column(Boolean, nullable=False)
    returning_customer: Mapped[bool] = mapped_column(Boolean, nullable=False)
    customer_region: Mapped[str] = mapped_column(String(40), nullable=False)

    transactions: Mapped[list["Transaction"]] = relationship(back_populates="customer")


class DealershipPolicy(Base):
    __tablename__ = "dealership_policies"

    policy_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    policy_name: Mapped[str] = mapped_column(String(160), nullable=False)
    policy_category: Mapped[str] = mapped_column(String(80), nullable=False)
    store_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("stores.store_id"), nullable=False, index=True
    )
    product_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    effective_from: Mapped[str] = mapped_column(String(10), nullable=False)
    effective_to: Mapped[str] = mapped_column(String(10), nullable=False)
    policy_version: Mapped[str] = mapped_column(String(20), nullable=False)
    minimum_price: Mapped[float] = mapped_column(Float, nullable=False)
    maximum_price: Mapped[float] = mapped_column(Float, nullable=False)
    approved_price_range: Mapped[str] = mapped_column(String(40), nullable=False)
    approval_required: Mapped[bool] = mapped_column(Boolean, nullable=False)
    approval_threshold: Mapped[float] = mapped_column(Float, nullable=False)
    consent_required: Mapped[bool] = mapped_column(Boolean, nullable=False)
    disclosure_required: Mapped[bool] = mapped_column(Boolean, nullable=False)
    eligibility_rule: Mapped[str] = mapped_column(Text, nullable=False)
    cancellation_rule: Mapped[str] = mapped_column(Text, nullable=False)
    policy_status: Mapped[str] = mapped_column(String(30), nullable=False)

    __table_args__ = (
        Index("ix_policy_lookup", "store_id", "product_type", "effective_from", "effective_to"),
    )


class Transaction(Base):
    __tablename__ = "transactions"

    transaction_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    customer_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("customers.customer_id"), nullable=False, index=True
    )
    transaction_date: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    transaction_time: Mapped[str] = mapped_column(String(8), nullable=False)
    store_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("stores.store_id"), nullable=False, index=True
    )
    advisor_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("advisors.advisor_id"), nullable=False, index=True
    )
    vehicle_id: Mapped[str] = mapped_column(String(20), nullable=False)
    vehicle_make: Mapped[str] = mapped_column(String(50), nullable=False)
    vehicle_model: Mapped[str] = mapped_column(String(60), nullable=False)
    vehicle_year: Mapped[int] = mapped_column(Integer, nullable=False)
    vehicle_category: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    vehicle_condition: Mapped[str] = mapped_column(String(30), nullable=False)
    vehicle_price: Mapped[float] = mapped_column(Float, nullable=False)
    down_payment: Mapped[float] = mapped_column(Float, nullable=False)
    financing_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    loan_amount: Mapped[float] = mapped_column(Float, nullable=False)
    loan_term_months: Mapped[int] = mapped_column(Integer, nullable=False)
    interest_rate: Mapped[float] = mapped_column(Float, nullable=False)
    transaction_status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(10), nullable=False)
    region: Mapped[str] = mapped_column(String(40), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False)

    store: Mapped["Store"] = relationship(back_populates="transactions")
    advisor: Mapped["Advisor"] = relationship(back_populates="transactions")
    customer: Mapped["Customer"] = relationship(back_populates="transactions")
    products: Mapped[list["TransactionProduct"]] = relationship(back_populates="transaction")


class TransactionProduct(Base):
    __tablename__ = "transaction_products"

    transaction_product_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    transaction_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("transactions.transaction_id"), nullable=False, index=True
    )
    product_id: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    product_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    product_category: Mapped[str] = mapped_column(String(60), nullable=False)
    product_offered: Mapped[bool] = mapped_column(Boolean, nullable=False)
    offer_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    product_status: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    product_purchased: Mapped[bool] = mapped_column(Boolean, nullable=False)
    product_declined: Mapped[bool] = mapped_column(Boolean, nullable=False)
    product_not_offered: Mapped[bool] = mapped_column(Boolean, nullable=False)
    eligibility_status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    eligibility_reason: Mapped[str] = mapped_column(Text, nullable=False)
    product_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    approved_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    base_product_cost: Mapped[float] = mapped_column(Float, nullable=False)
    coverage_level: Mapped[str] = mapped_column(String(30), nullable=False)
    coverage_term_months: Mapped[int] = mapped_column(Integer, nullable=False)
    product_provider: Mapped[str] = mapped_column(String(80), nullable=False)
    cancellation_status: Mapped[str] = mapped_column(String(30), nullable=False)
    cancellation_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    refund_amount: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    transaction: Mapped["Transaction"] = relationship(back_populates="products")
    consent_disclosure: Mapped["ConsentDisclosure | None"] = relationship(
        back_populates="transaction_product", uselist=False
    )
    exception_approvals: Mapped[list["ExceptionApproval"]] = relationship(
        back_populates="transaction_product"
    )


class ConsentDisclosure(Base):
    __tablename__ = "consent_disclosures"

    consent_record_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    transaction_product_id: Mapped[str] = mapped_column(
        String(20),
        ForeignKey("transaction_products.transaction_product_id"),
        nullable=False,
        index=True,
    )
    consent_status: Mapped[str] = mapped_column(String(30), nullable=False)
    consent_timestamp: Mapped[str | None] = mapped_column(String(30), nullable=True)
    consent_method: Mapped[str] = mapped_column(String(40), nullable=False)
    disclosure_status: Mapped[str] = mapped_column(String(30), nullable=False)
    disclosure_timestamp: Mapped[str | None] = mapped_column(String(30), nullable=True)
    disclosure_method: Mapped[str] = mapped_column(String(40), nullable=False)
    customer_decision: Mapped[str] = mapped_column(String(30), nullable=False)
    document_reference: Mapped[str | None] = mapped_column(String(40), nullable=True)
    digital_signature_status: Mapped[str] = mapped_column(String(30), nullable=False)
    documentation_status: Mapped[str] = mapped_column(String(30), nullable=False)

    transaction_product: Mapped["TransactionProduct"] = relationship(
        back_populates="consent_disclosure"
    )


class ExceptionApproval(Base):
    __tablename__ = "exception_approvals"

    exception_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    transaction_product_id: Mapped[str] = mapped_column(
        String(20),
        ForeignKey("transaction_products.transaction_product_id"),
        nullable=False,
        index=True,
    )
    exception_type: Mapped[str] = mapped_column(String(60), nullable=False)
    requested_price: Mapped[float] = mapped_column(Float, nullable=False)
    approved_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    requested_by: Mapped[str] = mapped_column(
        String(20), ForeignKey("advisors.advisor_id"), nullable=False, index=True
    )
    approved_by: Mapped[str | None] = mapped_column(String(20), nullable=True)
    approval_status: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    request_timestamp: Mapped[str] = mapped_column(String(30), nullable=False)
    approval_timestamp: Mapped[str | None] = mapped_column(String(30), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    exception_comments: Mapped[str] = mapped_column(Text, nullable=False)

    transaction_product: Mapped["TransactionProduct"] = relationship(
        back_populates="exception_approvals"
    )


class AdvisorMonthlyPerformance(Base):
    __tablename__ = "advisor_monthly_performance"

    performance_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    advisor_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("advisors.advisor_id"), nullable=False, index=True
    )
    store_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("stores.store_id"), nullable=False, index=True
    )
    performance_month: Mapped[str] = mapped_column(String(7), nullable=False, index=True)
    total_transactions: Mapped[int] = mapped_column(Integer, nullable=False)
    eligible_transactions: Mapped[int] = mapped_column(Integer, nullable=False)
    products_offered: Mapped[int] = mapped_column(Integer, nullable=False)
    products_purchased: Mapped[int] = mapped_column(Integer, nullable=False)
    total_product_revenue: Mapped[float] = mapped_column(Float, nullable=False)
    average_product_price: Mapped[float] = mapped_column(Float, nullable=False)
    gap_offer_rate: Mapped[float] = mapped_column(Float, nullable=False)
    gap_purchase_rate: Mapped[float] = mapped_column(Float, nullable=False)
    warranty_offer_rate: Mapped[float] = mapped_column(Float, nullable=False)
    warranty_purchase_rate: Mapped[float] = mapped_column(Float, nullable=False)
