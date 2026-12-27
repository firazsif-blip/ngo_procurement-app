# NGO Procurement

Extends ERPNext Material Request without changing core files. Written for Frappe/ERPNext **v15**.

## Install
Back up first and try it on a staging site.

    cd /path/to/ngo_procurement
    git init && git add . && git commit -m "Initial version"
    cd /path/to/frappe-bench
    bench get-app /path/to/ngo_procurement
    bench --site SITE install-app ngo_procurement
    bench --site SITE migrate
    bench build --app ngo_procurement
    bench restart            # production only

## Local development setup from scratch (Ubuntu 24.04 or WSL2)
    sudo apt update
    sudo apt install -y git mariadb-server mariadb-client redis-server libmariadb-dev pkg-config build-essential python3-dev python3-venv libffi-dev cron
Also install Node 18 or later (tested with 22), then yarn and bench:

    npm install -g yarn
    pipx install frappe-bench

Set utf8mb4 as the MariaDB character set and give the database root user a password. Then, as a normal user (not root):

    bench init --frappe-branch version-15 frappe-bench
    cd frappe-bench
    bench get-app --branch version-15 erpnext
    bench new-site dev.localhost --install-app erpnext

Now follow **Install** below with SITE = dev.localhost (skip `bench restart`). Start the server:

    bench use dev.localhost
    bench start

Open http://dev.localhost:8000, log in as Administrator and complete the setup wizard with fictional data.

## Configure
1. Create **NGO Donor** records, then **NGO Budget Line** records (donor, project, company, amount).
2. Open **NGO Procurement Settings** and add thresholds in ascending order. Example only; use your own policy and donor rules:

| Up To (inclusive) | Method | Approver Role |
|---|---|---|
| 1000 | Direct Purchase | Purchase User |
| 10000 | Request for Quotation | Purchase Manager |
| 0 (no limit) | Competitive Bidding | your senior approver role |

3. Tick **Enforce rules and approval workflow** and save. Nothing is enforced until then.

Each approver needs read, write and submit permission on Material Request **and read permission on Item**. In ERPNext v15, Purchase Manager alone cannot read Item, so also give those users **Purchase User**.

## Behaviour
- Rules apply to **Purchase** requests. Other types get a plain Submit action.
- Drafts may be incomplete, so automatic reorder drafts still save.
- The value is the larger of the typed estimate and the item total, in company currency.
- A weaker method is raised to the threshold's method. Sole Source needs a justification and goes to the last row's approver.
- Creators cannot approve their own requests (Frappe exempts Administrator).
- Pending requests are locked; Reject returns them to Draft.
- Approval fails if the budget line's approved total would be exceeded.

## Limits
- Activating this deactivates any other Material Request workflow. Disabling it does not restore the old one.
- The workflow is regenerated on each settings save, so manual edits to it are lost.
- Submitted requests count in full against budget until cancelled, including Stopped ones. Purchase Orders and invoices are not tracked.
- One approver per request (no multi-level chain). Quotation counts are not checked.
- Saving new thresholds affects pending requests: reject and resubmit them.

## Tests
Use a disposable site with the setup wizard completed. Tests leave some records behind and switch enforcement off. `bench run-tests` can exit 0 despite failures, so read the output.

    bench --site TEST_SITE set-config allow_tests true
    bench --site TEST_SITE run-tests --app ngo_procurement

Rules only, without a site (from the repository root):

    python -m unittest ngo_procurement.tests.test_rules

## Uninstall
    bench --site SITE uninstall-app ngo_procurement
This removes the app's data, custom fields and workflow. Back up first.
