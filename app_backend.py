import subprocess
import json
import logging
from pathlib import Path
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS # This line was missing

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
    data = request.json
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
            text=False
        )

        generated_json_path = result.stdout.strip().decode('utf-8')
        
        logging.info(f"Scraper generated file: {generated_json_path}")

        if not generated_json_path:
            return jsonify({"error": "Scraper did not generate a file path."}), 500

        with open(generated_json_path, 'r', encoding='utf-8') as f:
            reviews = json.load(f)
            
        company_name = reviews[0].get("company_name", "Unknown Company") if reviews else "Unknown Company"
        
        logging.info(f"Scraping finished. Found {len(reviews)} reviews for {company_name}.")
        
        return jsonify({
            "total_reviews": len(reviews),
            "company_name": company_name,
            "reviews": reviews
        })

    except subprocess.CalledProcessError as e:
        logging.error(f"Scraper script failed with return code {e.returncode}: {e.stderr.decode('utf-8')}")
        return jsonify({"error": "Scraping failed", "details": e.stderr.decode('utf-8')}), 500
        
    except FileNotFoundError:
        return jsonify({"error": "Scraper script or generated file not found"}), 500

    except Exception as e:
        logging.error(f"An unexpected error occurred: {e}")
        return jsonify({"error": "An unexpected error occurred", "details": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)