E-COMMERCE CUSTOMER SUPPORT CHATBOT
Team handoff for the local capstone demo on macOS and Windows

PROJECT FOLDERS
  README.txt                    Setup, integration and tests
  streamlit/app.py              Customer support interface
  streamlit/requirements.txt    Python dependencies
  streamlit/store_policy.pdf     Store Policies & FAQs download
  n8n/Capstone_Catalog_Workflow.json
                                Importable backend workflow

Use the app and workflow in this package together. The workflow includes
order and payment lookups, policy and product answers, return confirmation,
support tickets and ratings, and the demo customer-access check.

1. START POSTGRESQL AND n8n

Start Docker Desktop if your services run in Docker. Start your existing
PostgreSQL container and n8n instance. On Shilpa's Mac the PostgreSQL
container is postgrescont and n8n is at http://localhost:5678. Teammates
should use their own service names and ports.

On macOS, use Terminal. On Windows, use PowerShell. Once Docker Desktop
is running, these commands work in either shell:

  docker ps -a
  docker start postgrescont

If your database container has a different name, use that name instead.
If n8n also runs in Docker and its container is stopped, use docker start
with the n8n container name shown in docker ps -a. If n8n is hosted
elsewhere, use the Production Webhook URL for that instance.

The workflow expects an existing PostgreSQL database with public.orders
and public.capstone_support_events. The ZIP includes the app, workflow
and policy PDF. Use the team's demo database for the order records;
no database dump is included. The order lookup expects fields such as
order_id, customer_id, product, order_status, payment_status,
refund_status, order_date and expected_delivery_date.

If the support table is missing, connect to the demo database as its
owner and run:

  CREATE TABLE IF NOT EXISTS public.capstone_support_events (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_type text NOT NULL CHECK (event_type IN ('ticket', 'feedback')),
    details jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
  );

The PostgreSQL role used by n8n needs read access to public.orders and
permission to write and return the support-event fields. For the role
used in Shilpa's demo, the support-table grant is:

  GRANT INSERT (event_type, details), SELECT (id, event_type)
  ON TABLE public.capstone_support_events TO ecommerce_reader;

Use your actual n8n database role if it differs.

2. IMPORT AND CONNECT THE n8n WORKFLOW

In n8n, import n8n/Capstone_Catalog_Workflow.json. Select your own
PostgreSQL credential in Postgres Orders and Postgres Tickets and Feedback.
Select your own OpenAI Header Auth credential in OpenAI Knowledge Answer.
The API key belongs in the credential. This package has no passwords
or API keys.

If another published workflow on the same n8n instance uses this webhook
path, unpublish it before publishing this workflow. From Chat Webhook,
copy the Production URL. In the local demo it is:

  http://localhost:5678/webhook/ecommerce-capstone-chat

3. START STREAMLIT AND SIGN IN

First configure PostgreSQL login. In streamlit/, copy secrets.toml.example
to .streamlit/secrets.toml and replace the password placeholder with the
database password for ecommerce_app_login. Run Streamlit from streamlit/
so it reads that settings file. Keep the real secrets.toml private.

The database needs the customer_users table with the two seeded accounts
and the pgcrypto extension installed in public. The ecommerce_app_login
role needs SELECT on customer_id, order_customer_id, and password_hash.
The sample settings target localhost:5432. Change host or port if needed.

macOS (Shilpa)

Open Terminal in the extracted Ecommerce_Capstone_Team folder and run:

  cd streamlit
  python3 -m venv .venv
  .venv/bin/python -m pip install -r requirements.txt
  .venv/bin/python -m streamlit run app.py

Windows (Monisha, Harsha and Vivek)

Extract the ZIP. Open the extracted Ecommerce_Capstone_Team folder in
File Explorer, type powershell in the address bar, and press Enter.
Run these commands in the PowerShell window:

  cd streamlit
  py -3 -m venv .venv
  .\.venv\Scripts\python.exe -m pip install -r requirements.txt
  .\.venv\Scripts\python.exe -m streamlit run app.py

If py is unavailable but python --version shows Python 3, use
python -m venv .venv for the second command. If neither command is
available, install Python 3 and reopen PowerShell. These commands
run Python directly from the project environment.

Open the Local URL shown in Terminal or PowerShell. Sign in using either fictional account:

  Customer ID       Demo password
  CUST001           ShopDemo1001!
  CUST002           ShopDemo1002!

The app maps CUST001 to C1001 and CUST002 to C1002 for order requests. Sign out and
sign in again to switch customers. Signing out clears the chat and any
pending return confirmation. In Connection settings, turn Demo
mode off and set the n8n Production URL. Use localhost if n8n is
reachable on the machine running Streamlit. Keep the policy PDF next
to app.py so Store Policies & FAQs can serve the download.

4. CONNECT A TEAMMATE'S OWN WORKFLOW

Use a POST Webhook that accepts JSON and sends a JSON response. Streamlit
sends chatInput, customerId, sessionId, action (sendMessage), and context.
The question is at body.chatInput on the Webhook node. Return a string
field named reply or output, for example {"reply":"How can I help?"}.
An optional context object returned by the workflow is sent back on the
next message in the same chat. Custom order, return and ticket responses
depend on implementing those paths in the teammate's workflow.

5. SMOKE TEST

Using the shared demo records:
- Sign in as CUST001. Ask for the refund status of ORD1003. Expect Completed.
- Send headphone, then headphones. Both should cite CAT-HEADPHONES.
- Sign out and sign in as CUST002. Ask for orders for C1001. Expect the demo access block.
- While signed in as CUST002, enter ORD1002. Click Return an Item. Expect the
  Smartwatch, delivered status, expected date, and policy guidance.
  Reply No for a test without a database write. A separate test with
  Yes creates a support ticket pending review.
- Click Store Policies & FAQs and check that the PDF downloads.

You can send these messages consecutively through the published webhook.
If the first request works and the next fails, check that the URL uses
/webhook/ rather than /webhook-test/. If policy/product answers show raw
catalog excerpts, check the OpenAI node output and its selected credential.

The Streamlit sign-in is for the local demo. The n8n webhook still accepts
a customer ID from the request. Use fictional data. For real customer
records, the backend must verify an authenticated identity and enforce
order ownership.
