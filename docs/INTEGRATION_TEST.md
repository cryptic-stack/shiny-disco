"""Integration test guide for the Cyber Range Portal MVP."""

import asyncio
import json
from pathlib import Path

# This is a guide for testing the complete MVP flow end-to-end

SETUP_COMMANDS = """
# 1. Start the stack
cd /path/to/shiny-disco
./dev.sh start

# 2. Verify all services are healthy
curl http://localhost:8000/health
curl http://localhost:3000
curl http://localhost:5432  # Should fail but shows postgres is listening

# 3. Initialize database
docker compose exec api alembic upgrade head
docker compose exec api python -m src.cli.seed_data seed

# 4. View logs
./dev.sh logs
"""

MANUAL_TEST_FLOW = """
# === PHASE 1: Authentication (when Authentik is configured) ===

# 1. Set OIDC configuration in .env:
OIDC_ISSUER_URL=https://authentik.example.com/application/o/portal/
OIDC_CLIENT_ID=portal-client-id
OIDC_CLIENT_SECRET=portal-client-secret

# 2. Initiate login (this would be called from the frontend)
curl -i "http://localhost:8000/api/v1/auth/login"
# Should redirect to Authentik authorize endpoint

# 3. After login, verify user was created
curl "http://localhost:8000/api/v1/auth/me" \
  -H "Cookie: session=<session_id>"

# === PHASE 2: Scenario Management ===

# 1. List available scenarios
curl "http://localhost:8000/api/v1/scenarios"
# Response should include sample-web-ctf

# 2. Get scenario details
curl "http://localhost:8000/api/v1/scenarios/1"

# 3. Get hints for scenario
curl "http://localhost:8000/api/v1/scenarios/1/hints"

# === PHASE 3: Lab Lifecycle ===

# 1. Launch a lab (authenticated)
curl -X POST "http://localhost:8000/api/v1/scenarios/1/launch" \
  -H "Content-Type: application/json" \
  -H "Cookie: session=<session_id>" \
  -d '{"scenario_id": 1, "team_id": null}'
# Response: Lab object with status=provisioning

# 2. Check lab status
curl "http://localhost:8000/api/v1/labs/{lab_id}" \
  -H "Cookie: session=<session_id>"

# 3. Get lab status (includes resources)
curl "http://localhost:8000/api/v1/labs/{lab_id}/status" \
  -H "Cookie: session=<session_id>"

# 4. Define a flag (hard-coded for MVP)
FLAG_VALUE="FLAG{xss_in_comment_box}"

# 5. Submit flag
curl -X POST "http://localhost:8000/api/v1/labs/{lab_id}/flags/submit" \
  -H "Content-Type: application/json" \
  -H "Cookie: session=<session_id>" \
  -d '{"flag_value": "'$FLAG_VALUE'"}'
# Response: {"is_correct": true, "points_earned": 100}

# 6. Reset lab
curl -X POST "http://localhost:8000/api/v1/labs/{lab_id}/reset" \
  -H "Cookie: session=<session_id>"

# 7. Destroy lab
curl -X POST "http://localhost:8000/api/v1/labs/{lab_id}/destroy" \
  -H "Cookie: session=<session_id>"

# === PHASE 4: Admin/Instructor Features ===

# 1. Get all active labs (admin only)
curl "http://localhost:8000/api/v1/instructor/labs" \
  -H "Cookie: session=<session_id>"

# 2. View audit log (admin only)
curl "http://localhost:8000/api/v1/admin/audit" \
  -H "Cookie: session=<session_id>"

# 3. Inject hint (instructor)
curl -X POST "http://localhost:8000/api/v1/instructor/labs/{lab_id}/hint" \
  -H "Content-Type: application/json" \
  -H "Cookie: session=<session_id>" \
  -d '{"hint_id": 1}'

# === PHASE 5: NetBird Integration (future) ===

# After configuring NetBird:
# - Lab launch should create a NetBird group
# - Lab destroy should remove the group
# - Access should be restricted by NetBird policy
"""

# Expected Audit Log Entries:
AUDIT_LOG_SAMPLE = """
{
  "event_type": "user_login",
  "actor_user_id": 1,
  "target_type": "user",
  "target_id": 1,
  "metadata_json": {"email": "student@example.com", "groups": ["student"]}
}

{
  "event_type": "lab_launched",
  "actor_user_id": 1,
  "target_type": "lab",
  "target_id": 42,
  "metadata_json": {"scenario_id": 1, "scenario_slug": "sample-web-ctf"}
}

{
  "event_type": "flag_submitted",
  "actor_user_id": 1,
  "target_type": "flag",
  "target_id": 1,
  "metadata_json": {"lab_id": 42, "is_correct": true, "points": 100}
}

{
  "event_type": "lab_destroyed",
  "actor_user_id": 1,
  "target_type": "lab",
  "target_id": 42,
  "metadata_json": {}
}
"""

# Expected Database State After Test:
EXPECTED_DB_STATE = """
users: 1 record (test@example.com)
roles: 3 records (admin, instructor, student)
user_roles: 1 record (user 1 -> student)
scenarios: 1+ records (sample-web-ctf, ...)
scenario_versions: 1+ records
labs: 1 record (destroyed)
lab_resources: 2+ records (dvwa container, mysql container)
flags: 3 records (sample-web-ctf flags)
hints: 3 records (sample-web-ctf hints)
flag_submissions: 1 record (correct submission)
audit_events: 4+ records (login, launch, flag, destroy)
"""

print(__doc__)
