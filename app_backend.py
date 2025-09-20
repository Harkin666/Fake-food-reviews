import subprocess
import json
import logging
from pathlib import Path
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/results')
def results():
    return render_template('results.html')

@app.route('/detect', methods=['POST'])
def detect_reviews():
    data = request.get_json(silent=True) or {}
    url = data.get('url')
    
    if not url:
        return jsonify({"error": "No URL provided"}), 400

    try:
        logging.info(f"Scraping reviews for URL: {url}")
        
        result = subprocess.run(
            ["python", "start.py", "--url", url],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding='utf-8'
        )

        generated_json_path = result.stdout.strip()

        logging.info(f"Scraper generated file: {generated_json_path}")

        if not generated_json_path:
            return jsonify({"error": "Scraper did not generate a file path."}), 500

        generated_path = Path(generated_json_path)
        if not generated_path.exists():
            logging.error("Generated JSON path does not exist: %s", generated_path)
            return jsonify({"error": "Generated review file not found."}), 500

        with generated_path.open('r', encoding='utf-8') as f:
            reviews = json.load(f)
            
        company_name = reviews[0].get("company_name", "Unknown Company") if reviews else "Unknown Company"
        
        logging.info(f"Scraping finished. Found {len(reviews)} reviews for {company_name}.")
        
        return jsonify({
            "total_reviews": len(reviews),
            "company_name": company_name,
            "reviews": reviews
        })

    except subprocess.CalledProcessError as e:
        stderr = e.stderr.decode('utf-8', errors='ignore') if isinstance(e.stderr, bytes) else (e.stderr or '')
        logging.error(f"Scraper script failed with return code {e.returncode}: {stderr}")
        return jsonify({"error": "Scraping failed", "details": stderr}), 500
        
    except FileNotFoundError:
        return jsonify({"error": "Scraper script or generated file not found"}), 500

    except Exception as e:
        logging.exception("An unexpected error occurred while scraping")
        return jsonify({"error": "An unexpected error occurred", "details": str(e)}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
