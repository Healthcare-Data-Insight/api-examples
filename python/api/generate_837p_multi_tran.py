"""Build three professional claims and generate two transactions in one 837P file."""

from datetime import date
from pathlib import Path

import env
from edi_model.all_classes import (
    Address, Code, ContactInfo, ContactNumber, EdiGenClaimRequest, FunctionalGroup,
    InterchangeControl, Party, PersonWithDemographic, Procedure, ProfClaim, ProfLine,
    Provider, Subscriber, Transaction837,
)
from edi_model.enums import ContactType, TransactionType
from ediconvert_sdk import EdiConverterClient, EdiGenerationValidationError

OUTPUT_FILE = Path(__file__).parent / "out" / "837p-multi-tran-generated.edi"


def build_transaction(identifier: str, created: date) -> Transaction837:
    return Transaction837(
        transaction_type=TransactionType.PROF,
        creation_date=created,
        creation_time="10:06",
        originator_application_transaction_id=identifier,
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


def build_subscriber() -> Subscriber:
    return Subscriber(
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


def build_claim(number: str, provider: Provider | None, subscriber: Subscriber | None) -> ProfClaim:
    return ProfClaim(
        patient_control_number=number,
        charge_amount=100.00,
        facility_code=Code(code="11"),
        frequency_code=Code(code="1"),
        subscriber=subscriber,
        provider_signature_indicator="Y",
        assignment_participation_code="A",
        assignment_certification_indicator="Y",
        release_of_information_code="I",
        clearinghouse_trace_number="17312345600006351",
        billing_provider=provider,
        diags=[Code(code="J020"), Code(code="Z1159")],
        service_lines=[
            ProfLine(
                charge_amount=100.00,
                service_date_from=date(2006, 10, 3),
                unit_count=1,
                procedure=Procedure(code="99213"),
                diag_pointers=[1],
            )
        ],
    )


def build_requests() -> list[EdiGenClaimRequest]:
    provider = Provider(
        identifier="9876543210",
        tax_id="587654321",
        last_name_or_org_name="Ben Kildare Service",
        address=Address(
            line="234 SEAWAY ST",
            city="MIAMI",
            state_code="FL",
            zip_code="33111",
        ),
    )
    subscriber = build_subscriber()
    created = date(2026, 3, 22)

    # Open the interchange, functional group, and first transaction.
    first = EdiGenClaimRequest(
        interchange_control=InterchangeControl(
            sender_id_qualifier="ZZ", sender_id="123",
            receiver_id_qualifier="ZZ", receiver_id="456",
            interchange_date=created, interchange_time="10:06", control_number=1,
        ),
        functional_group=FunctionalGroup(
            transaction_type=TransactionType.PROF, sender_code="1", receiver_code="2",
            date=created, time="10:06", control_number=1,
        ),
        transaction=build_transaction("1", created),
        claims=[build_claim("26463774", provider, subscriber)],
    )

    # A new ST starts the second transaction within the same ISA and GS.
    second = EdiGenClaimRequest(
        transaction=build_transaction("2", date(2026, 11, 22)),
        claims=[
            build_claim("2-26463774", provider=provider, subscriber=subscriber),
            build_claim("3-26463774", provider=None, subscriber=None),
        ],
    )
    return [first, second]


def main() -> int:
    requests = build_requests()
    with EdiConverterClient(base_url=env.api_url) as client:
        try:
            edi_text = client.generation.generate_837(requests, fail_on_validation_errors=True)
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
