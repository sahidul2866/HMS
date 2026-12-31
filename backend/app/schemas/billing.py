from datetime import datetime
from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import AliasChoices, AliasPath, BaseModel, Field, model_validator

from app.schemas.patient import PatientRead


class BillingServiceCreate(BaseModel):
    branch_id: UUID | None = None
    service_code: str = Field(min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=150)
    description: str | None = None
    unit_price: Decimal = Field(gt=0, le=Decimal("9999999999.99"), decimal_places=2)
    doctor_share_percentage: Decimal = Field(ge=0, le=100)
    max_discount_percentage: Decimal | None = Field(default=None, ge=0, le=100)
    max_discount_amount: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    discount_allowed: bool = True
    billing_type_id: UUID | None = None
    room_number: str | None = Field(default=None, max_length=60)


class BillingServiceRead(BillingServiceCreate):
    urgent_price: Decimal | None = None
    stat_price: Decimal | None = None
    normal_hours: int | None = None
    urgent_hours: int | None = None
    stat_hours: int | None = None
    unit_price: Decimal = Field(ge=0)
    id: UUID
    source_module: str | None = None
    source_entity_id: UUID | None = None
    billing_instruction: str | None = None
    discount_allowed: bool = True
    is_active: bool

    model_config = {"from_attributes": True}


class BillingServiceControlsUpdate(BaseModel):
    max_discount_percentage: Decimal | None = Field(default=None, ge=0, le=100)
    max_discount_amount: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    discount_allowed: bool | None = None
    doctor_share_percentage: Decimal = Field(ge=0, le=100)
    billing_type_id: UUID | None = None
    room_number: str | None = Field(default=None, max_length=60)
    is_active: bool | None = None


class ReferredDoctorCreate(BaseModel):
    referrer_type: str = Field(default='external_doctor', pattern='^(external_doctor|pharmacy|person|agent|organization|other)$')
    branch_id: UUID | None = None
    doctor_code: str = Field(min_length=2, max_length=50)
    full_name: str = Field(min_length=2, max_length=150)
    specialty: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=30)
    email: str | None = Field(default=None, max_length=255)


class ReferredDoctorRead(ReferredDoctorCreate):
    id: UUID
    is_active: bool

    model_config = {"from_attributes": True}


class BillingInvoiceItemCreate(BaseModel):
    priority: Literal["normal", "urgent", "stat"] = "normal"
    unit_price_override: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    override_reason: str | None = Field(default=None, min_length=3, max_length=500)
    bed_charge_date: date | None = None
    billing_service_id: UUID | None = None
    quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    discount_percentage: Decimal = Field(default=0, ge=0, le=100)
    # Flat Taka discount on this line; use either this or the percentage, not both.
    discount_amount: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    source_opd_visit_order_id: UUID | None = None
    source_label: str | None = Field(default=None, max_length=180)
    source_module: str | None = Field(default=None, max_length=40)
    source_item_type: str | None = Field(default=None, pattern="^(billing_service|medicine|investigation_setting)$")
    source_item_id: UUID | None = None
    source_record_type: str | None = Field(default=None, max_length=80)
    source_record_id: UUID | None = None
    # Final IPD bills carry an interim line forward at its frozen price and discount.
    carry_forward_item_id: UUID | None = None


class AdditionalReferral(BaseModel):
    position: Literal[2, 3]
    source: Literal["directory", "staff"]
    id: UUID


class AdditionalReferralRead(AdditionalReferral):
    name: str


class BillingInvoiceCreate(BaseModel):
    additional_referrals: list[AdditionalReferral] = Field(default_factory=list, max_length=2)
    referred_doctor_id: UUID | None = None
    request_id: UUID | None = None
    initial_payments: list["BillingPaymentCreate"] = Field(default_factory=list,max_length=6)
    branch_id: UUID | None = None
    patient_id: UUID
    source_opd_visit_id: UUID | None = None
    source_ipd_admission_id: UUID | None = None
    source_module: str | None = Field(default=None, max_length=40)
    billing_stage: str | None = Field(default=None, max_length=40)
    internal_referral_user_id: UUID | None = None
    discount_percentage: Decimal = Field(default=0, ge=0, le=100)
    # Flat Taka discount on the whole invoice; use either this or the percentage, not both.
    discount_amount: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    note: str | None = None
    billing_type_id: UUID | None = None
    discount_reason: str | None = Field(default=None, max_length=500)
    items: list[BillingInvoiceItemCreate] = Field(min_length=1)


class InvoicePrintRules(BaseModel):
    show_item_discounts: bool = True
    hospital_name: str | None = None
    hospital_address: str | None = None
    hospital_contact: str | None = None


class InvoicePrintSnapshot(BaseModel):
    # Never return the complete allocation, override or approval policy.
    rules: InvoicePrintRules | None = None


class BillingInvoiceItemRead(BaseModel):
    priority: str | None = None
    delivery_hours: int | None = None
    report_due_at: datetime | None = None
    service_code: str | None = Field(default=None, validation_alias=AliasChoices(
        "service_code", AliasPath("financial_snapshot", "service_code")
    ))
    financial_snapshot: InvoicePrintSnapshot | None = None
    net_amount: Decimal
    returnable_quantity: Decimal
    bed_charge_date: date | None = None
    billing_type_name: str | None = None
    billing_department: str | None = None
    id: UUID
    billing_service_id: UUID | None = None
    source_entity_id: UUID | None = None
    source_opd_visit_order_id: UUID | None = None
    source_label: str | None = None
    source_module: str | None = None
    billing_instruction: str | None = None
    service_name: str
    quantity: Decimal
    unit_price: Decimal
    discount_percentage: Decimal
    discount_amount: Decimal
    line_total: Decimal
    max_discount_percentage: Decimal | None = None
    max_discount_amount: Decimal | None = None
    room_number: str | None = None
    doctor_share_percentage: Decimal
    doctor_share_amount: Decimal

    model_config = {"from_attributes": True}


class BillingInvoiceRead(BaseModel):
    additional_referrals: list[AdditionalReferralRead] | None = None
    credited_amount: Decimal = Decimal("0")
    net_payable_amount: Decimal = Decimal("0")
    billed_by_user_id: UUID
    billed_by_name: str | None = None
    billing_type_id: UUID | None = None
    billing_type_name: str | None = None
    billing_department: str | None = None
    discount_reason: str | None = None
    id: UUID
    invoice_number: str
    patient_id: UUID
    source_opd_visit_id: UUID | None = None
    source_ipd_admission_id: UUID | None = None
    source_module: str | None = None
    billing_stage: str | None = None
    patient: PatientRead
    internal_referral_user_id: UUID | None = None
    referred_doctor_id: UUID | None = None
    referred_doctor_name: str | None = None
    status: str
    payment_status: str
    void_reason: str | None = None
    voided_at: datetime | None = None
    sub_total: Decimal
    item_discount_amount: Decimal
    discount_percentage: Decimal
    invoice_discount_amount: Decimal
    discount_amount: Decimal
    total_amount: Decimal
    paid_amount: Decimal
    refunded_amount: Decimal
    due_amount: Decimal
    overpaid_amount: Decimal = Decimal("0")
    total_in_words: str | None = None
    due_in_words: str | None = None
    referred_doctor_amount: Decimal
    note: str | None = None
    created_at: datetime
    items: list[BillingInvoiceItemRead]
    payments: list["BillingPaymentRead"] = []
    refunds: list["BillingRefundRead"] = []

    model_config = {"from_attributes": True}


class BillingInvoiceListItem(BaseModel):
    additional_referrals: list[AdditionalReferralRead] | None = None
    credited_amount: Decimal = Decimal("0")
    net_payable_amount: Decimal = Decimal("0")
    id: UUID
    invoice_number: str
    patient_id: UUID
    source_opd_visit_id: UUID | None = None
    source_ipd_admission_id: UUID | None = None
    source_module: str | None = None
    billing_stage: str | None = None
    patient: PatientRead
    internal_referral_user_id: UUID | None = None
    referred_doctor_id: UUID | None = None
    status: str
    payment_status: str
    paid_amount: Decimal
    refunded_amount: Decimal
    due_amount: Decimal
    total_amount: Decimal
    referred_doctor_name: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class BillingInvoiceStickerRead(BaseModel):
    invoice_id: UUID
    invoice_number: str
    invoice_item_id: UUID
    patient_id: UUID
    patient_number: str
    patient_name: str
    item_name: str
    source_module: str
    source_reference: str | None = None
    quantity: Decimal
    room_number: str | None = None
    token: str
    barcode_value: str
    created_at: datetime


class BillingInvoiceFilterParams(BaseModel):
    referral_name: str | None = None
    limit: int | None = None
    offset: int = 0
    q: str | None = None
    internal_referral_user_id: UUID | None = None
    status: str | None = None
    payment_status: str | None = None
    source_module: str | None = None
    date_from: date | None = None
    date_to: date | None = None


class BillingSummaryRead(BaseModel):
    posted_invoice_count: int
    void_invoice_count: int
    gross_amount: Decimal
    discount_amount: Decimal
    net_amount: Decimal
    referred_doctor_amount: Decimal


class BillingReferralSummaryRead(BaseModel):
    internal_referral_user_id: UUID | None = None
    referred_doctor_name: str
    invoice_count: int
    net_amount: Decimal
    referred_doctor_amount: Decimal


class BillingInvoiceCancelRequest(BaseModel):
    request_key: str | None = Field(default=None, min_length=8, max_length=100)
    payment_method: str = Field(default='cash', pattern='^(cash|card|mobile_banking|bank_transfer)$')
    reason: str = Field(min_length=3, max_length=500)


class BillingInvoiceVoidRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


class BillingPaymentCreate(BaseModel):
    advance_payment_id: UUID | None = None
    advance: bool = False
    request_key: str | None = Field(default=None, min_length=8, max_length=100)
    @model_validator(mode="before")
    @classmethod
    def default_unconfirmed(cls,data):
        if isinstance(data,dict) and 'status' not in data and data.get('payment_method') in {'cheque','bangla_qr'}:
            data={**data,'status':'pending'}
        return data
    model_config = {"str_strip_whitespace": True}
    request_id: UUID | None = None
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    payment_method: str = Field(pattern="^(cash|card|mobile_banking|bangla_qr|bank_transfer|cheque|patient_advance)$")
    payment_provider: str | None = Field(default=None,max_length=30)
    reference_number: str | None = Field(default=None,max_length=80)
    status: str = Field(default="settled",pattern="^(settled|pending)$")
    cash_received: Decimal | None = Field(default=None,ge=0,max_digits=12,decimal_places=2)
    bank_account_id: UUID | None = None
    bank_name: str | None = Field(default=None,max_length=100)
    cheque_date: date | None = None
    transfer_date: date | None = None
    note: str | None = Field(default=None,max_length=500)
    received_at: datetime | None = None


class BillingPaymentBatch(BaseModel):
    request_id: UUID
    payments: list[BillingPaymentCreate] = Field(min_length=1,max_length=6)


class BillingPaymentStatusUpdate(BaseModel):
    status: str = Field(pattern="^(settled|failed)$")
    reason: str = Field(min_length=3,max_length=500)


class BillingPaymentRead(BaseModel):
    status: str = "settled"
    payment_details: dict | None = None
    settled_at: datetime | None = None
    id: UUID
    invoice_id: UUID
    patient_id: UUID
    receipt_number: str
    payment_method: str
    payment_provider: str | None = None
    reference_number: str | None = None
    amount: Decimal
    amount_in_words: str | None = None
    note: str | None = None
    received_at: datetime
    collected_by_user_id: UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class BillingRefundCreate(BaseModel):
    request_key: str | None = Field(default=None, min_length=8, max_length=100)
    model_config = {"str_strip_whitespace": True}
    payment_method: str = Field(default="cash", pattern="^(cash|card|mobile_banking|bank_transfer)$")
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    payment_id: UUID | None = None
    reason: str = Field(min_length=3, max_length=500)
    refunded_at: datetime | None = None


class BillingReturnItemCreate(BaseModel):
    invoice_item_id: UUID
    quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class BillingReturnCreate(BaseModel):
    request_key: str | None = Field(default=None, min_length=8, max_length=100)
    model_config = {"str_strip_whitespace": True}
    payment_method: str = Field(default="cash", pattern="^(cash|card|mobile_banking|bank_transfer)$")
    items: list[BillingReturnItemCreate] = Field(min_length=1)
    payment_id: UUID | None = None
    reason: str = Field(min_length=3, max_length=500)
    refunded_at: datetime | None = None


class BillingRefundRead(BaseModel):
    credit_amount: Decimal = Decimal("0")
    refunded_by_name: str | None = None
    payment_method: str = "cash"
    id: UUID
    invoice_id: UUID
    payment_id: UUID | None = None
    patient_id: UUID
    refund_number: str
    amount: Decimal
    refund_type: str = "refund"
    return_items: list[dict] | None = None
    reason: str
    refunded_at: datetime
    refunded_by_user_id: UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class BillingInvoicePreview(BaseModel):
    sub_total: Decimal
    item_discount_amount: Decimal
    discount_percentage: Decimal
    invoice_discount_amount: Decimal
    discount_amount: Decimal
    total_amount: Decimal
    referred_doctor_amount: Decimal


class BillingInvoicePreviewRequest(BaseModel):
    source_opd_visit_id: UUID | None = None
    internal_referral_user_id: UUID | None = None
    referred_doctor_id: UUID | None = None
    discount_percentage: Decimal = Field(default=0, ge=0, le=100)
    discount_amount: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    billing_type_id: UUID | None = None
    discount_reason: str | None = Field(default=None, max_length=500)
    items: list[BillingInvoiceItemCreate] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_items(self) -> "BillingInvoicePreviewRequest":
        if not self.items:
            raise ValueError("At least one billing item is required")
        return self


class BillingDraftItemRead(BaseModel):
    bed_charge_date: date | None = None
    source_label: str
    source_module: str
    source_item_type: str | None = None
    source_item_id: UUID | None = None
    billing_service_id: UUID | None = None
    billing_service_name: str | None = None
    unit_price: Decimal | None = None
    catalog_code: str | None = None
    quantity: Decimal
    discount_percentage: Decimal = Decimal("0")
    source_opd_visit_order_id: UUID | None = None
    source_record_type: str | None = None
    source_record_id: UUID | None = None
    carry_forward_item_id: UUID | None = None
    warning: str | None = None


class BillingDraftRead(BaseModel):
    patient_id: UUID
    patient_name: str
    patient_number: str | None = None
    source_module: str
    billing_stage: str
    source_opd_visit_id: UUID | None = None
    source_ipd_admission_id: UUID | None = None
    internal_referral_user_id: UUID | None = None
    note: str | None = None
    message: str | None = None
    prior_invoice_count: int = 0
    prior_billed_amount: Decimal = Decimal("0")
    prior_paid_amount: Decimal = Decimal("0")
    prior_due_amount: Decimal = Decimal("0")
    source_reference: str | None = None
    doctor_name: str | None = None
    visit_date: date | None = None
    items: list[BillingDraftItemRead]


class PrescriptionPatientMatch(BaseModel):
    patient_number: str
    patient_name: str


class PrescriptionPatientChoices(BaseModel):
    patients: list[PrescriptionPatientMatch]


class BillingSettingsRead(BaseModel):
    max_item_discount_percentage: Decimal
    max_item_discount_amount: Decimal | None = None
    max_invoice_discount_percentage: Decimal
    max_invoice_discount_amount: Decimal | None = None
    default_referral_percentage: Decimal

    model_config = {"from_attributes": True}


class BillingSettingsUpdate(BaseModel):
    max_item_discount_percentage: Decimal = Field(ge=0, le=100)
    max_item_discount_amount: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    max_invoice_discount_percentage: Decimal = Field(ge=0, le=100)
    max_invoice_discount_amount: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    default_referral_percentage: Decimal = Field(ge=0, le=100)


class BillingItemLinkRead(BaseModel):
    id: UUID
    invoice_item_id: UUID
    branch_id: UUID | None = None
    source_module: str
    source_entity_type: str
    source_entity_id: UUID
    meta: dict | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


BillingInvoiceRead.model_rebuild()


class BillingTypeCreate(BaseModel):
    model_config = {"str_strip_whitespace": True}
    code: str = Field(min_length=2, max_length=40, pattern=r'^[A-Za-z0-9_-]+$')
    name: str = Field(min_length=2, max_length=120)
    department: str = Field(min_length=2, max_length=120)


class BillingInvoiceAmend(BaseModel):
    model_config = {"str_strip_whitespace": True}
    reason: str = Field(min_length=3, max_length=500)
    note: str | None = Field(default=None, max_length=2000)
    billing_type_id: UUID | None = None
    discount_percentage: Decimal | None = Field(default=None, ge=0, le=100)
    discount_amount: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)


class BillingHandoverCreate(BaseModel):
    model_config = {"str_strip_whitespace": True}
    receiver_id: UUID
    declared_amount: Decimal = Field(ge=0)
    note: str = Field(min_length=3, max_length=1000)


class BillingHandoverAccept(BaseModel):
    model_config = {"str_strip_whitespace": True}
    note: str = Field(min_length=3, max_length=1000)

BillingInvoiceCreate.model_rebuild()
