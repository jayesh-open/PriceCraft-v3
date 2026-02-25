from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

# ── Auth ──
class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str
    role: str = "sales_rep"

class LoginRequest(BaseModel):
    email: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict

class UserOut(BaseModel):
    id: str
    name: str
    email: str
    role: str
    avatar: str = ""

class RoleUpdate(BaseModel):
    role: str

# ── Dynamic Roles (Enhancement 1) ──
class PermissionSet(BaseModel):
    view: Any = False       # bool or "all"/"own"/"assigned"/"team"
    create: bool = False
    edit: Any = False
    delete: bool = False
    approve: bool = False
    assign: bool = False
    manage_roles: bool = False
    customize: bool = False

class RoleCreate(BaseModel):
    name: str
    label: str
    description: str = ""
    permissions: Dict[str, Dict[str, Any]] = {}

class RoleUpdateBody(BaseModel):
    label: Optional[str] = None
    description: Optional[str] = None
    permissions: Optional[Dict[str, Dict[str, Any]]] = None

# ── Dynamic Pricing (Enhancement 2) ──
class LineItem(BaseModel):
    id: str
    label: str
    category: str = "one_time"          # one_time | recurring
    frequency: str = "one_time"          # one_time | monthly | quarterly | annual
    floor: float = 0
    cap: float = 0
    unit: str = "flat"                   # flat | per_bank | per_day | per_invoice | per_user | per_transaction
    unitLabel: str = ""
    isActive: bool = True
    includedInBase: int = 0              # units included free in base plan
    approvalRole: str = "admin"          # which role approves this component
    sortOrder: int = 0

class TierConfig(BaseModel):
    minInvoices: int = 0
    label: str = ""
    includedInvoices: int = 0
    includedUsers: int = 0
    baseFeeFloor: float = 0
    baseFeeCap: float = 0

class ErpPrice(BaseModel):
    floor: float = 0
    cap: float = 0

class PricingConfigUpdate(BaseModel):
    lineItems: List[LineItem] = []
    tiers: List[TierConfig] = []
    erpPricing: Dict[str, ErpPrice] = {}
    paymentOptions: List[str] = ["monthly", "quarterly", "annual"]
    defaultPaymentFrequency: str = "monthly"
    annualDiscountPct: float = 10

class LineItemCreate(BaseModel):
    id: str
    label: str
    category: str = "one_time"
    frequency: str = "one_time"
    floor: float = 0
    cap: float = 0
    unit: str = "flat"
    unitLabel: str = ""
    includedInBase: int = 0
    approvalRole: str = "admin"

# ── Approval Rules (Enhancement 3) ──
class ComponentApproval(BaseModel):
    approverRole: str
    required: bool = True

class ApprovalRulesUpdate(BaseModel):
    autoApproveAboveFloor: bool = True
    requireApprovalBelowFloor: bool = True
    maxDiscountPct: float = 0
    checkFirstYearACV: bool = True
    checkRecurringACV: bool = True
    firstYearACVFloor: Optional[float] = None
    recurringACVFloor: Optional[float] = None
    componentApprovals: Dict[str, ComponentApproval] = {}
    approvalChain: List[str] = ["sales_lead", "admin"]
    parallelApprovals: bool = False

# ── Quotes (updated) ──
class CustomPricing(BaseModel):
    """Dynamic — keys match lineItem IDs from pricing config."""
    class Config:
        extra = "allow"

class QuoteCreate(BaseModel):
    clientName: str
    product: str
    numBanks: int = 0
    erp: str = "NA"
    erpIntegrationType: str = "NA"
    erpCustomDays: int = 0
    initialSetup: str = "No"
    setupDays: int = 0
    monthlyInvoices: int = 0
    numUsers: int = 0
    monthlyTransactions: int = 0
    paymentFrequency: str = "monthly"
    assignedEngineering: Optional[str] = None
    customPricing: Optional[Dict[str, float]] = None
    leadId: Optional[str] = None

class QuoteUpdate(QuoteCreate):
    pass

class ApprovalAction(BaseModel):
    notes: Optional[str] = ""
    component: Optional[str] = None   # for component-level approval

class RejectAction(BaseModel):
    reason: str

# ── Leads (Enhancement 4) ──
class LeadCreate(BaseModel):
    companyName: str
    contactName: str
    email: str = ""
    phone: str = ""
    source: str = "manual"
    productInterest: str = ""
    notes: str = ""
    assignedTo: Optional[str] = None

class LeadUpdate(BaseModel):
    companyName: Optional[str] = None
    contactName: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    status: Optional[str] = None
    productInterest: Optional[str] = None
    notes: Optional[str] = None
    assignedTo: Optional[str] = None

class LeadIntegrationConfig(BaseModel):
    type: str           # unbounce | google_sheets | generic | db_connect
    enabled: bool = True
    fieldMapping: Dict[str, str] = {}
    defaultAssignee: Optional[str] = None
    defaultProduct: str = ""

# ── Workflows (Enhancement 5) ──
class WorkflowStep(BaseModel):
    order: int
    action: str          # create_project | create_milestone | create_task | notify
    name: str
    assignRole: str = ""
    dueDaysFromTrigger: int = 0
    durationDays: int = 14
    milestone: Optional[str] = None
    priority: str = "medium"

class WorkflowCreate(BaseModel):
    name: str
    trigger: str = "quote_approved"
    product: str = ""
    isDefault: bool = False
    steps: List[WorkflowStep] = []

class WorkflowUpdate(BaseModel):
    name: Optional[str] = None
    steps: Optional[List[WorkflowStep]] = None
    isDefault: Optional[bool] = None

# ── Projects (unchanged + auto-create support) ──
class MilestoneCreate(BaseModel):
    name: str
    startDate: str
    endDate: str
    status: str = "todo"
    assignee: Optional[str] = None

class MilestoneUpdate(BaseModel):
    name: Optional[str] = None
    startDate: Optional[str] = None
    endDate: Optional[str] = None
    status: Optional[str] = None
    assignee: Optional[str] = None

class TaskCreate(BaseModel):
    title: str
    milestoneId: str
    assignee: Optional[str] = None
    priority: str = "medium"
    dueDate: Optional[str] = None

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    status: Optional[str] = None
    assignee: Optional[str] = None
    priority: Optional[str] = None
    dueDate: Optional[str] = None

class ProjectCreate(BaseModel):
    name: str
    clientName: str
    quoteId: Optional[str] = None
    startDate: str
    endDate: str
    milestones: List[MilestoneCreate] = []

# ── Dashboard (Enhancement 6) ──
class DashboardWidgetConfig(BaseModel):
    id: str
    position: int = 0
    size: str = "medium"    # small | medium | large
    visible: bool = True

class DashboardConfigUpdate(BaseModel):
    widgets: List[DashboardWidgetConfig] = []
