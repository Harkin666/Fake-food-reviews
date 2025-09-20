import os
import uuid
import threading
import time
import json
from pathlib import Path
from flask import Flask, request, jsonify
from flask_cors import CORS
from modules.scraper import Scraper

app = Flask(__name__)
CORS(app)

# Store job results in memory (simple hackathon-style job manager)
job_results = {}
job_status = {}

def run_scraper_and_predict(job_id, url):
    """
    Background job that runs the scraper and saves results into job_results[job_id].
    """
    try:
        # 1. Run scraper
        config = {"url": url, "headless": True, "sort_by": "relevance"}
        scraper = Scraper(config, overwrite_existing=True, use_mongodb=False, backup_to_json=True)
        success = scraper.scrape()
        if not success:
            job_results[job_id] = {"error": "Scraper failed"}
            job_status[job_id] = "failed"
            return

        # 2. Locate the generated JSON file
        company_name = getattr(scraper, "company_name", "Unknown")
        sanitized = company_name.replace(" ", "_").replace("/", "_")
        json_file_path = Path(f"GR_{sanitized}.json")

        if not json_file_path.exists():
            job_results[job_id] = {"error": "No JSON file produced"}
            job_status[job_id] = "failed"
            return

        # 3. Load JSON reviews
        with open(json_file_path, "r", encoding="utf-8") as f:
            reviews_dict = json.load(f)

        # 4. Convert dict -> list of reviews
        reviews = list(reviews_dict.values())

        # 5. Save results
        job_results[job_id] = {
            "company_name": company_name,
            "reviews": reviews
        }
        job_status[job_id] = "completed"

    except Exception as e:
        job_results[job_id] = {"error": str(e)}
        job_status[job_id] = "failed"


@app.route("/scrape", methods=["POST"])
def scrape_endpoint():
    """
    Endpoint to start a new scrape job.
    Expects JSON: { "url": "<google maps url>" }
    Returns: { "job_id": "<id>" }
    """
    data = request.get_json()
    url = data.get("url")
    if not url:
        return jsonify({"error": "Missing 'url'"}), 400

    job_id = str(uuid.uuid4())
    job_status[job_id] = "running"

    # Run scraper in background thread
    thread = threading.Thread(target=run_scraper_and_predict, args=(job_id, url))
    thread.start()

    return jsonify({"job_id": job_id})


@app.route("/results/<job_id>", methods=["GET"])
def get_results(job_id):
    """
    Polling endpoint for frontend to get job results.
    """
    status = job_status.get(job_id, "not_found")
    if status == "not_found":
        return jsonify({"error": "Job not found"}), 404

    if status == "running":
        return jsonify({"status": "running"}), 200

    # Completed or failed
    result = job_results.get(job_id, {})
    return jsonify({
        "status": status,
        "result": result
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
