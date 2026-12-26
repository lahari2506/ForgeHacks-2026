"""Fictional demo inputs. Links use the reserved .example suffix so nothing real is contacted."""
SAMPLES = [
    {"id": "fraud", "title": "Fraudulent Internship", "input_channel": "email", "claimed_company": "Infosys",
     "recruiter_name": "Rohit Sharma", "official_domain": "infosys.com", "url": "https://infosys-careers.example/apply",
     "message": "From: infosys.recruitment.desk@gmail.com\nSubject: Congratulations! Infosys Summer Internship\n\n"
                "Dear Student,\nYou are directly selected for the Software Engineer Intern role at Infosys. No interview is required.\n"
                "Pay a refundable registration fee of Rs. 2,500 within 2 hours to confirm your seat. Limited seats.\n"
                "Also share your Aadhaar and bank account details for onboarding.\n\nRegards,\nRohit Sharma"},
    {"id": "legit", "title": "Legitimate Offer", "input_channel": "email", "claimed_company": "Nimbus Labs",
     "recruiter_name": "Priya Nair", "official_domain": "nimbuslabs.example", "url": "https://careers.nimbuslabs.example/offers/4821",
     "message": "From: priya.nair@nimbuslabs.example\nSubject: Offer for Backend Developer Intern\n\n"
                "Hi Asha,\nThank you for completing both technical interviews. We are pleased to offer you the Backend Developer Intern "
                "position at Nimbus Labs, with a monthly stipend of Rs. 30,000 from 1 June.\n"
                "We never ask candidates to pay any fee at any stage. Please review the offer letter on our careers portal and reply "
                "by next Friday. Feel free to call our office with questions.\n\nRegards,\nPriya Nair"},
    {"id": "ambiguous", "title": "Ambiguous Message", "input_channel": "whatsapp", "claimed_company": "",
     "recruiter_name": "", "official_domain": "", "url": "",
     "message": "Hi, we saw your profile and have an opening you might like. Interested? Let me know."},
]
