FEATURES = ["zip_code", "school_cohort_default_rate", "income", "credit_score"]

def decide(applicant, model):
    score = model.predict([applicant[f] for f in FEATURES])
    if score < 0.5:
        send_email(applicant["email"], "We're unable to approve you at this time.")
        return "declined"
    return "approved"

def send_email(to, body):
    pass
