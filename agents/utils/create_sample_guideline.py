"""
Create sample ICMR clinical guideline PDF for testing
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
import os

def create_icmr_diabetes_guideline():
    """Create a realistic ICMR diabetes management guideline PDF"""
    
    # Ensure directory exists
    os.makedirs("data/icmr_guidelines", exist_ok=True)
    
    pdf_path = "data/icmr_guidelines/icmr_diabetes_guidelines_2023.pdf"
    doc = SimpleDocTemplate(pdf_path, pagesize=A4,
                           rightMargin=72, leftMargin=72,
                           topMargin=72, bottomMargin=18)
    
    # Container for content
    story = []
    
    # Styles
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='Center', alignment=TA_CENTER))
    styles.add(ParagraphStyle(name='Justify', alignment=TA_JUSTIFY))
    
    # Title
    title = Paragraph("<b>ICMR Guidelines for Management of Type 2 Diabetes</b>", 
                     styles['Title'])
    story.append(title)
    story.append(Spacer(1, 0.2*inch))
    
    subtitle = Paragraph("<b>Indian Council of Medical Research (ICMR)</b><br/>2023 Edition", 
                        styles['Center'])
    story.append(subtitle)
    story.append(Spacer(1, 0.5*inch))
    
    # Introduction
    story.append(Paragraph("<b>Introduction</b>", styles['Heading1']))
    story.append(Spacer(1, 0.1*inch))
    
    intro_text = """
    Type 2 diabetes mellitus (T2DM) is a major public health challenge in India, 
    affecting over 77 million adults. The prevalence continues to rise due to 
    urbanization, sedentary lifestyles, and dietary changes. These evidence-based 
    guidelines provide recommendations for the diagnosis, management, and prevention 
    of T2DM in the Indian context.
    """
    story.append(Paragraph(intro_text, styles['Justify']))
    story.append(Spacer(1, 0.3*inch))
    
    # Diagnosis Section
    story.append(Paragraph("<b>Diagnosis</b>", styles['Heading1']))
    story.append(Spacer(1, 0.1*inch))
    
    diagnosis_text = """
    Diabetes should be diagnosed using any of the following criteria:
    <br/><br/>
    1. Fasting Plasma Glucose (FPG) ≥126 mg/dL (7.0 mmol/L)<br/>
    2. 2-hour Plasma Glucose ≥200 mg/dL (11.1 mmol/L) during OGTT<br/>
    3. HbA1c ≥6.5% (48 mmol/mol)<br/>
    4. Random plasma glucose ≥200 mg/dL with symptoms
    <br/><br/>
    <b>Recommendation Grade A:</b> Use HbA1c as the primary diagnostic test due to 
    better standardization and pre-analytical stability.
    """
    story.append(Paragraph(diagnosis_text, styles['Justify']))
    story.append(Spacer(1, 0.3*inch))
    
    # Treatment Goals
    story.append(Paragraph("<b>Treatment Goals</b>", styles['Heading1']))
    story.append(Spacer(1, 0.1*inch))
    
    goals_text = """
    <b>Glycemic Targets:</b><br/>
    - HbA1c: &lt;7% for most adults<br/>
    - Fasting plasma glucose: 80-130 mg/dL<br/>
    - 2-hour postprandial glucose: &lt;180 mg/dL
    <br/><br/>
    <b>Individualization:</b> Targets should be individualized based on age, 
    duration of diabetes, comorbidities, and risk of hypoglycemia. Elderly patients 
    and those with limited life expectancy may have less stringent targets (HbA1c &lt;8%).
    """
    story.append(Paragraph(goals_text, styles['Justify']))
    story.append(Spacer(1, 0.3*inch))
    
    # Pharmacological Management
    story.append(PageBreak())
    story.append(Paragraph("<b>Pharmacological Management</b>", styles['Heading1']))
    story.append(Spacer(1, 0.1*inch))
    
    # First-line therapy
    story.append(Paragraph("<b>First-Line Therapy</b>", styles['Heading2']))
    story.append(Spacer(1, 0.1*inch))
    
    firstline_text = """
    <b>Metformin</b> is the first-line pharmacological agent for T2DM unless 
    contraindicated.
    <br/><br/>
    <b>Recommendation Grade A, Evidence Level 1:</b> Metformin should be initiated 
    at diagnosis along with lifestyle modification. It has demonstrated cardiovascular 
    benefits, is weight-neutral to weight-reducing, and is cost-effective.
    <br/><br/>
    <b>Dosing:</b> Start with 500 mg once or twice daily with meals. Titrate gradually 
    to minimize GI side effects. Maximum dose: 2000-2550 mg/day in divided doses.
    <br/><br/>
    <b>Contraindications:</b> eGFR &lt;30 mL/min/1.73m², severe hepatic dysfunction, 
    acute heart failure, severe hypoxemia.
    """
    story.append(Paragraph(firstline_text, styles['Justify']))
    story.append(Spacer(1, 0.3*inch))
    
    # Second-line therapy
    story.append(Paragraph("<b>Second-Line and Combination Therapy</b>", styles['Heading2']))
    story.append(Spacer(1, 0.1*inch))
    
    secondline_text = """
    If HbA1c targets are not achieved with metformin and lifestyle modifications 
    after 3 months, add a second agent based on patient characteristics:
    <br/><br/>
    <b>1. Sulfonylureas (e.g., Glimepiride, Gliclazide):</b><br/>
    - Cost-effective option for patients without CVD risk<br/>
    - Caution: Risk of hypoglycemia and weight gain<br/>
    - Recommendation Grade B, Evidence Level 2
    <br/><br/>
    <b>2. DPP-4 Inhibitors (e.g., Sitagliptin, Vildagliptin):</b><br/>
    - Weight-neutral, low hypoglycemia risk<br/>
    - Suitable for elderly patients<br/>
    - Recommendation Grade B, Evidence Level 2
    <br/><br/>
    <b>3. SGLT2 Inhibitors (e.g., Dapagliflozin, Empagliflozin):</b><br/>
    - Preferred for patients with CVD or CKD<br/>
    - Benefits: Weight reduction, BP lowering, renal protection<br/>
    - Caution: Genital infections, DKA risk<br/>
    - Recommendation Grade A, Evidence Level 1 (for CVD/CKD)
    <br/><br/>
    <b>4. GLP-1 Receptor Agonists (e.g., Liraglutide, Dulaglutide):</b><br/>
    - Preferred for patients with CVD or need for weight loss<br/>
    - Benefits: Weight reduction, CV protection<br/>
    - Injectable formulation (weekly or daily)<br/>
    - Recommendation Grade A, Evidence Level 1 (for CVD)
    """
    story.append(Paragraph(secondline_text, styles['Justify']))
    story.append(Spacer(1, 0.3*inch))
    
    # Insulin therapy
    story.append(PageBreak())
    story.append(Paragraph("<b>Insulin Therapy</b>", styles['Heading2']))
    story.append(Spacer(1, 0.1*inch))
    
    insulin_text = """
    <b>Indications for Insulin:</b><br/>
    - HbA1c &gt;10% with symptoms<br/>
    - Failure of oral agents (HbA1c &gt;7.5% on triple therapy)<br/>
    - Acute illness, surgery, pregnancy<br/>
    - Type 1 diabetes (any C-peptide deficiency)
    <br/><br/>
    <b>Insulin Regimens:</b><br/>
    <b>1. Basal Insulin:</b> Add once-daily long-acting insulin (Glargine, Detemir, 
    Degludec) to existing oral agents. Start with 10 units or 0.1-0.2 units/kg 
    at bedtime.<br/>
    <b>2. Basal-Bolus:</b> For patients requiring prandial control. Long-acting basal 
    + rapid-acting bolus before meals.<br/>
    <b>3. Premixed Insulin:</b> Twice-daily regimen for patients unable to do 
    multiple injections.
    <br/><br/>
    <b>Recommendation Grade B, Evidence Level 2:</b> Basal insulin added to metformin 
    is preferred initial insulin regimen for most patients.
    """
    story.append(Paragraph(insulin_text, styles['Justify']))
    story.append(Spacer(1, 0.3*inch))
    
    # Monitoring
    story.append(Paragraph("<b>Monitoring</b>", styles['Heading1']))
    story.append(Spacer(1, 0.1*inch))
    
    monitoring_text = """
    <b>HbA1c:</b> Every 3 months until target achieved, then every 6 months if stable.
    <br/><br/>
    <b>Self-Monitoring of Blood Glucose (SMBG):</b><br/>
    - Recommended for insulin users<br/>
    - Fasting and 2-hour postprandial glucose<br/>
    - Frequency based on regimen and glycemic control
    <br/><br/>
    <b>Complications Screening:</b><br/>
    - Annual foot examination<br/>
    - Annual dilated eye examination<br/>
    - Annual urine albumin-to-creatinine ratio<br/>
    - Annual lipid profile<br/>
    - Blood pressure at each visit
    """
    story.append(Paragraph(monitoring_text, styles['Justify']))
    story.append(Spacer(1, 0.3*inch))
    
    # Lifestyle modifications
    story.append(PageBreak())
    story.append(Paragraph("<b>Lifestyle Modifications</b>", styles['Heading1']))
    story.append(Spacer(1, 0.1*inch))
    
    lifestyle_text = """
    <b>Medical Nutrition Therapy:</b><br/>
    - Individualized meal planning<br/>
    - Emphasis on whole grains, vegetables, fruits, legumes<br/>
    - Limit refined carbohydrates and saturated fats<br/>
    - Calorie restriction for weight loss (500-750 kcal/day deficit)
    <br/><br/>
    <b>Physical Activity:</b><br/>
    - At least 150 minutes/week of moderate-intensity aerobic activity<br/>
    - Resistance training 2-3 times/week<br/>
    - Reduce sedentary time
    <br/><br/>
    <b>Recommendation Grade A, Evidence Level 1:</b> Lifestyle modification is 
    essential for all patients with T2DM and should be reinforced at every visit.
    """
    story.append(Paragraph(lifestyle_text, styles['Justify']))
    story.append(Spacer(1, 0.3*inch))
    
    # Conclusion
    story.append(Paragraph("<b>Conclusion</b>", styles['Heading1']))
    story.append(Spacer(1, 0.1*inch))
    
    conclusion_text = """
    The management of Type 2 diabetes requires a comprehensive, individualized 
    approach combining lifestyle modifications with evidence-based pharmacotherapy. 
    Regular monitoring and patient education are crucial for achieving optimal 
    glycemic control and preventing complications. These guidelines should be 
    adapted to individual patient circumstances, preferences, and local healthcare 
    resources.
    """
    story.append(Paragraph(conclusion_text, styles['Justify']))
    
    # Build PDF
    doc.build(story)
    
    print(f"✓ Created: {pdf_path}")
    return pdf_path


if __name__ == "__main__":
    create_icmr_diabetes_guideline()
