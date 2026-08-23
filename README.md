# PDF Utility — Split & Merge

A single-page Streamlit app that lets you:
- **Merge PDFs**: upload multiple files, drag-and-drop to set the order, save the merged result.
- **Split a PDF**: upload one file, see every page as a thumbnail, click checkboxes to mark split points, save the resulting parts.

Works as a local "desktop" tool (opens in your browser via `streamlit run`) and can be deployed to the web with zero code changes.

---

## 1. Install required libraries

### Step 1 — Install Python
You need Python 3.9+. Check with:
```bash
python3 --version
```

### Step 2 — Create a virtual environment (recommended)
```bash
cd pdf_utility
python3 -m venv venv

# Activate it
source venv/bin/activate      # macOS/Linux
venv\Scripts\activate         # Windows
```

### Step 3 — Install dependencies
```bash
pip install -r requirements.txt
```

This installs:
| Package | Purpose |
|---|---|
| `streamlit` | UI framework (runs as a local web server) |
| `pypdf` | Merge/split PDF pages |
| `pypdfium2` | Fast, dependency-free PDF page rendering (thumbnails) |
| `streamlit-sortables` | Drag-and-drop reordering widget |

> If `streamlit-sortables` fails to install on your system, the app still works — it just falls back to a manual "click files in order" selector instead of drag-and-drop.

---

## 2. Run it locally (desktop-style use)

```bash
streamlit run app.py
```

This starts a local server (usually `http://localhost:8501`) and automatically opens it in your default browser. Functionally this behaves like a desktop app — everything runs on your machine, and the "output folder" you type in the UI is a real path on your computer (e.g. `C:\Users\you\Documents\Output` or `/Users/you/Documents/Output`).

To stop the app, go back to the terminal and press `Ctrl+C`.

### Optional: make it feel more like a native desktop app
If you want an actual desktop window (no browser chrome/tabs), wrap it with [`pywebview`](https://pywebview.flowrl.com/):
```bash
pip install pywebview
```
```python
# desktop_launcher.py
import subprocess, time, webview, threading

def start_streamlit():
    subprocess.run(["streamlit", "run", "app.py", "--server.headless", "true"])

threading.Thread(target=start_streamlit, daemon=True).start()
time.sleep(2)
webview.create_window("PDF Utility", "http://localhost:8501")
webview.start()
```
Run with `python desktop_launcher.py`.

---

## 3. Deploy it as a web app

### Option A: Streamlit Community Cloud (free, easiest)
1. Push this folder (`app.py`, `requirements.txt`) to a **public or private GitHub repo**.
2. Go to https://share.streamlit.io and sign in with GitHub.
3. Click **"New app"**, select your repo/branch, and set the main file path to `app.py`.
4. Click **Deploy**. You'll get a public URL like `https://your-app.streamlit.app`.

**Important note for cloud deployment**: the "output folder" text box writes to the *server's* filesystem, not the visitor's computer — a browser cannot write arbitrary files to a user's local disk for security reasons. When deployed, users should rely on the **Download** buttons the app also provides (already built in for both split and merge) rather than the folder path. This is normal and expected browser behavior, not a bug.

### Option B: Docker (deploy anywhere — AWS/GCP/Azure/on-prem)
Create a `Dockerfile` in the same folder:
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .

EXPOSE 8501
HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health || exit 1

ENTRYPOINT ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```
Build and run:
```bash
docker build -t pdf-utility .
docker run -p 8501:8501 pdf-utility
```
Then push the image to your container registry (ECR/GCR/ACR) and deploy on your platform of choice (ECS, Cloud Run, App Service, a plain VM, etc.).

### Option C: Any VM / on-prem server
```bash
pip install -r requirements.txt
streamlit run app.py --server.port 80 --server.address 0.0.0.0
```
Put it behind a reverse proxy (nginx/Caddy) with HTTPS if exposing it publicly, and consider adding authentication (e.g. `streamlit-authenticator`) since anyone with the URL can currently use the tool.

---

## Notes & limitations
- Large PDFs: thumbnail rendering happens per page on each interaction; very large documents (500+ pages) will be slower to render. For heavy use, consider paginating the thumbnail grid.
- The "server-side output folder" feature is genuinely useful when running locally/on-prem where you control the filesystem. For any public web deployment, treat it as a nice-to-have and rely on the Download buttons.
- File uploads are held in memory (via Streamlit's uploader) — no temp files are written to disk unless you click Finish.
