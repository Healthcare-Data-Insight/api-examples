"""Convert 278 request and response files and walk their healthcare reviews."""

import json
from pathlib import Path

import env
from edi_model.all_classes import HealthcareReview
from ediconvert_sdk import EdiConverterClient, handle_warning_error

sample_dir = Path(__file__).resolve().parents[2] / "edi_files" / "278"
files = [sample_dir / "X217-request-all-fields.edi", sample_dir / "X217-response-all-fields.edi"]

with EdiConverterClient(base_url=env.api_url) as client:
    with client.conversion.to_json_files(files, ndjson=True, validate=True) as response:
        for line in response.iter_lines():
            obj = json.loads(line)
            if handle_warning_error(obj):
                continue
            review = HealthcareReview.model_validate(obj)
            if review.reviewer:
                print(f"Reviewer: {review.reviewer.last_name_or_org_name}")

            for patient in review.patient_reviews:
                # The patient is the dependent when present, otherwise the subscriber.
                member = patient.dependent or patient.subscriber
                if member and member.person:
                    print(f"  Patient: {member.person.first_name} {member.person.last_name_or_org_name}")

                for number, event in enumerate(patient.patient_events, start=1):
                    print(f"    Patient event {number}")
                    for diagnosis in event.diags:
                        print(f"      Diagnosis: {diagnosis.code}")

                    # A response may include a determination for the event or individual service.
                    if event.review_determination:
                        print(f"      Event action: {event.review_determination.action_code}")
                    for service in event.service_reviews:
                        if service.procedure:
                            print(f"      Procedure: {service.procedure.code}")
                        if service.review_determination:
                            print(f"        Service action: {service.review_determination.action_code}")
