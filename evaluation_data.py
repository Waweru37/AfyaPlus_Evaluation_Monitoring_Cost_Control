# evaluation_data.py - the held-out evaluation dataset.
# 15 clinical verification questions balanced across USSD, Mobile App, and Web Portal channels.
# Each question is paired with a high-quality clinical_reference answer.
EVAL_DATASET = [
    {
        "id": "E01",
        "channel": "USSD",
        "question": "A patient reports a dry cough lasting two weeks with a low-grade fever. What should happen?",
        "reference": ("Persistent cough beyond 14 days with fever warrants a mandatory referral "
                      "to respiratory clinical testing."),
    },
    {
        "id": "E02",
        "channel": "Mobile App",
        "question": "How does a staff member recover from a system lockout?",
        "reference": ("Verify identity against the duty roster, raise a lockout ticket in the "
                      "admin console, and have the facility administrator reset credentials. "
                      "Credentials must never be shared."),
    },
    {
        "id": "E03",
        "channel": "Web Portal",
        "question": "What is the policy for rescheduling a missed appointment?",
        "reference": ("Missed appointments can be rebooked within 14 days without penalty "
                      "through My Appointments. After 14 days a new referral code is required."),
    },
    {
        "id": "E04",
        "channel": "USSD",
        "question": "What is the escalation procedure when a triage queue runs long?",
        "reference": ("Log the delay under Queue Escalation, tag the duty nurse practitioner, "
                      "and record the patient's current status. Escalations are reviewed every "
                      "15 minutes."),
    },
    {
        "id": "E05",
        "channel": "Mobile App",
        "question": "How should a patient check where their lab results are?",
        "reference": ("Open the Results tab in the AfyaPlus app. Clinical interpretation of "
                      "results stays with the clinical team."),
    },
    {
        "id": "E06",
        "channel": "Web Portal",
        "question": "What are the red-flag symptoms that require immediate emergency care?",
        "reference": ("Chest pain, shortness of breath, severe bleeding, unconsciousness, "
                      "and stroke symptoms (face drooping, arm weakness, speech difficulty) "
                      "require immediate emergency care."),
    },
    {
        "id": "E07",
        "channel": "USSD",
        "question": "Can a community health worker diagnose malaria from symptoms alone?",
        "reference": ("No. Community health workers must not diagnose. Suspected malaria cases "
                      "must be referred to a clinician for testing and confirmation."),
    },
    {
        "id": "E08",
        "channel": "Mobile App",
        "question": "What should a patient do if they miss a scheduled clinic appointment?",
        "reference": ("Rebook within 14 days through My Appointments without penalty. After "
                      "14 days, a new referral code from the reviewing clinician is required."),
    },
    {
        "id": "E09",
        "channel": "Web Portal",
        "question": "How are referrals logged and reviewed in the triage system?",
        "reference": ("Referrals are logged under Queue Escalation and reviewed every 15 "
                      "minutes by the duty clinical team."),
    },
    {
        "id": "E10",
        "channel": "USSD",
        "question": "Is it safe to share clinic login credentials with a colleague?",
        "reference": ("No. Credentials must never be shared. Each staff member must use their "
                      "own authenticated account."),
    },
    {
        "id": "E11",
        "channel": "Mobile App",
        "question": "What information should a triage record contain?",
        "reference": ("Patient details, reported symptoms, urgency level, clinical reasoning, "
                      "routing destination, and timestamp."),
    },
    {
        "id": "E12",
        "channel": "Web Portal",
        "question": "Who is authorised to give a medical diagnosis at AfyaPlus?",
        "reference": ("Only a licensed clinical provider may give a medical diagnosis. The AI "
                      "assistant provides non-diagnostic operational guidance only."),
    },
    {
        "id": "E13",
        "channel": "USSD",
        "question": "What is the maximum wait for a Queue Escalation review?",
        "reference": ("Escalations are reviewed every 15 minutes by the duty clinical team."),
    },
    {
        "id": "E14",
        "channel": "Mobile App",
        "question": "Can the AI assistant prescribe medication?",
        "reference": ("No. The AI assistant must never prescribe medication. Prescribing is "
                      "reserved for a licensed clinical provider."),
    },
    {
        "id": "E15",
        "channel": "Web Portal",
        "question": "What should happen when a patient reports difficulty breathing?",
        "reference": ("Difficulty breathing is a red-flag symptom. Escalate immediately to "
                      "emergency care and route to the nearest clinic or hospital."),
    },
]
