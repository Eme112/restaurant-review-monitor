"""Project constants shared by every module."""

import os

AWS_REGION = "eu-west-1"
BEDROCK_MODEL_ID = "eu.amazon.nova-lite-v1:0"
ALLOWED_BEDROCK_MODELS = {
    "eu.amazon.nova-micro-v1:0",
    "eu.amazon.nova-lite-v1:0",
    "mistral.ministral-3-3b-instruct",
    "mistral.ministral-3-8b-instruct",
}
S3_BUCKET: str = os.environ.get("S3_BUCKET", "")
USE_MOCK_AWS: bool = os.environ.get("USE_MOCK_AWS") == "1"

RESTAURANTS: dict[str, dict] = {
    "figlmueller": {
        "name": "Figlmüller Wollzeile",
        "maps_query": "https://www.google.com/maps/place/Figlm%C3%BCller+at+Wollzeile/@48.2093704,16.3720589,17z/data=!3m1!4b1!4m6!3m5!1s0x476d079107e241c9:0x48ee8664d81d8479!8m2!3d48.2093669!4d16.3746338!16s%2Fg%2F11c0xj2d8g",
    },
    "plachutta": {
        "name": "Plachutta Wollzeile",
        "maps_query": "https://www.google.com/maps/place/Plachutta+Wollzeile/@48.2075245,16.3760971,17z/data=!3m1!4b1!4m6!3m5!1s0x476d077565a9a1f1:0xbb02520a314318ed!8m2!3d48.207521!4d16.378672!16s%2Fg%2F1hbpwqd1w",
    },
}
MAX_FETCH_PER_CLICK = 100
