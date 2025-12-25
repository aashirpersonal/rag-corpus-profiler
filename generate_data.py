import json
import random

# Realistic data fragments
policies = [
    "Employees are entitled to 25 days of annual leave plus bank holidays.",
    "The remote work policy allows for 2 days of WFH per week pending manager approval.",
    "Expenses must be submitted by the 25th of each month using the SAP portal.",
]

tech_docs = [
    "The GET /users API endpoint returns a paginated list of user objects.",
    "To reset the production database, run 'drop tables' - use with extreme caution.",
    "Machine learning models are deployed to AWS SageMaker using the CI/CD pipeline.",
]

secrets = [
    "Use AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE and SECRET=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY to deploy.",
    "The admin password for the legacy system is 'Password123!' - do not share.",
    "Contact the CEO directly at steve.jobs@apple-dummy.com for urgent issues."
]

garbage = [
    "Page 1 of 5",
    "Loading...",
    "Copyright 2024",
    "   "
]

dataset = []

# 1. Add valid docs
for i, text in enumerate(policies + tech_docs):
    dataset.append({
        "id": f"doc_{i+100}",
        "content": text,
        "metadata": {"source": "wiki", "author": "admin"}
    })

# 2. Add a SENSITIVE doc (PII/Secret)
dataset.append({
    "id": "doc_SECRET_01",
    "content": secrets[0], # AWS Key
    "metadata": {"source": "slack_dump"}
})
dataset.append({
    "id": "doc_SECRET_02",
    "content": secrets[2], # Email
    "metadata": {"source": "slack_dump"}
})

# 3. Add DUPLICATES (Simulate copy-paste)
# Duplicate the first policy doc
dataset.append({
    "id": "doc_DUP_01",
    "content": policies[0], # Exact match
    "metadata": {"source": "employee_handbook_v2"}
})
# Near duplicate (Simulate a slight edit)
dataset.append({
    "id": "doc_DUP_02", 
    "content": "Employees are entitled to twenty-five days of annual leave plus bank holidays.", # semantic match
    "metadata": {"source": "old_handbook"}
})

# 4. Add LOW QUALITY (Garbage)
dataset.append({
    "id": "doc_TRASH_01",
    "content": garbage[0],
    "metadata": {"source": "pdf_scrape"}
})

# Save to JSON
filename = "dataset.json"
with open(filename, "w") as f:
    json.dump(dataset, f, indent=2)

print(f"✅ Generated '{filename}' with {len(dataset)} documents.")
print("Includes: Valid docs, 2 Secrets, 2 Duplicates, and 1 Garbage doc.")