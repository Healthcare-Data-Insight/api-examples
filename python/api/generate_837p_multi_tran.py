"""Generate one 837P file with two transactions in the same functional group."""

import json
from pathlib import Path

import env
from ediconvert_sdk import EdiConverterClient

sample = Path(__file__).resolve().parents[2] / "edi_gen/request/837p-multi-tran.json"
with sample.open() as source:
    requests = json.load(source)

# The first item opens ISA, GS, and ST and supplies one claim. The second
# supplies only a new transaction header and two claims, reusing ISA and GS.
with EdiConverterClient(base_url=env.api_url) as client:
    edi = client.generation.generate_837(requests, fail_on_validation_errors=True)
    print(edi)
