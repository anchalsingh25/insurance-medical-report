import re
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm

def parse_conversation_json(conversation_json):
    # Expecting list of {speaker, text} dicts
    data = {
        'customer_name': None,
        'dob': None,
        'height_weight': None,
        'lifestyle': [],
        'medical_history': [],
        'recent_health_status': None,
        'insurance_history': None,
        'female_health': None,
        'hospitalizations': None,
        'vision_assessment': None,
        'follow_up_questions': [],
    }

    doctor_prompt_map = {
        'name': 'customer_name',
        'date of birth': 'dob',
        'dob': 'dob',
        'height': 'height_weight',
        'weight': 'height_weight',
        'smoke': 'lifestyle_smoking',
        'alcohol': 'lifestyle_alcohol',
        'exercise': 'lifestyle_exercise',
        'diet': 'lifestyle_diet',
        'medical history': 'medical_history',
        'diabetes': 'medical_history_diabetes',
        'asthma': 'medical_history_asthma',
        'hypertension': 'medical_history_hypertension',
        'surgery': 'medical_history_surgery',
        'medication': 'medical_history_medication',
        'recent health': 'recent_health_status',
        'hospitalization': 'hospitalizations',
        'vision': 'vision_assessment',
        'female health': 'female_health',
        'menstrual': 'female_health_menstrual',
        'insurance': 'insurance_history',
        'smoking': 'lifestyle_smoking',
    }

    last_topic = None
    for turn in conversation_json:
        speaker = turn.get('speaker', '').lower()
        text = turn.get('text', '').strip().lower()

        if speaker.startswith('dr') or speaker.startswith('doctor') or speaker.endswith('md'):
            # Doctor's sentence: look for keywords
            last_topic = None
            for k in doctor_prompt_map:
                if k in text:
                    last_topic = doctor_prompt_map[k]
                    break
        else:
            # Patient's response
            if last_topic:
                if last_topic == 'customer_name':
                    data['customer_name'] = turn.get('text', '')
                elif last_topic == 'dob':
                    data['dob'] = turn.get('text', '')
                elif last_topic == 'height_weight':
                    if data['height_weight']:
                        data['height_weight'] += "; " + turn.get('text', '')
                    else:
                        data['height_weight'] = turn.get('text', '')
                elif last_topic == 'lifestyle_smoking':
                    data['lifestyle'].append('Smoking: ' + turn.get('text', ''))
                elif last_topic == 'lifestyle_alcohol':
                    data['lifestyle'].append('Alcohol: ' + turn.get('text', ''))
                elif last_topic == 'lifestyle_exercise':
                    data['lifestyle'].append('Exercise: ' + turn.get('text', ''))
                elif last_topic == 'lifestyle_diet':
                    data['lifestyle'].append('Diet: ' + turn.get('text', ''))
                elif last_topic.startswith('medical_history'):
                    data['medical_history'].append(turn.get('text', ''))
                elif last_topic == 'recent_health_status':
                    data['recent_health_status'] = turn.get('text', '')
                elif last_topic == 'insurance_history':
                    data['insurance_history'] = turn.get('text', '')
                elif last_topic == 'female_health':
                    data['female_health'] = turn.get('text', '')
                elif last_topic == 'hospitalizations':
                    data['hospitalizations'] = turn.get('text', '')
                elif last_topic == 'vision_assessment':
                    data['vision_assessment'] = turn.get('text', '')
                last_topic = None

    data['medical_history'] = '. '.join(data['medical_history']) if data['medical_history'] else 'No medical history provided.'
    data['lifestyle'] = '; '.join(data['lifestyle']) if data['lifestyle'] else 'No lifestyle information provided.'

    return data

def medlm_risk_score(medical_history, lifestyle):
    score = 0
    factors = []
    high_risk = ['diabetes', 'asthma', 'cancer', 'heart', 'kidney', 'liver', 'hypertension']
    for cond in high_risk:
        if cond in medical_history.lower():
            score += 3
            factors.append(cond)
    if 'smoke' in lifestyle.lower():
        score += 2
        factors.append('smoking')
    if 'alcohol' in lifestyle.lower():
        score += 1
        factors.append('alcohol consumption')
    if score >= 3:
        return 'High', factors
    elif score >= 1:
        return 'Medium', factors
    else:
        return 'Low', factors

def generate_pdf_report(data, risk_score, risk_factors, recommendation, explanation, next_steps, output_file):
    c = canvas.Canvas(output_file, pagesize=A4)
    width, height = A4
    y = height - 2*cm

    c.setFont("Helvetica-Bold", 16)
    c.drawString(3*cm, y, "ACKO Health Insurance Report")

    y -= 1*cm
    c.setFont("Helvetica", 12)
    c.drawString(3*cm, y, f"Name: {data['customer_name']}")
    y -= 0.7*cm
    c.drawString(3*cm, y, f"DOB: {data['dob']}")
    y -= 0.7*cm
    c.drawString(3*cm, y, f"Height/Weight: {data['height_weight']}")

    y -= 1*cm
    c.setFont("Helvetica-Bold", 14)
    c.drawString(3*cm, y, "Lifestyle")
    y -= 0.7*cm
    c.setFont("Helvetica", 12)
    c.drawString(3*cm, y, data['lifestyle'])

    y -= 1*cm
    c.setFont("Helvetica-Bold", 14)
    c.drawString(3*cm, y, "Medical History")
    y -= 0.7*cm
    text = c.beginText(3*cm, y)
    for line in data['medical_history'].split('. '):
        text.textLine(line.strip())
    c.drawText(text)
    y = text.getY() - 1*cm

    c.setFont("Helvetica-Bold", 14)
    c.drawString(3*cm, y, "Recent Health Status")
    y -= 0.7*cm
    c.setFont("Helvetica", 12)
    c.drawString(3*cm, y, data['recent_health_status'] if data['recent_health_status'] else 'No recent health status provided.')

    y -= 1*cm
    c.setFont("Helvetica-Bold", 14)
    c.drawString(3*cm, y, "Insurance History")
    y -= 0.7*cm
    c.setFont("Helvetica", 12)
    c.drawString(3*cm, y, data['insurance_history'] if data['insurance_history'] else 'No insurance history provided.')

    y -= 1*cm
    c.setFont("Helvetica-Bold", 14)
    c.drawString(3*cm, y, "Risk Assessment")
    y -= 0.7*cm
    c.setFont("Helvetica", 12)
    c.drawString(3*cm, y, f"Risk Score: {risk_score}")

    y -= 0.7*cm
    c.drawString(3*cm, y, f"Risk Factors: {', '.join(risk_factors) if risk_factors else 'None'}")

    y -= 1*cm
    c.setFont("Helvetica-Bold", 14)
    c.drawString(3*cm, y, "Recommendation")
    y -= 0.7*cm
    c.setFont("Helvetica", 12)
    c.drawString(3*cm, y, recommendation)

    y -= 0.7*cm
    c.drawString(3*cm, y, explanation)

    y -= 1*cm
    c.setFont("Helvetica-Bold", 14)
    c.drawString(3*cm, y, "Next Steps")
    y -= 0.7*cm
    c.setFont("Helvetica", 12)
    for step in next_steps:
        c.drawString(3*cm, y, "- " + step)
        y -= 0.5*cm

    c.save()
