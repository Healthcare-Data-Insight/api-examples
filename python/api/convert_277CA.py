"""Convert a 277CA claim acknowledgment and inspect batch, claim, and service-line statuses."""

import json
from pathlib import Path

import env
from edi_model.all_classes import ClaimStatus, ProviderStatus, ReceiverStatus, StatusInfo
from edi_model.enums import ObjectType
from ediconvert_sdk import EdiConverterClient, handle_warning_error


def print_status(info: StatusInfo) -> None:
    # Each STC segment can identify more than one category/status code pair.
    if info.action_type:
        print(f"    Action: {info.action_type.name}")
    for code in info.status_code_infos:
        print(f"    Category: {code.category_code}, status: {code.status_code}")


sample = Path(__file__).resolve().parents[2] / "edi_files/277/277CA-all-fields.edi"
with EdiConverterClient(base_url=env.api_url) as client:
    with client.conversion.to_json_file(sample, ndjson=True, validate=True) as response:
        for line in response.iter_lines():
            obj = json.loads(line)
            if handle_warning_error(obj):
                continue

            object_type = ObjectType.from_name(obj["objectType"])
            if object_type in (ObjectType.PROVIDER_STATUS, ObjectType.RECEIVER_STATUS):
                model = ProviderStatus if object_type == ObjectType.PROVIDER_STATUS else ReceiverStatus
                batch = model.model_validate(obj).batch_status
                if batch:
                    print(f"{object_type.name} batch: {batch.trace_identifier}")
                    for info in batch.status_infos:
                        print_status(info)
            elif object_type == ObjectType.CLAIM_STATUS:
                claim = ClaimStatus.model_validate(obj)
                print(f"Claim: {claim.patient_control_number}")
                for info in claim.status_infos:
                    print_status(info)

                # A claim acknowledgment can also report statuses for individual services.
                for service in claim.line_statuses:
                    if service.procedure:
                        print(f"  Service procedure: {service.procedure.code}")
                    for info in service.status_infos:
                        print_status(info)
