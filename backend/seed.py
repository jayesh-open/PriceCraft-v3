"""
PriceCraft v3 Database Seeder
Seeds: roles, users, pricing_config (dynamic lineItems), approval_rules (component approvals),
       quotes, projects, leads, workflow_templates, lead_integrations
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
import os, secrets

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
MONGO = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DB = os.getenv("DB_NAME", "pricecraft")

async def seed():
    client = AsyncIOMotorClient(MONGO)
    db = client[DB]

    # Clear all
    for col in ["users","roles","quotes","pricing_config","approval_rules","projects","audit_log","leads","workflow_templates","lead_integrations","dashboard_configs"]:
        await db[col].drop()
    print("Cleared all collections")

    # ── ROLES ──
    roles = [
        {"name":"admin","label":"Administrator","description":"Full access to everything","is_system":True,
         "permissions":{"quotes":{"view":"all","create":True,"edit":True,"approve":True,"delete":True},"projects":{"view":"all","create":True,"edit":True,"assign":True,"delete":True},"pricing_config":{"view":True,"edit":True},"approval_rules":{"view":True,"edit":True},"users":{"view":True,"manage_roles":True},"audit_log":{"view":True},"leads":{"view":"all","create":True,"edit":True},"dashboards":{"view":True,"customize":True},"workflows":{"view":True,"edit":True},"roles":{"view":True,"create":True,"edit":True,"delete":True}}},
        {"name":"sales_lead","label":"Sales Lead","description":"Manages sales team, approves quotes","is_system":True,
         "permissions":{"quotes":{"view":"all","create":True,"edit":True,"approve":True,"delete":False},"projects":{"view":"all","create":True,"edit":True,"assign":False,"delete":False},"pricing_config":{"view":True,"edit":False},"approval_rules":{"view":True,"edit":False},"users":{"view":True,"manage_roles":False},"audit_log":{"view":True},"leads":{"view":"all","create":True,"edit":True},"dashboards":{"view":True,"customize":True},"workflows":{"view":True,"edit":False}}},
        {"name":"sales_rep","label":"Sales Representative","description":"Creates and manages own quotes","is_system":True,
         "permissions":{"quotes":{"view":"own","create":True,"edit":"own","approve":False,"delete":False},"projects":{"view":"own","create":False,"edit":False,"assign":False},"pricing_config":{"view":True,"edit":False},"approval_rules":{"view":False},"users":{"view":True},"audit_log":{"view":False},"leads":{"view":"assigned","create":True,"edit":"assigned"},"dashboards":{"view":True,"customize":True},"workflows":{"view":False}}},
        {"name":"engineering","label":"Engineering","description":"Works on assigned projects","is_system":True,
         "permissions":{"quotes":{"view":"assigned","create":False,"edit":False,"approve":False},"projects":{"view":"assigned","create":False,"edit":"assigned","assign":False},"pricing_config":{"view":False},"users":{"view":True},"audit_log":{"view":False},"leads":{"view":False},"dashboards":{"view":True,"customize":True}}},
        {"name":"finance","label":"Finance","description":"Views pricing and revenue data","is_system":True,
         "permissions":{"quotes":{"view":"all","create":False,"edit":False,"approve":True},"projects":{"view":"all","create":False},"pricing_config":{"view":True,"edit":False},"approval_rules":{"view":True},"users":{"view":True},"audit_log":{"view":True},"leads":{"view":"all"},"dashboards":{"view":True,"customize":True}}},
        {"name":"viewer","label":"Viewer","description":"Read-only access","is_system":True,
         "permissions":{"quotes":{"view":"all"},"projects":{"view":"all"},"pricing_config":{"view":True},"users":{"view":True},"dashboards":{"view":True}}},
        {"name":"implementation_manager","label":"Implementation Manager","description":"Manages implementation projects and assigns team","is_system":False,
         "permissions":{"quotes":{"view":"assigned","create":False},"projects":{"view":"all","create":True,"edit":True,"assign":True},"pricing_config":{"view":True},"users":{"view":True},"leads":{"view":"assigned"},"dashboards":{"view":True,"customize":True},"workflows":{"view":True}}},
    ]
    for r in roles:
        r["created_at"] = datetime.now(timezone.utc)
        r["created_by"] = "seed"
    await db.roles.insert_many(roles)
    print(f"Seeded {len(roles)} roles")

    # ── USERS ──
    users = [
        {"name":"Rajesh Kumar","email":"rajesh@company.com","role":"admin","avatar":"RK"},
        {"name":"Priya Sharma","email":"priya@company.com","role":"sales_lead","avatar":"PS"},
        {"name":"Amit Patel","email":"amit@company.com","role":"sales_rep","avatar":"AP"},
        {"name":"Sneha Reddy","email":"sneha@company.com","role":"sales_rep","avatar":"SR"},
        {"name":"Vikram Singh","email":"vikram@company.com","role":"engineering","avatar":"VS"},
        {"name":"Neha Gupta","email":"neha@company.com","role":"engineering","avatar":"NG"},
        {"name":"Arjun Mehta","email":"arjun@company.com","role":"finance","avatar":"AM"},
        {"name":"Kavita Joshi","email":"kavita@company.com","role":"viewer","avatar":"KJ"},
        {"name":"Deepak Nair","email":"deepak@company.com","role":"implementation_manager","avatar":"DN"},
    ]
    for u in users:
        u["password_hash"] = pwd.hash("demo123")
        u["created_at"] = datetime.now(timezone.utc)
    result = await db.users.insert_many(users)
    uid = {u["email"].split("@")[0]: str(result.inserted_ids[i]) for i, u in enumerate(users)}
    print(f"Seeded {len(users)} users (password: demo123)")

    # ── PRODUCTS ──
    PRODUCTS = ["Accounts Payable Platform", "Connected Banking Platform", "Connected Banking API", "Payment Gateway", "Treasury Management"]

    # ── PRICING CONFIGS (dynamic lineItems) ──
    for product in PRODUCTS:
        pc = {
            "product": product,
            "lineItems": [
                {"id":"bank_connection","label":"Bank Connection","category":"one_time","frequency":"one_time","floor":10000,"cap":25000,"unit":"per_bank","unitLabel":"Per Bank","isActive":True,"includedInBase":0,"approvalRole":"admin","sortOrder":1},
                {"id":"implementation_mandays","label":"Implementation Mandays","category":"one_time","frequency":"one_time","floor":15000,"cap":25000,"unit":"per_day","unitLabel":"Per Manday","isActive":True,"includedInBase":0,"approvalRole":"engineering","sortOrder":2},
                {"id":"base_platform_fee","label":"Base Platform Fee","category":"recurring","frequency":"monthly","floor":25000,"cap":100000,"unit":"flat","unitLabel":"Monthly","isActive":True,"includedInBase":0,"approvalRole":"sales_lead","sortOrder":3},
                {"id":"invoice_processing","label":"Invoice Processing","category":"recurring","frequency":"monthly","floor":100,"cap":200,"unit":"per_invoice","unitLabel":"Per Invoice","isActive":True,"includedInBase":100,"approvalRole":"sales_lead","sortOrder":4},
                {"id":"additional_users","label":"Additional Users","category":"recurring","frequency":"monthly","floor":1500,"cap":3000,"unit":"per_user","unitLabel":"Per User","isActive":True,"includedInBase":3,"approvalRole":"sales_lead","sortOrder":5},
                {"id":"transaction_fee","label":"Transaction Fee","category":"recurring","frequency":"monthly","floor":1,"cap":3,"unit":"per_transaction","unitLabel":"Per Transaction","isActive":True,"includedInBase":0,"approvalRole":"finance","sortOrder":6},
            ],
            "tiers": [
                {"minInvoices":0,"label":"Starter","includedInvoices":100,"includedUsers":3,"baseFeeFloor":25000,"baseFeeCap":25000},
                {"minInvoices":101,"label":"Growth","includedInvoices":200,"includedUsers":5,"baseFeeFloor":30000,"baseFeeCap":40000},
                {"minInvoices":501,"label":"Enterprise","includedInvoices":500,"includedUsers":10,"baseFeeFloor":50000,"baseFeeCap":75000},
            ],
            "erpPricing": {"NA":{"floor":0,"cap":0},"SAP":{"floor":200000,"cap":500000},"Oracle":{"floor":150000,"cap":400000},"Tally":{"floor":25000,"cap":75000},"Custom":{"floor":50000,"cap":200000}},
            "paymentOptions": ["monthly","quarterly","annual"],
            "defaultPaymentFrequency": "monthly",
            "annualDiscountPct": 10,
        }
        await db.pricing_config.insert_one(pc)
    print(f"Seeded {len(PRODUCTS)} pricing configs with dynamic lineItems")

    # ── APPROVAL RULES (with component approvals) ──
    for product in PRODUCTS:
        ar = {
            "product": product,
            "autoApproveAboveFloor": True,
            "requireApprovalBelowFloor": True,
            "maxDiscountPct": 5,
            "checkFirstYearACV": True,
            "checkRecurringACV": True,
            "firstYearACVFloor": None,
            "recurringACVFloor": None,
            "componentApprovals": {
                "implementation_mandays": {"approverRole":"engineering","required":True},
                "base_platform_fee": {"approverRole":"sales_lead","required":False},
                "transaction_fee": {"approverRole":"finance","required":True},
            },
            "approvalChain": ["sales_lead","admin"],
            "parallelApprovals": False,
        }
        await db.approval_rules.insert_one(ar)
    print(f"Seeded {len(PRODUCTS)} approval rules with component approvals")

    # ── QUOTES ──
    now = datetime.now(timezone.utc)
    quotes = [
        {"clientName":"Reliance Industries","product":"Accounts Payable Platform","numBanks":5,"erp":"SAP","erpIntegrationType":"Standard","erpCustomDays":0,"initialSetup":"Yes","setupDays":10,"monthlyInvoices":300,"numUsers":8,"monthlyTransactions":5000,"paymentFrequency":"monthly","status":"approved","created_by":uid["amit"],"created_by_name":"Amit Patel","approved_by":"system","approval_notes":"Auto-approved","created_at":now-timedelta(days=15),"updated_at":now-timedelta(days=14),"submitted_at":now-timedelta(days=14),"approved_at":now-timedelta(days=14),"customPricing":None,"componentApprovals":[],"firstYearACV":{"floor":500000,"cap":900000},"recurringACV":{"floor":350000,"cap":700000}},
        {"clientName":"Tata Motors","product":"Connected Banking Platform","numBanks":3,"erp":"Oracle","erpIntegrationType":"Custom","erpCustomDays":15,"initialSetup":"Yes","setupDays":5,"monthlyInvoices":150,"numUsers":5,"monthlyTransactions":3000,"paymentFrequency":"annual","status":"pending_approval","created_by":uid["sneha"],"created_by_name":"Sneha Reddy","created_at":now-timedelta(days=5),"updated_at":now-timedelta(days=5),"submitted_at":now-timedelta(days=4),"customPricing":{"base_platform_fee":20000,"invoice_processing":80,"transaction_fee":1.5},"componentApprovals":[{"component":"base_platform_fee","requiredRole":"sales_lead","required":False,"status":"pending","approvedBy":None},{"component":"transaction_fee","requiredRole":"finance","required":True,"status":"pending","approvedBy":None}],"firstYearACV":{"floor":400000,"cap":700000},"recurringACV":{"floor":300000,"cap":500000}},
        {"clientName":"Infosys","product":"Accounts Payable Platform","numBanks":2,"erp":"NA","erpIntegrationType":"NA","erpCustomDays":0,"initialSetup":"No","setupDays":0,"monthlyInvoices":50,"numUsers":3,"monthlyTransactions":1000,"paymentFrequency":"monthly","status":"draft","created_by":uid["amit"],"created_by_name":"Amit Patel","created_at":now-timedelta(days=2),"updated_at":now-timedelta(days=2),"customPricing":None,"componentApprovals":[]},
        {"clientName":"Bajaj Finance","product":"Payment Gateway","numBanks":4,"erp":"Tally","erpIntegrationType":"Standard","erpCustomDays":0,"initialSetup":"Yes","setupDays":3,"monthlyInvoices":800,"numUsers":12,"monthlyTransactions":20000,"paymentFrequency":"monthly","status":"approved","created_by":uid["sneha"],"created_by_name":"Sneha Reddy","approved_by":uid["priya"],"approved_by_name":"Priya Sharma","created_at":now-timedelta(days=20),"updated_at":now-timedelta(days=18),"submitted_at":now-timedelta(days=19),"approved_at":now-timedelta(days=18),"customPricing":None,"componentApprovals":[],"firstYearACV":{"floor":700000,"cap":1200000},"recurringACV":{"floor":500000,"cap":900000}},
        {"clientName":"HDFC Bank","product":"Treasury Management","numBanks":8,"erp":"SAP","erpIntegrationType":"Standard","erpCustomDays":0,"initialSetup":"Yes","setupDays":15,"monthlyInvoices":2000,"numUsers":20,"monthlyTransactions":50000,"paymentFrequency":"annual","status":"approved","created_by":uid["amit"],"created_by_name":"Amit Patel","approved_by":"system","created_at":now-timedelta(days=30),"updated_at":now-timedelta(days=28),"submitted_at":now-timedelta(days=29),"approved_at":now-timedelta(days=29),"customPricing":None,"componentApprovals":[],"firstYearACV":{"floor":1500000,"cap":2500000},"recurringACV":{"floor":1200000,"cap":2000000}},
    ]
    q_result = await db.quotes.insert_many(quotes)
    qids = [str(x) for x in q_result.inserted_ids]
    print(f"Seeded {len(quotes)} quotes")

    # ── PROJECTS ──
    projects = [
        {"name":"Reliance AP Integration","clientName":"Reliance Industries","quoteId":qids[0],"status":"active","created_by":uid["deepak"],"created_at":now-timedelta(days=13),"startDate":(now-timedelta(days=13)).strftime("%Y-%m-%d"),"endDate":(now+timedelta(days=77)).strftime("%Y-%m-%d"),
         "milestones":[
             {"id":"m1","name":"Requirements Finalization","startDate":(now-timedelta(days=13)).strftime("%Y-%m-%d"),"endDate":(now-timedelta(days=6)).strftime("%Y-%m-%d"),"status":"done","assignee":uid["vikram"]},
             {"id":"m2","name":"SAP Integration","startDate":(now-timedelta(days=5)).strftime("%Y-%m-%d"),"endDate":(now+timedelta(days=25)).strftime("%Y-%m-%d"),"status":"in_progress","assignee":uid["vikram"]},
             {"id":"m3","name":"UAT Testing","startDate":(now+timedelta(days=26)).strftime("%Y-%m-%d"),"endDate":(now+timedelta(days=55)).strftime("%Y-%m-%d"),"status":"todo","assignee":uid["neha"]},
             {"id":"m4","name":"Go-Live","startDate":(now+timedelta(days=56)).strftime("%Y-%m-%d"),"endDate":(now+timedelta(days=77)).strftime("%Y-%m-%d"),"status":"todo","assignee":uid["deepak"]},
         ],
         "tasks":[
             {"id":"t1","title":"Gather API documentation from Reliance","milestoneId":"m1","assignee":uid["vikram"],"status":"done","priority":"high","dueDate":(now-timedelta(days=8)).strftime("%Y-%m-%d"),"created_at":now.isoformat()},
             {"id":"t2","title":"Configure SAP RFC connections","milestoneId":"m2","assignee":uid["vikram"],"status":"in_progress","priority":"high","dueDate":(now+timedelta(days=5)).strftime("%Y-%m-%d"),"created_at":now.isoformat()},
             {"id":"t3","title":"Build invoice parser module","milestoneId":"m2","assignee":uid["neha"],"status":"todo","priority":"medium","dueDate":(now+timedelta(days=15)).strftime("%Y-%m-%d"),"created_at":now.isoformat()},
             {"id":"t4","title":"Write UAT test cases","milestoneId":"m3","assignee":uid["neha"],"status":"todo","priority":"medium","dueDate":(now+timedelta(days=30)).strftime("%Y-%m-%d"),"created_at":now.isoformat()},
             {"id":"t5","title":"Deploy to production","milestoneId":"m4","assignee":uid["deepak"],"status":"todo","priority":"high","dueDate":(now+timedelta(days=70)).strftime("%Y-%m-%d"),"created_at":now.isoformat()},
         ]},
        {"name":"Bajaj PG Deployment","clientName":"Bajaj Finance","quoteId":qids[3],"status":"active","created_by":uid["deepak"],"created_at":now-timedelta(days=17),"startDate":(now-timedelta(days=17)).strftime("%Y-%m-%d"),"endDate":(now+timedelta(days=43)).strftime("%Y-%m-%d"),
         "milestones":[
             {"id":"m1","name":"Gateway Configuration","startDate":(now-timedelta(days=17)).strftime("%Y-%m-%d"),"endDate":(now-timedelta(days=3)).strftime("%Y-%m-%d"),"status":"done","assignee":uid["vikram"]},
             {"id":"m2","name":"Integration Testing","startDate":(now-timedelta(days=2)).strftime("%Y-%m-%d"),"endDate":(now+timedelta(days=20)).strftime("%Y-%m-%d"),"status":"in_progress","assignee":uid["neha"]},
             {"id":"m3","name":"Production Deployment","startDate":(now+timedelta(days=21)).strftime("%Y-%m-%d"),"endDate":(now+timedelta(days=43)).strftime("%Y-%m-%d"),"status":"todo","assignee":uid["deepak"]},
         ],
         "tasks":[
             {"id":"t1","title":"Configure payment endpoints","milestoneId":"m1","assignee":uid["vikram"],"status":"done","priority":"high","dueDate":(now-timedelta(days=5)).strftime("%Y-%m-%d"),"created_at":now.isoformat()},
             {"id":"t2","title":"Run load testing","milestoneId":"m2","assignee":uid["neha"],"status":"in_progress","priority":"high","dueDate":(now+timedelta(days=10)).strftime("%Y-%m-%d"),"created_at":now.isoformat()},
             {"id":"t3","title":"Security audit","milestoneId":"m2","assignee":uid["vikram"],"status":"todo","priority":"high","dueDate":(now+timedelta(days=15)).strftime("%Y-%m-%d"),"created_at":now.isoformat()},
         ]},
    ]
    await db.projects.insert_many(projects)
    print(f"Seeded {len(projects)} projects")

    # ── LEADS ──
    leads = [
        {"companyName":"Wipro Technologies","contactName":"Suresh Rao","email":"suresh@wipro.com","phone":"+91-9876543210","source":"manual","productInterest":"Accounts Payable Platform","status":"new","assigned_to":uid["amit"],"quoteId":None,"notes":"Met at FinTech conference","created_at":now-timedelta(days=3),"updated_at":now-timedelta(days=3)},
        {"companyName":"Mahindra Finance","contactName":"Anjali Verma","email":"anjali@mahindra.com","phone":"+91-9876543211","source":"unbounce","productInterest":"Payment Gateway","status":"contacted","assigned_to":uid["sneha"],"quoteId":None,"notes":"Interested in payment solutions","created_at":now-timedelta(days=7),"updated_at":now-timedelta(days=5)},
        {"companyName":"Axis Bank","contactName":"Rahul Jain","email":"rahul@axisbank.com","phone":"+91-9876543212","source":"google_sheets","productInterest":"Connected Banking API","status":"qualified","assigned_to":uid["amit"],"quoteId":None,"notes":"Large enterprise, 500+ branches","created_at":now-timedelta(days=10),"updated_at":now-timedelta(days=8)},
        {"companyName":"ICICI Prudential","contactName":"Meera Iyer","email":"meera@icicipru.com","phone":"+91-9876543213","source":"generic_webhook","productInterest":"Treasury Management","status":"new","assigned_to":uid["sneha"],"quoteId":None,"notes":"Auto-created from website signup","created_at":now-timedelta(days=1),"updated_at":now-timedelta(days=1)},
        {"companyName":"L&T Finance","contactName":"Karan Shah","email":"karan@ltfinance.com","phone":"+91-9876543214","source":"manual","productInterest":"Accounts Payable Platform","status":"new","assigned_to":uid["amit"],"quoteId":None,"notes":"","created_at":now-timedelta(hours=6),"updated_at":now-timedelta(hours=6)},
    ]
    await db.leads.insert_many(leads)
    print(f"Seeded {len(leads)} leads")

    # ── WORKFLOW TEMPLATES ──
    workflows = [
        {"name":"Standard Implementation Workflow","trigger":"quote_approved","product":"","isDefault":True,"created_by":uid["rajesh"],"created_at":now,
         "steps":[
             {"order":1,"action":"create_project","name":"Create Implementation Project","assignRole":"implementation_manager","dueDaysFromTrigger":0,"durationDays":0},
             {"order":2,"action":"create_milestone","name":"Requirements Finalization","assignRole":"engineering","dueDaysFromTrigger":0,"durationDays":14},
             {"order":3,"action":"create_milestone","name":"Integration & Development","assignRole":"engineering","dueDaysFromTrigger":14,"durationDays":30},
             {"order":4,"action":"create_milestone","name":"UAT & Testing","assignRole":"engineering","dueDaysFromTrigger":44,"durationDays":21},
             {"order":5,"action":"create_milestone","name":"Go-Live & Handover","assignRole":"implementation_manager","dueDaysFromTrigger":65,"durationDays":14},
             {"order":6,"action":"create_task","name":"Collect client API documentation","milestone":"Requirements Finalization","assignRole":"engineering","priority":"high","dueDaysFromTrigger":3,"durationDays":0},
             {"order":7,"action":"create_task","name":"Configure ERP connections","milestone":"Integration & Development","assignRole":"engineering","priority":"high","dueDaysFromTrigger":16,"durationDays":0},
             {"order":8,"action":"create_task","name":"Run end-to-end test suite","milestone":"UAT & Testing","assignRole":"engineering","priority":"high","dueDaysFromTrigger":46,"durationDays":0},
         ]},
    ]
    await db.workflow_templates.insert_many(workflows)
    print(f"Seeded {len(workflows)} workflow templates")

    # ── LEAD INTEGRATIONS ──
    integrations = [
        {"type":"unbounce","enabled":True,"secretKey":secrets.token_urlsafe(32),"fieldMapping":{"company":"companyName","name":"contactName","email":"email","phone":"phone"},"defaultAssignee":uid["amit"],"defaultProduct":"Accounts Payable Platform"},
        {"type":"google_sheets","enabled":True,"secretKey":secrets.token_urlsafe(32),"fieldMapping":{"company":"companyName","name":"contactName","email":"email","phone":"phone"},"defaultAssignee":uid["sneha"],"defaultProduct":"Connected Banking Platform"},
        {"type":"generic","enabled":True,"secretKey":secrets.token_urlsafe(32),"fieldMapping":{"company":"companyName","name":"contactName","email":"email","phone":"phone"},"defaultAssignee":uid["amit"],"defaultProduct":""},
    ]
    await db.lead_integrations.insert_many(integrations)
    print(f"Seeded {len(integrations)} lead integrations")

    # ── INDEXES ──
    await db.users.create_index("email", unique=True)
    await db.roles.create_index("name", unique=True)
    await db.pricing_config.create_index("product", unique=True)
    await db.approval_rules.create_index("product", unique=True)
    await db.leads.create_index("status")
    await db.audit_log.create_index([("timestamp", -1)])

    print("\n✅ Seed complete!")
    print(f"  {len(roles)} roles | {len(users)} users | {len(PRODUCTS)} products")
    print(f"  {len(quotes)} quotes | {len(projects)} projects | {len(leads)} leads")
    print(f"  {len(workflows)} workflows | {len(integrations)} integrations")
    print(f"\n  Login: any email (e.g. rajesh@company.com) / password: demo123")
    client.close()

if __name__ == "__main__":
    asyncio.run(seed())
