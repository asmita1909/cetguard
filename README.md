# CertGuard - Cloud-Based Fake Certificate Detection Portal

Flask + SQLite + SHA-256 hashing + QR codes, with optional Amazon S3 storage (Boto3).
Works fully offline on your PC. **Demo accounts and sample PDFs are demonstration data, not real certificates.**

## How it works
1. An **organization** registers a genuine PDF. The server validates it, computes its SHA-256 hash (`hashlib`), stores the file (local `uploads/` or S3), saves the details + hash in SQLite, and makes a unique QR code pointing to `/v/<token>`.
2. A **verifier** uploads a PDF and enters the certificate ID. The server hashes the upload and compares it with the stored hash using `hmac.compare_digest`.
3. Results: **VERIFIED** (hashes equal), **ALTERED** (record exists, hashes differ), **RECORD NOT FOUND** (no such ID). Every check is saved in verification history.

**Limitations (please state these in your viva/report):**
- SHA-256 compares exact bytes. Re-saving or re-exporting a PDF, even with no visible change, changes the hash. So ALTERED means "differs from the registered original", not "proven fraud".
- A QR code only opens the record. It is never proof; the uploaded file's hash is.
- A certificate that was never registered cannot be verified. The system only knows what organizations registered.

## Windows 10 setup (beginner)
1. **Python**: download from https://www.python.org/downloads/ (3.10+). On the first installer screen tick **"Add python.exe to PATH"**, then Install Now. Check in PowerShell: `python --version`
2. **VS Code**: download from https://code.visualstudio.com/ and install.
3. **Extract the ZIP**: right-click `certificate_detection_portal.zip` > Extract All (e.g. to `C:\Projects`).
4. **Open in VS Code**: File > Open Folder > select `certificate_detection_portal`. Open a terminal with Terminal > New Terminal (PowerShell).
5. Copy and paste these commands one by one:
```powershell
python -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```
   (If activation is blocked, the `Set-ExecutionPolicy` line above fixes it for this window only.) You should see `(venv)` at the start of the prompt.
6. **Configure `.env`**: open `.env`, set `SECRET_KEY` to any long random text. Leave `USE_S3=false` for local use. Keep `DEMO_DATA=true` to get the demo users.
7. **Initialize the database** (the app also does this automatically):
```powershell
python init_db.py
python tools/make_sample_pdfs.py
```
8. **Start the server**:
```powershell
python app.py
```
9. Open **http://127.0.0.1:5000** in Chrome.
10. **Stop the server**: click the terminal and press `Ctrl + C`. Leave the venv with `deactivate`.

## Demo accounts (demonstration data)
| Role | Email | Password |
|---|---|---|
| Organization | org@demo.test | Org@1234 |
| Verifier | verifier@demo.test | Verify@123 |
| Administrator | admin@demo.test | Admin@123 |

You can also create your own account at `/register` (Organization or Verifier). Administrators cannot self-register, by design.

## Demonstration workflow
1. Log in as **org@demo.test**. Click **Register certificate**.
2. Fill the form: Student `Asha Patil`, ID `DEMO-2026-001`, course `Cloud Computing`, any past date, file `sample_pdfs/genuine_certificate.pdf`. You'll see the SHA-256 hash and a QR code.
3. **Verified**: open **Verify certificate**, ID `DEMO-2026-001`, upload `genuine_certificate.pdf` -> green VERIFIED.
4. **Altered**: same ID, upload `sample_pdfs/altered_certificate.pdf` -> red ALTERED.
5. **Record not found**: ID `FAKE-999`, any PDF -> amber RECORD NOT FOUND.
6. **QR**: go to **Certificates** > *Details & QR*, then open the verify link shown (or scan the QR with a phone on the same Wi-Fi after setting `PUBLIC_BASE_URL=http://<your-PC-IP>:5000` in `.env` and running `python app.py` with host `0.0.0.0`). The page shows the record; upload the PDF to verify.
7. Check **Dashboard** and **Verification history** (search and filters work).

## Automated tests
```powershell
python -m pytest -q
```
Covers login/roles, registration, hash storage, duplicates, non-PDF rejection, QR, VERIFIED / ALTERED / NOT_FOUND, dashboard counts and organization isolation.

## API (JSON; session cookie)
`POST /api/register`, `/api/login`, `/api/logout` - `GET /api/dashboard` - `POST /api/certificates/register` (multipart) - `GET /api/certificates?q=&status=&from=&to=` - `GET /api/certificates/<id>` - `GET /api/certificates/<id>/download` - `GET /api/certificates/qr/<id>` - `POST /api/certificates/verify` (multipart: `certificate_id`, `file`; returns 200 with status VERIFIED/ALTERED/NOT_FOUND, 400 for bad input) - `GET /api/verify/<token>` (public) - `GET /api/verification-history`.
Status codes: 200/201 ok, 400 validation, 401 not logged in, 403 wrong role, 404 not found, 409 duplicate, 413 too large.
PowerShell example:
```powershell
curl.exe -c c.txt -H "Content-Type: application/json" -d '{\"email\":\"org@demo.test\",\"password\":\"Org@1234\"}' http://127.0.0.1:5000/api/login
curl.exe -b c.txt http://127.0.0.1:5000/api/dashboard
```

## Switching to Amazon S3
1. In the AWS console create a **private** bucket (keep "Block all public access" ON; enable default encryption).
2. Create an IAM policy with least privilege (replace the bucket name):
```json
{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Action":["s3:PutObject","s3:GetObject"],"Resource":"arn:aws:s3:::YOUR-BUCKET/certificates/*"}]}
```
3. **Local PC**: create an IAM user with that policy and an access key; put it in `.env` (never commit `.env`):
```
USE_S3=true
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
AWS_REGION=ap-south-1
S3_BUCKET_NAME=YOUR-BUCKET
```
4. Restart the server and register a new certificate. Its storage shows as `s3` and the object key is saved in SQLite. Older local records still work (each record remembers its backend).
5. **On EC2**: attach an IAM *role* with the policy to the instance and leave the key fields empty; Boto3 uses the role automatically.

## EC2 deployment (outline)
Launch Ubuntu EC2 > open port 80/22 in the security group > install Python, `git`/upload the project > `pip install -r requirements.txt gunicorn` > set `.env` (strong `SECRET_KEY`, `PUBLIC_BASE_URL=http://<public-ip>`) > `gunicorn -w 2 -b 0.0.0.0:8000 app:app` behind nginx. Use HTTPS in production.

## Security notes
Passwords hashed (Werkzeug); signed HttpOnly SameSite sessions; role checks on every API; PDF extension + header + EOF validation and 10 MB limit; server-generated file names; parameterized SQL; output escaped in the UI; secrets only in `.env`.

## Project structure
`app.py` (app + pages) - `config.py` - `init_db.py` - `backend/` (auth, certificates, verification, hashing, qr_generator, storage, database) - `templates/` - `static/` - `uploads/` - `qr_codes/` - `instance/` (SQLite) - `tests/` - `tools/` - `sample_pdfs/`.
