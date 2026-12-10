# Streamlit cutover checks (plan step 3, #256 and #60)

The packaging for the Streamlit app is on `main`: the offline bundle builds and installs `te-streamlit` (port 8501), and `infra/terraform-prod` defines the API and Streamlit apps. Three things have never been run. This page says how to run each and where to record the result. Nobody has run them yet; every result below is blank on purpose.

| # | Check | Where | Who |
|---|---|---|---|
| 1 | The clean-VM install (#60), with no outside connection from `te-streamlit` | An Ubuntu 24.04 VM with no internet | The owner |
| 2 | WebSockets stay open through the Azure ingress for a long review session | Azure Container Apps, `ca-te-streamlit-prod`, from inside the VNet | The owner |
| 3 | A file near 50 MiB uploads through the Azure ingress | The same | The owner |

Do check 1 first, as `DECISIONS/2026-11-16-streamlit-migration-plan.md` says. Checks 2 and 3 need `web_apps_enabled = true` in `infra/terraform-prod` and an image pushed as `te-streamlit`; a `terraform apply` is the owner's call and is not part of this page.

## Check 1: clean-VM install and no outside connection

Follow `docs/offline-install.md`, sections 1 to 4, then "Evidence for #60", including item 4 (the Streamlit app with telemetry off). Record on #60: `~/install.log` with all eight PASS lines, the proof that the VM has no outside network, the bundle's commit, `lsb_release -d` and the date, and the output of the two `te-streamlit` commands in item 4.

Passes when: all eight lines say PASS, the outside-network test fails as it should, and `te-streamlit` made no connection outside the machine while every page was open.

## Check 2: WebSocket session through the ingress

Streamlit keeps a WebSocket open for as long as a page is open. The ingress for `ca-te-streamlit-prod` is set to `transport = "auto"` and the environment has no public address, so reach the app from a machine inside the VNet (a jump host, VPN or a peered network).

1. Open the app's address from inside the VNet. Sign in as a user with the reviewer role. Open **Review** and select an upload.
2. Leave the page open and untouched for the length of a real review session. Proposed: 60 minutes. Say if your sessions are longer.
3. Click a row, or open another page.

Passes when: after the idle time the page still responds, with no "Connection error" banner and no sign-in page. Record the idle time, the browser, and what happened. If it fails, record the exact message and the time it appeared, since that time tells us which timeout closed the connection.

## Check 3: a file near 50 MiB through the ingress

The API refuses a file over `MAX_UPLOAD_BYTES` (52,428,800 bytes, 50 MiB). Streamlit's own limit is set just above it (`server.maxUploadSize = 53`), and the app checks the real limit itself. Make two test files from fake data:

```bash
python3 - <<'PY'
def make(path, size):
    with open(path, "w", encoding="utf-8") as f:
        f.write("id,full_name,email\n")
        n = 0
        while f.tell() < size:
            n += 1
            f.write(f"{n},Person {n},person{n}@example.com\n")
make("under_limit.csv", 52_000_000)
make("over_limit.csv", 52_900_000)
PY
```

From inside the VNet, signed in as a user who may upload:

1. Upload `under_limit.csv`. Passes when: it previews and imports, and the result page says so.
2. Upload `over_limit.csv`. Passes when: the app refuses it in its own words before sending it, and does not show a raw gateway error.

Record the time each step took, and the exact text of any error.

## Results

Fill these in when each check is run, then link them from #60 and the cutover issue.

| Check | Date | Run by | Result | Evidence (link or text) |
|---|---|---|---|---|
| 1 Clean-VM install, no outside connection | | | | |
| 2 WebSocket session | | | | |
| 3 Upload near 50 MiB | | | | |
