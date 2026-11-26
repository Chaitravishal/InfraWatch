
import sqlite3

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI(title="InfraWatch")

DB_NAME = "infrawatch.db"


# ---------------- DATABASE ----------------

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hostname TEXT NOT NULL,
                cpu_usage REAL,
                memory_usage REAL,
                disk_usage REAL,
                uptime_seconds INTEGER,
                process_count INTEGER,
                timestamp TEXT
            )
        """)


init_db()


# ---------------- DATA MODEL ----------------

class Metrics(BaseModel):
    hostname: str
    cpu_usage: float
    memory_usage: float
    disk_usage: float
    uptime_seconds: int
    process_count: int
    timestamp: str


# ---------------- API ROUTES ----------------

@app.get("/")
def home():
    return {"message": "InfraWatch is running"}


# Receive metrics from monitoring agent
@app.post("/metrics")
def receive_metrics(data: Metrics):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            INSERT INTO metrics (
                hostname,
                cpu_usage,
                memory_usage,
                disk_usage,
                uptime_seconds,
                process_count,
                timestamp
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            data.hostname,
            data.cpu_usage,
            data.memory_usage,
            data.disk_usage,
            data.uptime_seconds,
            data.process_count,
            data.timestamp
        ))

    return {"message": "Metrics stored successfully"}


# Get latest metrics
@app.get("/metrics/latest")
def get_latest():
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row

        row = conn.execute("""
            SELECT *
            FROM metrics
            ORDER BY id DESC
            LIMIT 1
        """).fetchone()

    return dict(row) if row else None


# Get historical metrics
@app.get("/metrics/history")
def get_history():
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT *
            FROM metrics
            ORDER BY id DESC
            LIMIT 60
        """).fetchall()

    return [dict(row) for row in reversed(rows)]


# ---------------- DASHBOARD ----------------

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard():
    return """
    <!DOCTYPE html>
    <html lang="en">

    <head>
        <meta charset="UTF-8">
        <meta name="viewport"
              content="width=device-width, initial-scale=1.0">

        <title>InfraWatch Dashboard</title>

        <style>
            * {
                box-sizing: border-box;
            }

            body {
                margin: 0;
                padding: 30px;
                background: #101827;
                color: white;
                font-family: Arial, sans-serif;
            }

            h1 {
                color: #60a5fa;
                margin-bottom: 5px;
            }

            .subtitle {
                color: #94a3b8;
            }

            #status {
                color: #34d399;
                margin: 20px 0;
            }

            .grid {
                display: grid;
                grid-template-columns:
                    repeat(auto-fit, minmax(180px, 1fr));
                gap: 20px;
            }

            .card {
                background: #1e293b;
                padding: 22px;
                border-radius: 12px;
                margin-bottom: 20px;
            }

            .card-title {
                color: #cbd5e1;
                font-size: 15px;
            }

            .value {
                font-size: 30px;
                font-weight: bold;
                color: #34d399;
                margin-top: 12px;
            }

            canvas {
                width: 100%;
                height: 250px;
            }

            .metadata {
                color: #cbd5e1;
                line-height: 2;
            }

            @media (max-width: 600px) {
                body {
                    padding: 15px;
                }
            }
        </style>
    </head>

    <body>

        <h1>InfraWatch</h1>

        <p class="subtitle">
            Linux Infrastructure Monitoring Dashboard
        </p>

        <p id="status">Connecting to monitoring server...</p>

        <!-- METRIC CARDS -->

        <div class="grid">

            <div class="card">
                <div class="card-title">CPU Usage</div>
                <div class="value" id="cpu">--</div>
            </div>

            <div class="card">
                <div class="card-title">Memory Usage</div>
                <div class="value" id="memory">--</div>
            </div>

            <div class="card">
                <div class="card-title">Disk Usage</div>
                <div class="value" id="disk">--</div>
            </div>

            <div class="card">
                <div class="card-title">Running Processes</div>
                <div class="value" id="processes">--</div>
            </div>

        </div>

        <!-- CPU GRAPH -->

        <div class="card">
            <h3>CPU Usage History</h3>

            <canvas id="chart"
                    width="900"
                    height="250">
            </canvas>
        </div>

        <!-- SYSTEM INFORMATION -->

        <div class="card metadata">

            <h3>System Information</h3>

            <p>
                Hostname:
                <span id="hostname">--</span>
            </p>

            <p>
                System Uptime:
                <span id="uptime">--</span>
            </p>

            <p>
                Last Updated:
                <span id="timestamp">--</span>
            </p>

            <p>
                Stored Readings:
                <span id="count">0</span>
            </p>

        </div>


        <script>

            // Fetch latest and historical metrics

            async function updateDashboard() {

                try {

                    const [latestResponse, historyResponse] =
                        await Promise.all([
                            fetch("/metrics/latest"),
                            fetch("/metrics/history")
                        ]);

                    if (!latestResponse.ok ||
                        !historyResponse.ok) {
                        throw new Error("API request failed");
                    }

                    const data = await latestResponse.json();

                    const history = await historyResponse.json();

                    if (!data) {

                        document.getElementById("status")
                            .textContent = "Waiting for metrics...";

                        return;
                    }

                    // Update metric cards

                    document.getElementById("cpu")
                        .textContent = data.cpu_usage.toFixed(1) + "%";

                    document.getElementById("memory")
                        .textContent = data.memory_usage.toFixed(1) + "%";

                    document.getElementById("disk")
                        .textContent = data.disk_usage.toFixed(1) + "%";

                    document.getElementById("processes")
                        .textContent = data.process_count;

                    // Update system information

                    document.getElementById("hostname")
                        .textContent = data.hostname;

                    document.getElementById("uptime")
                        .textContent =
                        Math.floor(data.uptime_seconds / 3600) +
                        " hours " +
                        Math.floor((data.uptime_seconds % 3600) / 60) +
                        " minutes";

                    document.getElementById("timestamp")
                        .textContent = data.timestamp;

                    document.getElementById("count")
                        .textContent = history.length;

                    document.getElementById("status")
                        .textContent =
                        "● Connected - Metrics are being collected";

                    // Draw graph

                    drawChart(history);

                } catch (error) {

                    document.getElementById("status")
                        .textContent =
                        "Cannot connect to monitoring server";

                    console.error(error);
                }
            }


            // Draw CPU history graph

            function drawChart(history) {

                const canvas = document.getElementById("chart");

                const ctx = canvas.getContext("2d");

                const values = history.map(
                    item => Number(item.cpu_usage)
                );

                ctx.clearRect(
                    0,
                    0,
                    canvas.width,
                    canvas.height
                );

                const padding = 45;

                const width = canvas.width - padding * 2;

                const height = canvas.height - padding * 2;

                // Horizontal grid lines and labels

                ctx.font = "12px Arial";
                ctx.fillStyle = "#cbd5e1";
                ctx.strokeStyle = "#475569";
                ctx.lineWidth = 1;

                for (let i = 0; i <= 4; i++) {

                    const percentage = 100 - i * 25;

                    const y = padding + (height / 4) * i;

                    ctx.beginPath();

                    ctx.moveTo(padding, y);

                    ctx.lineTo(canvas.width - padding, y);

                    ctx.stroke();

                    ctx.fillText(
                        percentage + "%",
                        5,
                        y + 4
                    );
                }

                if (values.length < 2) {

                    ctx.fillStyle = "white";

                    ctx.fillText(
                        "Collecting data...",
                        padding,
                        canvas.height / 2
                    );

                    return;
                }

                // Draw CPU line

                ctx.beginPath();

                values.forEach((value, index) => {

                    const x =
                        padding +
                        (index / (values.length - 1)) * width;

                    const y =
                        padding +
                        height -
                        (value / 100) * height;

                    if (index === 0) {
                        ctx.moveTo(x, y);
                    } else {
                        ctx.lineTo(x, y);
                    }

                });

                ctx.strokeStyle = "#34d399";

                ctx.lineWidth = 3;

                ctx.stroke();

                // Draw data points

                values.forEach((value, index) => {

                    const x =
                        padding +
                        (index / (values.length - 1)) * width;

                    const y =
                        padding +
                        height -
                        (value / 100) * height;

                    ctx.beginPath();

                    ctx.arc(x, y, 4, 0, Math.PI * 2);

                    ctx.fillStyle = "#34d399";

                    ctx.fill();

                });

                // Graph title

                ctx.fillStyle = "white";

                ctx.font = "14px Arial";

                ctx.fillText(
                    "CPU Usage (%)",
                    padding,
                    20
                );
            }


            // Initial dashboard update

            updateDashboard();


            // Refresh every 5 seconds

            setInterval(updateDashboard, 5000);

        </script>

    </body>
    </html>
    """
