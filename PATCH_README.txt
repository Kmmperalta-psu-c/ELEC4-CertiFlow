CERTIFLOW — XENDIT DESIGN STORE REVISION
======================================
This patch targets ELEC4-CertiFlow-main (1).zip and replaces the previous
CertiFlow_Premium_Seminar_Patch.zip. It can be applied over the original or
the previous patch. Extract into the existing repository root containing
app.py. Commit or back up your current changes and database before extraction.
No database, environment secrets, or demo login credentials are included.

FEATURES
- 180 certificate designs (60 per theme): 80 free, 100 premium.
- Classic: academic frames and Playfair typography; Modern: geometric
  layouts and Montserrat; Elegant: fine lines, curved gold ornaments and
  Cormorant typography. Original template IDs are retained (30 new ones).
- PHP 99 per premium design per seminar, one-time (not a subscription).
  The purchased design can be used for multiple eligible attendees for that
  seminar. Free designs require no payment. Change PRICE in premium.py if
  your desired price differs; existing orders retain their original amount.
- 20 seminar presets in Add Seminar and 20 original topic icons plus fallback.
  Select an assigned seminar in Studio/Store and its icon and details appear
  in both preview and issued PDF. The Python icon is original snake/code
  artwork, not the official PSF trademark. To use authorized official artwork,
  replace the relevant PNG under static/images/seminars/ with a square
  transparent PNG. Do not sell artwork without permission.
- Xendit hosted Payment Sessions (POST /sessions). Payment methods are shown
  by Xendit based on its account/channel settings. A returning customer or
  client-side "paid" value cannot unlock a license. A server-to-server GET
  must match the recorded session, reference, currency, amount and status.
  Webhook token is required; the backend independently fetches session state.
- Admin > Xendit Orders is for monitoring and reconciliation only (no manual
  payment approval). On a creation timeout, an order is retained instead of
  automatically creating a possible duplicate; locate the corresponding
  session in the Xendit dashboard, and verify its session ID in Admin.
- Previous manually approved premium payments are locked by default. Keep
  ALLOW_LEGACY_PREMIUM=false unless every previous approval was genuinely
  verified and you intend to honor them. Existing PDFs are not overwritten.
- Test and live orders are isolated; never treat test certificates or test
  payment data as live records. Refund/chargeback revocation is not automated;
  handle refunds/disputes in Xendit and reconcile access before going live.

LOCAL POWERSHELL
1. Ctrl+C to stop Flask.
2. cd into your current CertiFlow repository (where app.py is).
3. git status
4. Back up or commit existing changes, especially database and .env.
5. Expand-Archive -Path "$HOME\Downloads\CertiFlow_Xendit_Revision_Patch.zip" -DestinationPath "." -Force
6. python -m pip check
   Only if requirements are missing: python -m pip install --no-cache-dir -r requirements.txt
7. If the DB is new: python -m flask --app app init-db
8. python -m unittest tests.test_xendit_revision -v
9. python app.py
10. Browse http://127.0.0.1:8002 and sign in.
    Local free designs and previews work without any Xendit configuration.
    Xendit checkout requires an HTTPS public URL; test the hosted flow on
    deployed Render or another authorized HTTPS test endpoint.

GITHUB
git status
git diff --stat
git check-ignore .env
git add .
git status
git commit -m "Add Xendit premium checkout and redesigned seminar certificates"
git push -u origin HEAD

If Git identity is not configured, use:
git config --local user.name "YOUR_NAME"
git config --local user.email "YOUR_GITHUB_EMAIL"
Never commit .env, private keys, database, generated PDFs or personal data.
If HEAD is not the Render service branch, merge via pull request first.

RENDER / XENDIT TEST MODE
Use your existing Render service and actual connected branch.
Build: pip install -r requirements.txt
Start: python -m flask --app app init-db && gunicorn --bind 0.0.0.0:$PORT --workers 2 --timeout 90 app:app
(Existing accounts remain; init-db uses CREATE TABLE IF NOT EXISTS.)
If you have a fresh DB, set up your own secure administrator/organizer accounts
and seminars; don't publish the original demo accounts with known passwords.

Render > Environment:
SECRET_KEY = your existing strong secret, or generate a new one
SESSION_COOKIE_SECURE = true
MAIL_MODE = preview (if email is not configured)
XENDIT_MODE = test
XENDIT_SECRET_KEY = secret test API key from Xendit (server-side; read/write)
XENDIT_WEBHOOK_TOKEN = webhook verification token from Xendit
PUBLIC_BASE_URL = actual Render HTTPS URL, no trailing path
ALLOW_LEGACY_PREMIUM = false
Leave CERTIFLOW_DATA_DIR unset for local/testing defaults.

Xendit Dashboard (test mode):
1. Create a secret test API key with payment-session read/write permissions.
2. Copy the webhook verification token from webhook settings.
3. Set the Payment Session status webhook endpoint:
   https://YOUR-REAL-RENDER-SERVICE.onrender.com/webhooks/xendit
   Enable completed and expired status notifications; canceled if available.
4. Deploy/redeploy. Open Certificate Design Store, select an assigned seminar
   and a premium design, then continue to Xendit Checkout. Use only test
   payment methods. After checkout the order must show paid (or click
   "I've paid — check payment status"). Use unlocked design, then generate
   actual eligible attendees. Also test failure/cancel/expiry.

LIVE PAYMENTS — DO NOT ENABLE UNTIL READY
Test all flows with test keys and confirm independent status verification.
Free Render filesystem is ephemeral; do not use it for real payments.
On paid Render attach persistent disk at /var/data. Back up and migrate
existing SQLite DB, generated PDFs and relevant files before changing paths.
Set CERTIFLOW_DATA_DIR=/var/data (do not use a new empty disk if old data is
needed). Confirm persistent mount, backups, separate live data, stable secrets,
activated/verified Xendit merchant account and enabled Philippine channels.
Change XENDIT_MODE=live and provide a corresponding production API key and
live webhook token/URL. The app refuses live checkout if persistent data
directory is not configured. Handle refund policies, transaction reconciliation,
privacy and dispute workflows before accepting customer money.

References:
https://docs.xendit.co/apidocs/create-session
https://docs.xendit.co/apidocs/get-session
https://docs.xendit.co/apidocs/webhook-notification-sent-defined-webhook-url-updates-payment-session
https://render.com/docs/disks
https://www.python.org/community/logos/
Design fonts are open-source; license files are included beside the fonts.

VALIDATION
135 automated project tests passed using the local dependencies available in
the build environment, including all 180 PDF/QR designs and mocked Xendit
checkout tests. Nine actual PDF samples rendered and inspected. Real Xendit
test/live checkout and your Render deployment are not tested yet.
Sample image: docs/certiflow_design_samples.png (illustrative PDFs only).
