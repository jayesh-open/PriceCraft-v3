from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings

client = None
db = None

async def connect_db():
    global client, db
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.DB_NAME]
    await db.users.create_index("email", unique=True)
    await db.quotes.create_index("created_by")
    await db.quotes.create_index("status")
    await db.projects.create_index("quote_id")
    await db.audit_log.create_index([("timestamp", -1)])
    await db.audit_log.create_index("user_id")
    await db.audit_log.create_index("entity_type")
    await db.pricing_config.create_index("product", unique=True)
    await db.approval_rules.create_index("product", unique=True)
    await db.roles.create_index("name", unique=True)
    await db.leads.create_index("status")
    await db.leads.create_index("assigned_to")
    await db.leads.create_index("source")
    await db.workflow_templates.create_index("trigger")
    await db.dashboard_configs.create_index("user_id", unique=True)
    await db.lead_integrations.create_index("type", unique=True)
    print(f"Connected to MongoDB: {settings.DB_NAME}")

async def close_db():
    global client
    if client:
        client.close()

def get_db():
    return db
