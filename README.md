# PriceCraft v3 — Enterprise Pricing & Workflow Platform

Full-stack: **React + FastAPI + MongoDB**

## v3 Features
1. **Dashboard** — Role-specific metrics, revenue pipeline, task overview, project progress
2. **Pending Actions** — Centralized view of approvals, tasks, leads needing attention + sidebar badges
3. **Dynamic RBAC** — Admin can create/edit/delete roles with granular permission matrix
4. **Leads Management** — Full pipeline (new→contacted→qualified→quote→won/lost), webhooks for Unbounce/Google Sheets
5. **Dynamic Pricing** — Line items with one_time/recurring, includedInBase, per-component approval roles
6. **Advanced Auto-Approval** — Checks first year ACV AND recurring ACV, component-level approvals
7. **Workflow Automation** — Approved quotes auto-create projects with milestones/tasks from templates
8. **Enhanced Audit Trail** — Field-level diffs (who edited what, old→new values), searchable
9. **Themes** — Dark, Light, Midnight, Warm + custom background color picker
10. **Gantt Charts** — Visual project timeline with TODAY marker and assignee avatars
11. **Task Board** — Kanban-style columns (Todo/Progress/Review/Done) per project and global
12. **Quote Calculator** — Full pricing engine with floor/cap, custom pricing, ACV validation

## Quick Start
```bash
# Backend
cd backend
pip install -r requirements.txt
python seed.py
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev
```

## Demo Users (password: demo123)
| Email | Role |
|-------|------|
| rajesh@company.com | Admin |
| priya@company.com | Sales Lead |
| amit@company.com | Sales Rep |
| vikram@company.com | Engineering |
| arjun@company.com | Finance |
| deepak@company.com | Implementation Manager |
| kavita@company.com | Viewer |

## Emergent Import Prompt
```
Pull my pricecraft repo from GitHub. Set up MongoDB, run `cd backend && python seed.py`.
Install frontend deps: `cd frontend && npm install`.
The app has 10 API routers and 40+ endpoints already built.
Make sure the Vite proxy forwards /api to FastAPI backend on port 8000.
Test with Preview, then deploy.
Login: rajesh@company.com / demo123
```
