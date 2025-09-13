from flask import Flask, request, send_file, jsonify
import os
import uuid
from evaluate_insurance import parse_conversation_json, medlm_risk_score, generate_pdf_report

app = Flask(__name__)

OUTPUT_FOLDER = 'output'
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

@app.route('/evaluate_json', methods=['POST'])
def evaluate_json():
    if not request.is_json:
        return jsonify({'error': 'Request body must be JSON'}), 400

    data_json = request.get_json()
    if not isinstance(data_json, list):
        return jsonify({'error': 'JSON body must be an array of objects'}), 400

    try:
        data = parse_conversation_json(data_json)
        risk_score, risk_factors = medlm_risk_score(data['medical_history'], data['lifestyle'])

        if risk_score == 'High':
            recommendation = 'Under Review'
            explanation = 'High risk factors detected. Additional documentation and review needed.'
            next_steps = ['Submit latest medical reports', 'Undergo recommended medical tests', 'Await underwriting review']
        elif risk_score == 'Medium':
            recommendation = 'Accept with conditions'
            explanation = 'Moderate risk profile with lifestyle factors. Coverage with terms.'
            next_steps = ['Review policy terms', 'Submit routine health declarations', 'Complete insurance formalities']
        else:
            recommendation = 'Accept'
            explanation = 'Low risk profile. Standard coverage approved.'
            next_steps = ['Complete paperwork', 'Pay premiums', 'Receive policy documents']

        file_id = str(uuid.uuid4())
        output_pdf_path = os.path.join(OUTPUT_FOLDER, f'{file_id}.pdf')
        generate_pdf_report(data, risk_score, risk_factors, recommendation, explanation, next_steps, output_pdf_path)

        return send_file(output_pdf_path, as_attachment=True, download_name='report.pdf')

    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
