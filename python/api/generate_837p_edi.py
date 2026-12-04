from datetime import date
from pathlib import Path

import env
from edi_model.all_classes import *
from ediconvert_sdk import EdiConverterClient, EdiGenerationValidationError

OUTPUT_FILE = Path(__file__).parent / "out" / "837p-minimal-generated.edi"


def build_request() -> EdiGenClaimRequest:
    """
    Builds a minimal 837P EDI claim request

    Returns:
        EdiGenClaimRequest: The generated claim request.
    """

    # The API will default all other fields, e.g., date/time
    # It will generate uni control numbers and IDs
    interchange_control = InterchangeControl(
        sender_id_qualifier="ZZ",
        sender_id="123",
        receiver_id_qualifier="ZZ",
        receiver_id="456",
    )

    functional_group = FunctionalGroup(
        transaction_type=TransactionType.PROF,
        sender_code="1",
        receiver_code="2",
    )

    transaction = Transaction837(
        transaction_type=TransactionType.PROF,
        # Sender and receiver are required for 837 claims
        sender=Party(
            identifier="TGJ23",
            last_name_or_org_name="PREMIER BILLING SERVICE",
            contacts=[
                ContactInfo(
                    contact_numbers=[
                        ContactNumber(
                            type=ContactType.EMAIL,
                            number="test@test.com",
                        )
                    ],
                )
            ],
        ),
        receiver=Party(
            identifier="66783JJT",
            last_name_or_org_name="KEY INSURANCE COMPANY",
        ),
    )

    subscriber = Subscriber(
        payer_responsibility_sequence=PayerRespSequenceType.PRIMARY,
        person=PersonWithDemographic(
            identifier="JS00111223333",
            last_name_or_org_name="Smith",
            first_name="Jane",
            address=Address(
                city="MAIMI",
                state_code="FL",
                zip_code="33111",
            ),
        ),
        payer=Party(
            identifier="999996666",
            last_name_or_org_name="KEY INSURANCE COMPANY",
            address=Address(
                city="MAIMI",
                state_code="FL",
                zip_code="33111",
            ),
        ),
    )

    claim = ProfClaim(
        patient_control_number="26463774",
        facility_code=Code(code="11"),
        frequency_code=Code(code="1"),
        subscriber=subscriber,
        provider_signature_indicator="Y",
        assignment_participation_code="A",
        assignment_certification_indicator="Y",
        release_of_information_code="I",
        clearinghouse_trace_number="17312345600006351",
        billing_provider=Provider(
            identifier="9876543210",
            tax_id="587654321",
            last_name_or_org_name="Ben Kildare Service",
            address=Address(
                line="234 SEAWAY ST",
                city="MIAMI",
                state_code="FL",
                zip_code="33111",
            ),
        ),
        diags=[Code(code="J020"), Code(code="Z1159")],
        service_lines=[
            ProfLine(
                charge_amount=40.00,
                service_date_from=date(2006, 10, 3),
                unit_count=1,
                procedure=Procedure(code="99213"),
                diag_pointers=[1],
            )
        ],
    )

    return EdiGenClaimRequest(
        interchange_control=interchange_control,
        functional_group=functional_group,
        transaction=transaction,
        claims=[claim],
    )


def main() -> int:
    request = build_request()
    with EdiConverterClient(base_url=env.api_url) as client:
        try:
            edi_text = client.generation.generate_837(request, fail_on_validation_errors=True)
        except EdiGenerationValidationError as exc:
            print("Validation issues:")
            for issue in exc.validation_issues:
                print(issue)
            return 1

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(edi_text, encoding="utf-8")
    print("Generated EDI:")
    print(edi_text)
    print(f"Saved generated EDI to {OUTPUT_FILE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
